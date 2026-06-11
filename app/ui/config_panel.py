from __future__ import annotations

import tkinter as tk
from tkinter import ttk


class ConfigPanel(tk.Toplevel):
    def __init__(self, master, profile: dict, on_save) -> None:
        super().__init__(master)
        self.title("Configuração Personalizada")
        self.geometry("520x720")
        self.configure(bg="#f3f6fb")
        self.on_save = on_save
        self.vars: dict[str, tk.Variable] = {}
        self.columnconfigure(0, weight=1)

        container = ttk.Frame(self, style="Card.TFrame", padding=16)
        container.grid(row=0, column=0, sticky="nsew", padx=16, pady=16)
        container.columnconfigure(0, weight=1)
        container.columnconfigure(1, weight=1)

        ttk.Label(container, text="Ajustes finos do perfil", style="SectionTitle.TLabel").grid(row=0, column=0, columnspan=2, sticky="w")
        ttk.Label(container, text="Ative apenas o que for necessário para o tipo de evidência.", style="Muted.TLabel").grid(row=1, column=0, columnspan=2, sticky="w", pady=(4, 12))

        fields = [
            ("capture_screenshot", "Capturar screenshot", True),
            ("capture_keyboard", "Capturar teclado", True),
            ("capture_mouse", "Capturar mouse", True),
            ("capture_mouse_only_in_browser", "Aceitar clique apenas no navegador", False),
            ("capture_active_window", "Capturar janela ativa", True),
            ("capture_page_url", "Capturar URL", True),
            ("capture_page_title", "Capturar título", True),
            ("capture_page_html", "Capturar HTML", True),
            ("capture_console", "Capturar console", True),
            ("capture_network", "Capturar network", True),
            ("capture_request_body", "Capturar request body", True),
            ("capture_response_body", "Capturar response body", True),
            ("capture_headers", "Capturar headers", True),
            ("save_raw_cdp_events", "Salvar raw CDP", True),
            ("ignore_static_files", "Ignorar arquivos estáticos", True),
            ("ignore_binary_responses", "Ignorar binários", True),
            ("browser_cdp_auto_launch", "Abrir navegador CDP automaticamente", True),
        ]
        for index, (key, label, default) in enumerate(fields):
            var = tk.BooleanVar(value=profile.get(key, default))
            self.vars[key] = var
            row = 2 + (index // 2)
            column = index % 2
            ttk.Checkbutton(container, text=label, variable=var).grid(row=row, column=column, sticky="w", padx=(0, 12), pady=4)

        numeric_fields = [
            ("max_request_body_kb", "Limite request body (KB)"),
            ("max_response_body_kb", "Limite response body (KB)"),
            ("network_capture_after_step_ms", "Janela pós-clique (ms)"),
            ("chrome_cdp_port", "Porta do CDP"),
        ]
        start_row = 2 + (len(fields) + 1) // 2
        for index, (key, label) in enumerate(numeric_fields):
            row = start_row + index * 2
            ttk.Label(container, text=label, style="Muted.TLabel").grid(row=row, column=0, columnspan=2, sticky="w", pady=(12 if index == 0 else 8, 2))
            var = tk.StringVar(value=str(profile.get(key, "")))
            self.vars[key] = var
            ttk.Entry(container, textvariable=var, width=18).grid(row=row + 1, column=0, columnspan=2, sticky="ew", pady=(0, 2))

        browser_row = start_row + len(numeric_fields) * 2
        ttk.Label(container, text="Navegador CDP", style="Muted.TLabel").grid(row=browser_row, column=0, sticky="w", pady=(10, 2))
        browser_var = tk.StringVar(value=str(profile.get("browser_cdp_name", "chrome")).capitalize())
        self.vars["browser_cdp_name"] = browser_var
        ttk.Combobox(container, textvariable=browser_var, state="readonly", values=["Chrome", "Edge"]).grid(
            row=browser_row + 1,
            column=0,
            sticky="ew",
            padx=(0, 8),
        )

        ttk.Label(container, text="User data dir do navegador", style="Muted.TLabel").grid(row=browser_row, column=1, sticky="w", pady=(10, 2))
        user_data_dir_var = tk.StringVar(value=str(profile.get("browser_cdp_user_data_dir", r"C:\temp\chrome-step-recorder")))
        self.vars["browser_cdp_user_data_dir"] = user_data_dir_var
        ttk.Entry(container, textvariable=user_data_dir_var).grid(row=browser_row + 1, column=1, sticky="ew")

        ttk.Button(container, text="Salvar configuração", style="Primary.TButton", command=self._save).grid(
            row=browser_row + 2,
            column=0,
            columnspan=2,
            sticky="e",
            pady=(18, 0),
        )

    def _save(self) -> None:
        values = {}
        for key, variable in self.vars.items():
            value = variable.get()
            if key in {"max_request_body_kb", "max_response_body_kb", "network_capture_after_step_ms", "chrome_cdp_port"}:
                value = int(value or 0)
            if key == "browser_cdp_name":
                value = str(value).strip().lower()
            values[key] = value
        self.on_save(values)
        self.destroy()
