from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from app.core.models import Step


class StepEditor(tk.Toplevel):
    def __init__(self, master, step: Step, on_save, on_remove) -> None:
        super().__init__(master)
        self.title(f"Editar Passo {step.number:03d}")
        self.geometry("760x420")
        self.configure(bg="#f3f6fb")
        self.step = step
        self.on_save = on_save
        self.on_remove = on_remove
        self.description_var = tk.StringVar(value=step.description)
        self.notes_var = tk.StringVar(value=step.notes or "")
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        shell = ttk.Frame(self, style="Card.TFrame", padding=16)
        shell.grid(row=0, column=0, sticky="nsew", padx=16, pady=16)
        shell.columnconfigure(0, weight=1)

        ttk.Label(shell, text=f"Passo {step.number:03d}", style="SectionTitle.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(shell, text=f"{step.action}  |  {step.elapsed_time}", style="Muted.TLabel").grid(row=1, column=0, sticky="w", pady=(4, 12))

        ttk.Label(shell, text="Descrição", style="Muted.TLabel").grid(row=2, column=0, sticky="w")
        ttk.Entry(shell, textvariable=self.description_var).grid(row=3, column=0, sticky="ew", pady=(4, 12))
        ttk.Label(shell, text="Observação manual", style="Muted.TLabel").grid(row=4, column=0, sticky="w")
        ttk.Entry(shell, textvariable=self.notes_var).grid(row=5, column=0, sticky="ew", pady=(4, 12))

        info = ttk.LabelFrame(shell, text="Referências técnicas")
        info.grid(row=6, column=0, sticky="ew")
        info.columnconfigure(0, weight=1)
        screenshot = step.screenshot_path or "-"
        links = ", ".join(filter(None, [step.page_html_path, step.console_summary_path, step.network_summary_path])) or "-"
        ttk.Label(info, text=f"Screenshot: {screenshot}", style="Body.TLabel", wraplength=660, justify="left").grid(row=0, column=0, sticky="w", padx=10, pady=(10, 6))
        ttk.Label(info, text=f"Arquivos: {links}", style="Body.TLabel", wraplength=660, justify="left").grid(row=1, column=0, sticky="w", padx=10, pady=(0, 10))

        actions = ttk.Frame(shell, style="Panel.TFrame")
        actions.grid(row=7, column=0, sticky="e", pady=(16, 0))
        ttk.Button(actions, text="Remover passo", style="Danger.TButton", command=self._remove).pack(side="left", padx=(0, 8))
        ttk.Button(actions, text="Salvar", style="Primary.TButton", command=self._save).pack(side="left")

    def _save(self) -> None:
        self.on_save(self.step.number, self.description_var.get(), self.notes_var.get() or None)
        self.destroy()

    def _remove(self) -> None:
        if messagebox.askyesno("Remover passo", "Deseja remover este passo?"):
            self.on_remove(self.step.number)
            self.destroy()
