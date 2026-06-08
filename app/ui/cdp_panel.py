from __future__ import annotations

from datetime import datetime
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from app.cdp.browser_launcher import BrowserLauncher
from app.cdp.tab_service import TabService


class CdpPanel(ttk.Frame):
    def __init__(self, master, on_connect, theme_getter, step_context_getter=None, profile_getter=None) -> None:
        super().__init__(master, style="Panel.TFrame")
        self.on_connect = on_connect
        self.theme_getter = theme_getter
        self.step_context_getter = step_context_getter
        self.profile_getter = profile_getter
        self.tab_service = TabService()
        self.browser_launcher = BrowserLauncher()
        self.tabs: list[dict] = []
        self.browser_var = tk.StringVar(value="Chrome")
        self.user_data_dir_var = tk.StringVar(value=r"C:\temp\chrome-step-recorder")
        self._host = "localhost"
        self._port = 9222
        self.tab_var = tk.StringVar()
        self.status_var = tk.StringVar(value="Desconectado")
        self.debug_enabled_var = tk.BooleanVar(value=False)
        self.debug_visible = False
        self.debug_window: tk.Toplevel | None = None
        self.debug_text: tk.Text | None = None
        self.debug_buffer: list[str] = []
        self._detect_tabs_job: str | None = None
        self._detect_tabs_until_ms: int = 0
        self._connected_tab_id: str | None = None
        self._connecting_tab_id: str | None = None
        self._build()

    def _build(self) -> None:
        shell = ttk.Frame(self, style="Inset.TFrame", padding=14)
        shell.pack(fill="both", expand=True)
        shell.columnconfigure(0, weight=1)

        ttk.Label(shell, text="Conexão CDP", style="SectionTitle.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(
            shell,
            text="Escolha o navegador. O app acompanha a aba mais útil em background.",
            style="Muted.TLabel",
        ).grid(row=1, column=0, sticky="w", pady=(4, 12))

        controls = ttk.Frame(shell, style="Panel.TFrame")
        controls.grid(row=2, column=0, sticky="ew")
        controls.columnconfigure(0, weight=1)
        controls.columnconfigure(1, weight=0)
        controls.columnconfigure(2, weight=0)

        ttk.Label(controls, text="Navegador", style="Muted.TLabel").grid(row=0, column=0, sticky="w")
        self.browser_combo = ttk.Combobox(controls, textvariable=self.browser_var, state="readonly", values=["Chrome", "Edge"])
        self.browser_combo.grid(row=1, column=0, sticky="ew", pady=(4, 0))
        self.browser_combo.bind("<<ComboboxSelected>>", self._handle_browser_change)

        self.launch_button = ttk.Button(controls, text="Abrir navegador", style="Primary.TButton", command=self.launch_browser)
        self.launch_button.grid(row=1, column=1, sticky="ew", padx=(10, 8), pady=(4, 0))
        self.debug_check = ttk.Checkbutton(controls, text="Debug", variable=self.debug_enabled_var, command=self._toggle_debug_from_check)
        self.debug_check.grid(row=1, column=2, sticky="e", pady=(4, 0))

        ttk.Label(shell, text="Aba detectada", style="Muted.TLabel").grid(row=3, column=0, sticky="w", pady=(12, 0))
        self.tabs_combo = ttk.Combobox(shell, textvariable=self.tab_var, state="readonly")
        self.tabs_combo.grid(row=4, column=0, sticky="ew", pady=(4, 0))

        ttk.Label(shell, text="Status do CDP", style="Muted.TLabel").grid(row=5, column=0, sticky="w", pady=(12, 0))
        status_box = ttk.Frame(shell, style="Inset.TFrame", padding=(12, 10))
        status_box.grid(row=6, column=0, sticky="ew", pady=(4, 0))
        status_box.columnconfigure(0, weight=1)
        ttk.Label(status_box, textvariable=self.status_var, style="Body.TLabel", wraplength=720, justify="left").grid(row=0, column=0, sticky="w")

    def apply_theme(self, theme: dict) -> None:
        if self.debug_window and self.debug_window.winfo_exists():
            self.debug_window.configure(bg=theme["bg"])
        if self.debug_text:
            self.debug_text.configure(
                background=theme["debug_bg"],
                foreground=theme["debug_fg"],
                insertbackground=theme["debug_fg"],
            )
            self._configure_debug_tags(theme)

    def set_enabled(self, enabled: bool) -> None:
        state = "normal" if enabled else "disabled"
        combo_state = "readonly" if enabled else "disabled"
        for widget in [
            self.browser_combo,
            self.launch_button,
            self.debug_check,
        ]:
            widget.configure(state=state)
        self.tabs_combo.configure(state=combo_state)
        if not enabled:
            self._stop_tab_detection()
        self.status_var.set("CDP disponível para este perfil." if enabled else "CDP desabilitado no perfil atual.")
        if enabled:
            self.configure_from_profile(self.profile_getter() if self.profile_getter else {})

    def configure_from_profile(self, profile: dict | None) -> None:
        profile = profile or {}
        host = profile.get("chrome_cdp_host")
        port = profile.get("chrome_cdp_port")
        browser_name = str(profile.get("browser_cdp_name", "chrome")).strip().lower()
        user_data_dir = profile.get("browser_cdp_user_data_dir")

        if host or port:
            self._host = str(host or "localhost")
            self._port = int(port or 9222)
        if browser_name in {"chrome", "edge"}:
            self.browser_var.set("Chrome" if browser_name == "chrome" else "Edge")
        if user_data_dir:
            self.user_data_dir_var.set(str(user_data_dir))
        elif browser_name == "edge":
            self.user_data_dir_var.set(r"C:\temp\edge-step-recorder")
        else:
            self.user_data_dir_var.set(r"C:\temp\chrome-step-recorder")

    def _get_host_port(self) -> tuple[str, int]:
        return self._host, self._port

    def launch_browser(self) -> None:
        try:
            self._clear_detected_tabs()
            self._launch_browser(show_message=False)
            total_tabs, valid_tabs = self._validate_connection()
            self._start_tab_detection()
            self._list_tabs_internal()
            self.status_var.set(
                f"Conexão CDP validada. {valid_tabs} aba(s) utilizável(is) em {total_tabs} encontrada(s)."
            )
        except Exception as exc:
            self.debug(f"Falha ao abrir navegador: {exc}")
            messagebox.showerror("CDP", f"Não foi possível abrir o navegador.\n{exc}")

    def _launch_browser(self, show_message: bool = False) -> None:
        browser_key = self.browser_var.get().strip().lower()
        host, port = self._get_host_port()
        user_data_dir = self.user_data_dir_var.get().strip()
        self.browser_launcher.launch(
            browser_name=browser_key,
            port=port,
            user_data_dir=user_data_dir,
            host=host,
            debug_callback=self.debug if self.debug_enabled_var.get() else None,
        )
        ready = self.browser_launcher.wait_until_ready(
            host=host,
            port=port,
            debug_callback=self.debug if self.debug_enabled_var.get() else None,
        )
        if not ready:
            raise RuntimeError("O navegador foi aberto, mas a porta CDP não respondeu a tempo.")
        self.status_var.set(f"{self.browser_var.get()} aberto com CDP em {host}:{port}.")

    def _ensure_browser_ready(self) -> None:
        host, port = self._get_host_port()
        already_ready = self.browser_launcher.wait_until_ready(
            host=host,
            port=port,
            timeout_seconds=0.8,
            debug_callback=self.debug if self.debug_enabled_var.get() else None,
        )
        if not already_ready:
            self._launch_browser(show_message=False)

    def _validate_connection(self) -> tuple[int, int]:
        host, port = self._get_host_port()
        self.debug(f"Validando conexão CDP em {host}:{port}")
        tabs = self.tab_service.list_tabs(
            host,
            port,
            debug_callback=self.debug if self.debug_enabled_var.get() else None,
        )
        valid_tabs = [tab for tab in tabs if tab.get("webSocketDebuggerUrl")]
        if not tabs:
            raise RuntimeError("O navegador abriu, mas nenhuma aba foi exposta pelo CDP.")
        self.debug(f"Validação concluída: {len(valid_tabs)} aba(s) utilizável(is) em {len(tabs)} total.")
        return len(tabs), len(valid_tabs)

    def _handle_browser_change(self, _event=None) -> None:
        current_dir = self.user_data_dir_var.get().strip().lower()
        if current_dir in {r"c:\temp\chrome-step-recorder", r"c:\temp\edge-step-recorder", ""}:
            if self.browser_var.get() == "Edge":
                self.user_data_dir_var.set(r"C:\temp\edge-step-recorder")
            else:
                self.user_data_dir_var.set(r"C:\temp\chrome-step-recorder")
        self._connected_tab_id = None
        self._connecting_tab_id = None

    def _toggle_debug_from_check(self) -> None:
        if self.debug_enabled_var.get():
            if not self.debug_visible:
                self.toggle_debug_area()
            return
        if self.debug_visible:
            self.toggle_debug_area(force_hide=True)

    def toggle_debug_area(self, force_hide: bool = False) -> None:
        if self.debug_visible or force_hide:
            if self.debug_window and self.debug_window.winfo_exists():
                self.debug_window.destroy()
            self.debug_window = None
            self.debug_text = None
            self.debug_visible = False
            self.debug_enabled_var.set(False)
            return

        theme = self.theme_getter()
        debug_master = self.winfo_toplevel().master or self
        self.debug_window = tk.Toplevel(debug_master)
        self.debug_window.title("Debug CDP")
        self.debug_window.geometry("920x420")
        self.debug_window.minsize(700, 260)
        self.debug_window.configure(bg=theme["bg"])
        self.debug_window.protocol("WM_DELETE_WINDOW", lambda: self.toggle_debug_area(force_hide=True))

        shell = ttk.Frame(self.debug_window, style="App.TFrame", padding=12)
        shell.pack(fill="both", expand=True)
        shell.columnconfigure(0, weight=1)
        shell.rowconfigure(1, weight=1)

        header = ttk.Frame(shell, style="Card.TFrame", padding=12)
        header.grid(row=0, column=0, sticky="ew")
        header.columnconfigure(0, weight=1)
        ttk.Label(header, text="Debug CDP", style="SectionTitle.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(header, text="Janela destacada para acompanhar logs sem precisar maximizar Configurações.", style="Muted.TLabel").grid(row=1, column=0, sticky="w", pady=(4, 0))
        debug_actions = ttk.Frame(header, style="Card.TFrame")
        debug_actions.grid(row=0, column=1, rowspan=2, sticky="e")
        ttk.Button(debug_actions, text="Exportar txt", style="Secondary.TButton", command=self.export_debug_log).pack(side="left", padx=(0, 8))
        ttk.Button(debug_actions, text="Limpar log", style="Secondary.TButton", command=self.clear_debug).pack(side="left")

        debug_shell = ttk.Frame(shell, style="Inset.TFrame", padding=1)
        debug_shell.grid(row=1, column=0, sticky="nsew", pady=(12, 0))
        debug_shell.columnconfigure(0, weight=1)
        debug_shell.rowconfigure(0, weight=1)
        self.debug_text = tk.Text(
            debug_shell,
            wrap="word",
            background=theme["debug_bg"],
            foreground=theme["debug_fg"],
            insertbackground=theme["debug_fg"],
            relief="flat",
            borderwidth=0,
            padx=10,
            pady=10,
        )
        self.debug_text.grid(row=0, column=0, sticky="nsew")
        self._configure_debug_tags(theme)

        scrollbar = ttk.Scrollbar(debug_shell, orient="vertical", command=self.debug_text.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.debug_text.configure(yscrollcommand=scrollbar.set)

        self.debug_text.configure(state="normal")
        self.debug_text.delete("1.0", "end")
        if self.debug_buffer:
            for message in self.debug_buffer:
                self._insert_debug_message(message)
        self.debug_text.see("end")
        self.debug_text.configure(state="disabled")

        self.debug_visible = True
        self.debug_enabled_var.set(True)

    def _list_tabs_internal(self) -> None:
        host, port = self._get_host_port()
        self.debug(f"Listando abas em {host}:{port}")
        fetched_tabs = self.tab_service.list_tabs(
            host,
            port,
            debug_callback=self.debug if self.debug_enabled_var.get() else None,
        )
        self.tabs = [
            tab
            for tab in fetched_tabs
            if tab.get("webSocketDebuggerUrl") and str(tab.get("type") or "").lower() == "page"
        ]
        values = [f"{tab.get('title')} | {tab.get('url')}" for tab in self.tabs]
        self.tabs_combo["values"] = values
        selected_index = self._choose_best_tab_index()
        if selected_index >= 0:
            self.tabs_combo.current(selected_index)
            self._maybe_connect_selected_tab(selected_index)
        self.status_var.set(f"{len(values)} aba(s) de página encontradas.")
        for index, tab in enumerate(self.tabs, start=1):
            self.debug(
                f"Aba {index}: id={tab.get('id')} type={tab.get('type')} title={tab.get('title')} url={tab.get('url')}"
            )

    def _choose_best_tab_index(self) -> int:
        if not self.tabs:
            return -1
        return max(range(len(self.tabs)), key=lambda index: self._tab_priority(self.tabs[index], index))

    def _tab_priority(self, tab: dict, index: int) -> tuple[int, int, int, int, int]:
        url = str(tab.get("url") or "").strip().lower()
        title = str(tab.get("title") or "").strip().lower()

        is_internal = int(
            url.startswith(("chrome://", "edge://", "devtools://", "about:", "chrome-extension://"))
            or title in {"nova guia", "new tab"}
        )
        is_blank = int(url in {"", "about:blank"})
        is_http = int(url.startswith(("http://", "https://")))
        has_meaningful_title = int(bool(title) and title not in {"nova guia", "new tab", "about:blank"})

        return (
            is_http,
            has_meaningful_title,
            0 if is_internal else 1,
            0 if is_blank else 1,
            index,
        )

    def _clear_detected_tabs(self) -> None:
        self.tabs = []
        self.tabs_combo["values"] = []
        self.tab_var.set("")
        self._connected_tab_id = None
        self._connecting_tab_id = None

    def _start_tab_detection(self, duration_ms: int = 12000, interval_ms: int = 1200) -> None:
        self._stop_tab_detection()
        self._detect_tabs_until_ms = int(self.winfo_toplevel().tk.call("clock", "milliseconds")) + duration_ms

        def poll() -> None:
            now_ms = int(self.winfo_toplevel().tk.call("clock", "milliseconds"))
            try:
                self._list_tabs_internal()
                if self.tabs:
                    self.status_var.set(f"{len(self.tabs)} aba(s) detectadas automaticamente.")
            except Exception as exc:
                self.debug(f"Detecção automática de abas falhou: {exc}")
            if now_ms < self._detect_tabs_until_ms:
                self._detect_tabs_job = self.after(interval_ms, poll)
            else:
                self._detect_tabs_job = None

        self._detect_tabs_job = self.after(interval_ms, poll)

    def _stop_tab_detection(self) -> None:
        if self._detect_tabs_job:
            try:
                self.after_cancel(self._detect_tabs_job)
            except Exception:
                pass
        self._detect_tabs_job = None

    def _maybe_connect_selected_tab(self, index: int) -> None:
        if index < 0 or index >= len(self.tabs):
            return
        selected_tab = self.tabs[index]
        tab_id = selected_tab.get("id")
        if not tab_id or tab_id == self._connected_tab_id or tab_id == self._connecting_tab_id:
            return
        self._connect_to_tab(index)

    def _connect_to_tab(self, index: int) -> None:
        if index < 0 or index >= len(self.tabs):
            return
        selected_tab = self.tabs[index]
        tab_id = selected_tab.get("id")
        if not tab_id:
            return
        host, port = self._get_host_port()
        self.debug(f"Conectando a aba selecionada: id={selected_tab.get('id')} title={selected_tab.get('title')}")
        fresh_tab = self.tab_service.get_tab_by_id(
            selected_tab.get("id"),
            host,
            port,
            debug_callback=self.debug if self.debug_enabled_var.get() else None,
        )
        if not fresh_tab:
            self.status_var.set("A aba selecionada expirou. Atualize a lista.")
            return
        websocket_url = fresh_tab.get("webSocketDebuggerUrl")
        if not websocket_url:
            self.debug("A aba retornada não possui webSocketDebuggerUrl.")
            return
        self.tabs[index] = fresh_tab
        try:
            self.debug(f"webSocketDebuggerUrl usado: {websocket_url}")
            self.status_var.set("Conectando ao CDP...")
            self._connecting_tab_id = tab_id
            self.on_connect(
                websocket_url,
                self.debug if self.debug_enabled_var.get() else None,
                self._handle_async_connect_result,
            )
        except Exception as exc:
            self._handle_connect_failure(str(exc))

    def _handle_async_connect_result(self, success: bool, message: str) -> None:
        self.after(0, lambda: self._finish_async_connect(success, message))

    def _finish_async_connect(self, success: bool, message: str) -> None:
        if success:
            self._connected_tab_id = self._connecting_tab_id
            self._connecting_tab_id = None
            self.status_var.set(message)
            self.debug("Conexão CDP concluída com sucesso.")
            return
        self._connecting_tab_id = None
        self._handle_connect_failure(message)

    def _handle_connect_failure(self, message: str) -> None:
        self.debug(f"Falha ao conectar: {message}")
        if "No such target id" in message:
            self.status_var.set("A aba mudou depois da listagem. Atualize e tente novamente.")
            message = "A aba mudou ou foi recriada depois da listagem."
        else:
            self.status_var.set(f"Falha: {message}")
        messagebox.showerror("CDP", f"Falha ao conectar.\n{message}")

    def debug(self, message: str) -> None:
        if not self.debug_enabled_var.get():
            return
        formatted = self._format_debug_message(message)
        self.debug_buffer.append(formatted)
        if len(self.debug_buffer) > 500:
            self.debug_buffer = self.debug_buffer[-500:]
        if self.debug_text and self.debug_visible:
            self.debug_text.configure(state="normal")
            self._insert_debug_message(formatted)
            self.debug_text.see("end")
            self.debug_text.configure(state="disabled")

    def clear_debug(self) -> None:
        self.debug_buffer.clear()
        if self.debug_text and self.debug_visible:
            self.debug_text.configure(state="normal")
            self.debug_text.delete("1.0", "end")
            self.debug_text.configure(state="disabled")

    def export_debug_log(self) -> None:
        if not self.debug_buffer:
            messagebox.showinfo("Debug CDP", "Não há log para exportar.")
            return
        target = filedialog.asksaveasfilename(
            title="Exportar log CDP",
            defaultextension=".txt",
            filetypes=[("Arquivo de texto", "*.txt")],
            initialfile="cdp_debug_log.txt",
        )
        if not target:
            return
        with open(target, "w", encoding="utf-8") as handle:
            handle.write("\n".join(self.debug_buffer) + "\n")

    def _configure_debug_tags(self, theme: dict) -> None:
        if not self.debug_text:
            return
        self.debug_text.tag_configure("default", foreground=theme["debug_fg"])
        self.debug_text.tag_configure("http", foreground=theme["primary"])
        self.debug_text.tag_configure("request", foreground=theme["primary"])
        self.debug_text.tag_configure("response", foreground=theme["success"])
        self.debug_text.tag_configure("event", foreground=theme["warning"])
        self.debug_text.tag_configure("error", foreground=theme["danger"])
        self.debug_text.tag_configure("meta", foreground=theme["muted"])

    def _insert_debug_message(self, message: str) -> None:
        if not self.debug_text:
            return
        for line in message.splitlines() or [""]:
            tag = self._classify_debug_tag(line)
            self.debug_text.insert("end", f"{line}\n", tag)

    def _classify_debug_tag(self, line: str) -> str:
        stripped = line.strip()
        if not stripped:
            return "default"
        lowered = stripped.lower()
        if lowered.startswith(("falha", "erro", "timeout")) or " erro" in lowered:
            return "error"
        if stripped.startswith(("HTTP ", "HTTP GET", "HTTP POST", "HTTP PUT", "HTTP DELETE", "HTTP PATCH")):
            return "http"
        if stripped.startswith(("REQ ", "POST DATA", "HEADERS >", "CURL >", "CDP ->")):
            return "request"
        if stripped.startswith(("RES ", "HEADERS <", "BODY <", "CDP <-")):
            return "response"
        if stripped.startswith(("EVENT ", "Evento CDP:")):
            return "event"
        if stripped.startswith(("Aba ", "Conectando", "Handshake", "Loop", "Fechando", "Teste", "Listando", "Buscando", "webSocketDebuggerUrl")):
            return "meta"
        return "default"

    def _format_debug_message(self, message: str) -> str:
        timestamp = datetime.now().strftime("%H:%M:%S")
        step_label = self._current_step_label()
        prefix = f"[{timestamp}][{step_label}] "
        lines = message.splitlines() or [""]
        return "\n".join(f"{prefix}{line}" for line in lines)

    def _current_step_label(self) -> str:
        if not self.step_context_getter:
            return "P---"
        try:
            step_number = self.step_context_getter()
        except Exception:
            return "P---"
        if not isinstance(step_number, int) or step_number <= 0:
            return "P---"
        return f"P{step_number:03d}"
