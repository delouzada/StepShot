from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from app.core.models import ReportMetadata


class ReportMetadataDialog(tk.Toplevel):
    def __init__(self, master, metadata: ReportMetadata, on_confirm, theme: dict) -> None:
        super().__init__(master)
        self.title("Metadados do Relatório")
        self.geometry("820x520")
        self.resizable(False, False)
        self.configure(bg=theme["bg"])
        self.transient(master)
        self.grab_set()
        self.on_confirm = on_confirm
        self.result = False
        self.vars = {
            "title": tk.StringVar(value=metadata.title or "Relatório de Passos"),
            "product": tk.StringVar(value=metadata.product or ""),
            "request_id": tk.StringVar(value=metadata.request_id or ""),
            "environment": tk.StringVar(value=metadata.environment or ""),
            "operation": tk.StringVar(value=metadata.operation or ""),
            "responsible": tk.StringVar(value=metadata.responsible or ""),
            "initial_notes": tk.StringVar(value=metadata.initial_notes or ""),
        }
        self._build()

    def _build(self) -> None:
        shell = ttk.Frame(self, style="App.TFrame", padding=16)
        shell.pack(fill="both", expand=True)
        shell.columnconfigure(0, weight=1)
        shell.rowconfigure(1, weight=1)

        hero = ttk.Frame(shell, style="Card.TFrame", padding=18)
        hero.grid(row=0, column=0, sticky="ew")
        hero.columnconfigure(0, weight=1)
        ttk.Label(hero, text="Fechamento do relatório", style="SectionTitle.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(hero, text="Revise os metadados finais antes de gerar o HTML da sessão.", style="Muted.TLabel").grid(row=1, column=0, sticky="w", pady=(4, 0))

        form = ttk.Frame(shell, style="Card.TFrame", padding=18)
        form.grid(row=1, column=0, sticky="nsew", pady=(12, 0))
        form.columnconfigure(0, weight=1)
        form.columnconfigure(1, weight=1)

        fields = [
            ("title", "Título do relatório"),
            ("product", "Produto testado"),
            ("request_id", "Solicitação / ticket"),
            ("environment", "Ambiente"),
            ("operation", "Operação"),
            ("responsible", "Responsável"),
        ]
        for index, (key, label) in enumerate(fields):
            row = (index // 2) * 2
            column = index % 2
            padx = (0, 10) if column == 0 else (10, 0)
            ttk.Label(form, text=label, style="Muted.TLabel").grid(row=row, column=column, sticky="w", padx=padx, pady=(0 if row == 0 else 10, 2))
            ttk.Entry(form, textvariable=self.vars[key]).grid(row=row + 1, column=column, sticky="ew", padx=padx)

        ttk.Label(form, text="Observações iniciais", style="Muted.TLabel").grid(row=6, column=0, columnspan=2, sticky="w", pady=(12, 2))
        notes_wrap = ttk.Frame(form, style="Inset.TFrame", padding=(8, 8))
        notes_wrap.grid(row=7, column=0, columnspan=2, sticky="ew")
        notes_wrap.columnconfigure(0, weight=1)
        ttk.Entry(notes_wrap, textvariable=self.vars["initial_notes"]).grid(row=0, column=0, sticky="ew")

        actions = ttk.Frame(form, style="Panel.TFrame")
        actions.grid(row=8, column=0, columnspan=2, sticky="e", pady=(18, 0))
        ttk.Button(actions, text="Cancelar", style="Secondary.TButton", command=self.destroy).pack(side="left", padx=(0, 8))
        ttk.Button(actions, text="Salvar relatório", style="Primary.TButton", command=self._confirm).pack(side="left")

    def _confirm(self) -> None:
        metadata = ReportMetadata(**{key: variable.get() or None for key, variable in self.vars.items()})
        self.on_confirm(metadata)
        self.result = True
        self.destroy()
