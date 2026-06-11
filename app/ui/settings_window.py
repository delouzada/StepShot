from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from app.ui.cdp_panel import CdpPanel


class SettingsWindow(tk.Toplevel):
    def __init__(
        self,
        master,
        output_dir_var: tk.StringVar,
        on_select_output_dir,
        profile_var: tk.StringVar,
        profile_values: list[str],
        template_var: tk.StringVar,
        template_values: list[str],
        on_template_changed,
        custom_profile_label: str,
        on_profile_changed,
        monitor_var: tk.StringVar,
        monitor_values: list[str],
        on_monitor_changed,
        theme_var: tk.StringVar,
        theme_values: list[str],
        on_theme_changed,
        on_open_custom_config,
        on_connect_cdp,
        theme_getter,
        step_context_getter,
        profile_getter,
    ) -> None:
        super().__init__(master)
        self.title("Configuracoes")
        self.geometry("1040x760")
        self.minsize(940, 660)

        self.output_dir_var = output_dir_var
        self.on_select_output_dir = on_select_output_dir
        self.profile_var = profile_var
        self.template_var = template_var
        self.custom_profile_label = custom_profile_label
        self.on_profile_changed = on_profile_changed
        self.on_template_changed = on_template_changed
        self.monitor_var = monitor_var
        self.on_monitor_changed = on_monitor_changed
        self.theme_var = theme_var
        self.on_theme_changed = on_theme_changed
        self.on_open_custom_config = on_open_custom_config
        self.theme_getter = theme_getter

        self.shell: ttk.Frame | None = None
        self.canvas: tk.Canvas | None = None
        self.content: ttk.Frame | None = None
        self.header: ttk.Frame | None = None
        self.custom_config_button: ttk.Button | None = None

        self._build(
            profile_values,
            template_values,
            monitor_values,
            theme_values,
            on_connect_cdp,
            step_context_getter,
            profile_getter,
        )
        self.apply_theme(theme_getter())
        self._update_custom_config_button_state()

    def _build(self, profile_values, template_values, monitor_values, theme_values, on_connect_cdp, step_context_getter, profile_getter) -> None:
        self.shell = ttk.Frame(self, style="App.TFrame", padding=12)
        self.shell.pack(fill="both", expand=True)
        self.shell.columnconfigure(0, weight=1)
        self.shell.rowconfigure(0, weight=1)

        canvas_wrap = ttk.Frame(self.shell, style="App.TFrame")
        canvas_wrap.grid(row=0, column=0, sticky="nsew")
        canvas_wrap.columnconfigure(0, weight=1)
        canvas_wrap.rowconfigure(0, weight=1)

        self.canvas = tk.Canvas(canvas_wrap, highlightthickness=0, borderwidth=0)
        self.canvas.grid(row=0, column=0, sticky="nsew")

        scrollbar = ttk.Scrollbar(canvas_wrap, orient="vertical", command=self.canvas.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.canvas.configure(yscrollcommand=scrollbar.set)

        self.content = ttk.Frame(self.canvas, style="App.TFrame", padding=4)
        self.content.columnconfigure(0, weight=1)
        content_window = self.canvas.create_window((0, 0), window=self.content, anchor="nw")

        def _sync_scrollregion(_event=None) -> None:
            self.canvas.configure(scrollregion=self.canvas.bbox("all"))

        def _resize_content(event) -> None:
            self.canvas.itemconfigure(content_window, width=event.width)

        self.content.bind("<Configure>", _sync_scrollregion)
        self.canvas.bind("<Configure>", _resize_content)
        self.canvas.bind("<MouseWheel>", self._on_mousewheel)
        self.bind("<MouseWheel>", self._on_mousewheel)

        self.header = ttk.Frame(self.content, style="Card.TFrame", padding=16)
        self.header.grid(row=0, column=0, sticky="ew")
        self.header.columnconfigure(0, weight=1)
        ttk.Label(self.header, text="Configuracoes", style="SectionTitle.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(
            self.header,
            text="Organize aqui o basico da captura, o template padrao e as integracoes com navegador.",
            style="Muted.TLabel",
        ).grid(row=1, column=0, sticky="w", pady=(4, 0))

        body = ttk.Frame(self.content, style="App.TFrame")
        body.grid(row=1, column=0, sticky="nsew", pady=(12, 0))
        body.columnconfigure(0, weight=1)
        body.rowconfigure(1, weight=1)

        basics = ttk.Frame(body, style="Card.TFrame", padding=16)
        basics.grid(row=0, column=0, sticky="ew")
        for col in range(4):
            basics.columnconfigure(col, weight=1)

        ttk.Label(basics, text="Basico da captura", style="SectionTitle.TLabel").grid(row=0, column=0, columnspan=4, sticky="w")
        ttk.Label(
            basics,
            text="Defina monitor, tipo de captura, template do relatorio e tema visual. A pasta de saida e os ajustes personalizados ficam logo abaixo.",
            style="Muted.TLabel",
        ).grid(row=1, column=0, columnspan=4, sticky="w", pady=(4, 14))

        ttk.Label(basics, text="Monitor", style="Muted.TLabel").grid(row=2, column=0, sticky="w")
        ttk.Label(basics, text="Tipo de captura", style="Muted.TLabel").grid(row=2, column=1, sticky="w", padx=(10, 0))
        ttk.Label(basics, text="Template do relatorio", style="Muted.TLabel").grid(row=2, column=2, sticky="w", padx=(10, 0))
        ttk.Label(basics, text="Tema visual", style="Muted.TLabel").grid(row=2, column=3, sticky="w", padx=(10, 0))

        monitor_combo = ttk.Combobox(basics, textvariable=self.monitor_var, state="readonly", values=monitor_values)
        monitor_combo.grid(row=3, column=0, sticky="ew", pady=(4, 0))
        monitor_combo.bind("<<ComboboxSelected>>", lambda _event: self.on_monitor_changed())

        profile_combo = ttk.Combobox(basics, textvariable=self.profile_var, state="readonly", values=profile_values)
        profile_combo.grid(row=3, column=1, sticky="ew", padx=(10, 0), pady=(4, 0))
        profile_combo.bind("<<ComboboxSelected>>", self._handle_profile_change)

        template_combo = ttk.Combobox(basics, textvariable=self.template_var, state="readonly", values=template_values)
        template_combo.grid(row=3, column=2, sticky="ew", padx=(10, 0), pady=(4, 0))
        template_combo.bind("<<ComboboxSelected>>", lambda _event: self.on_template_changed())

        theme_combo = ttk.Combobox(basics, textvariable=self.theme_var, state="readonly", values=theme_values)
        theme_combo.grid(row=3, column=3, sticky="ew", padx=(10, 0), pady=(4, 0))
        theme_combo.bind("<<ComboboxSelected>>", lambda _event: self.on_theme_changed())

        actions = ttk.Frame(basics, style="Panel.TFrame")
        actions.grid(row=4, column=0, columnspan=4, sticky="e", pady=(14, 0))
        self.custom_config_button = ttk.Button(
            actions,
            text="Configuracao personalizada",
            style="Secondary.TButton",
            command=self.on_open_custom_config,
        )
        self.custom_config_button.pack(side="left")

        ttk.Label(basics, text="Pasta de saida", style="Muted.TLabel").grid(row=5, column=0, columnspan=4, sticky="w", pady=(16, 0))
        output_row = ttk.Frame(basics, style="Panel.TFrame")
        output_row.grid(row=6, column=0, columnspan=4, sticky="ew", pady=(4, 0))
        output_row.columnconfigure(0, weight=1)
        output_wrap = ttk.Frame(output_row, style="Inset.TFrame", padding=(10, 8))
        output_wrap.grid(row=0, column=0, sticky="ew")
        output_wrap.columnconfigure(0, weight=1)
        ttk.Entry(output_wrap, textvariable=self.output_dir_var).grid(row=0, column=0, sticky="ew")
        ttk.Button(output_row, text="Selecionar", style="Secondary.TButton", command=self.on_select_output_dir).grid(
            row=0, column=1, sticky="e", padx=(10, 0)
        )

        technical = ttk.Frame(body, style="Card.TFrame", padding=16)
        technical.grid(row=1, column=0, sticky="nsew", pady=(12, 0))
        technical.columnconfigure(0, weight=1)
        technical.rowconfigure(2, weight=1)
        ttk.Label(technical, text="Integracao com navegador", style="SectionTitle.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(
            technical,
            text="Use o CDP somente quando precisar capturar URL, HTML, console, network ou elementos da aba.",
            style="Muted.TLabel",
        ).grid(row=1, column=0, sticky="w", pady=(4, 14))
        self.cdp_panel = CdpPanel(technical, on_connect_cdp, self.theme_getter, step_context_getter, profile_getter)
        self.cdp_panel.grid(row=2, column=0, sticky="nsew")

    def _handle_profile_change(self, _event=None) -> None:
        self.on_profile_changed()
        self._update_custom_config_button_state()

    def _update_custom_config_button_state(self) -> None:
        if not self.custom_config_button:
            return
        is_custom = self.profile_var.get() == self.custom_profile_label
        self.custom_config_button.configure(state="normal" if is_custom else "disabled")

    def _on_mousewheel(self, event) -> None:
        if not self.canvas:
            return
        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def set_cdp_enabled(self, enabled: bool) -> None:
        self.cdp_panel.set_enabled(enabled)

    def apply_theme(self, theme: dict) -> None:
        self.configure(bg=theme["bg"])
        if self.canvas:
            self.canvas.configure(bg=theme["bg"])
        if self.shell:
            self.shell.configure(style="App.TFrame")
        if self.content:
            self.content.configure(style="App.TFrame")
        if self.header:
            self.header.configure(style="Card.TFrame")
        self.cdp_panel.apply_theme(theme)
