from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import ttk

from app.core.models import ReportMetadata
from app.report.report_template_catalog import ReportTemplateCatalog


BUILTIN_METADATA_KEYS = {
    "title",
    "template_key",
    "product",
    "request_id",
    "environment",
    "operation",
    "responsible",
    "initial_notes",
}


class ReportMetadataDialog(tk.Toplevel):
    def __init__(
        self,
        master,
        metadata: ReportMetadata,
        on_confirm,
        theme: dict,
        template_catalog: ReportTemplateCatalog,
        template_hint_path: str | Path | None = None,
    ) -> None:
        super().__init__(master)
        self.title("Metadados do Relatorio")
        self.geometry("860x680")
        self.resizable(False, False)
        self.configure(bg=theme["bg"])
        self.transient(master)
        self.grab_set()
        self.on_confirm = on_confirm
        self.result = False
        self.template_catalog = template_catalog
        self.template_options = self.template_catalog.list_templates()
        self.template_key_by_label = {label: key for key, label in self.template_options}
        self.template_label_by_key = {key: label for key, label in self.template_options}
        self.template_hint_path = str(template_hint_path) if template_hint_path else None
        self.template_var = tk.StringVar(
            value=self.template_label_by_key.get(metadata.template_key or "default", self.template_options[0][1])
        )
        self.field_values = self._metadata_to_values(metadata)
        self.field_widgets: dict[str, tk.StringVar] = {}
        self.dynamic_container: ttk.Frame | None = None
        self._build()
        self._render_dynamic_fields()

    def _build(self) -> None:
        shell = ttk.Frame(self, style="App.TFrame", padding=16)
        shell.pack(fill="both", expand=True)
        shell.columnconfigure(0, weight=1)
        shell.rowconfigure(1, weight=1)

        hero = ttk.Frame(shell, style="Card.TFrame", padding=18)
        hero.grid(row=0, column=0, sticky="ew")
        hero.columnconfigure(0, weight=1)
        ttk.Label(hero, text="Fechamento do relatorio", style="SectionTitle.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(hero, text="Revise os metadados finais antes de gerar o HTML da sessao.", style="Muted.TLabel").grid(
            row=1, column=0, sticky="w", pady=(4, 0)
        )
        if self.template_hint_path:
            ttk.Label(
                hero,
                text=f"Pasta de templates personalizados: {self.template_hint_path}",
                style="Muted.TLabel",
            ).grid(row=2, column=0, sticky="w", pady=(8, 0))

        form = ttk.Frame(shell, style="Card.TFrame", padding=18)
        form.grid(row=1, column=0, sticky="nsew", pady=(12, 0))
        form.columnconfigure(0, weight=1)
        form.rowconfigure(1, weight=1)

        template_row = ttk.Frame(form, style="Panel.TFrame")
        template_row.grid(row=0, column=0, sticky="ew")
        template_row.columnconfigure(0, weight=1)
        template_row.columnconfigure(1, weight=1)
        ttk.Label(template_row, text="Template", style="Muted.TLabel").grid(row=0, column=0, sticky="w")
        template_combo = ttk.Combobox(
            template_row,
            state="readonly",
            textvariable=self.template_var,
            values=[label for _, label in self.template_options],
        )
        template_combo.grid(row=1, column=0, sticky="ew", pady=(4, 0))
        template_combo.bind("<<ComboboxSelected>>", self._on_template_changed)

        self.dynamic_container = ttk.Frame(form, style="Panel.TFrame")
        self.dynamic_container.grid(row=1, column=0, sticky="nsew", pady=(16, 0))
        self.dynamic_container.columnconfigure(0, weight=1)
        self.dynamic_container.columnconfigure(1, weight=1)

        actions = ttk.Frame(form, style="Panel.TFrame")
        actions.grid(row=2, column=0, sticky="e", pady=(18, 0))
        ttk.Button(actions, text="Cancelar", style="Secondary.TButton", command=self.destroy).pack(side="left", padx=(0, 8))
        ttk.Button(actions, text="Salvar relatorio", style="Primary.TButton", command=self._confirm).pack(side="left")

    def _on_template_changed(self, _event=None) -> None:
        self._capture_current_values()
        self._render_dynamic_fields()

    def _render_dynamic_fields(self) -> None:
        if not self.dynamic_container:
            return

        for child in self.dynamic_container.winfo_children():
            child.destroy()
        self.field_widgets.clear()

        fields = self.template_catalog.get_metadata_fields(self._selected_template_key())
        row_by_column = {0: 0, 1: 0}
        full_row = 0

        def next_shared_row() -> int:
            nonlocal full_row
            row = max(row_by_column[0], row_by_column[1], full_row)
            row_by_column[0] = row
            row_by_column[1] = row
            full_row = row
            return row

        for field in fields:
            key = str(field["key"])
            label = str(field["label"])
            field_type = str(field.get("type") or "text")
            full_width = bool(field.get("full_width", False) or field_type == "textarea")
            column = 0 if full_width else int(field.get("column", 0)) % 2

            if full_width:
                row = next_shared_row()
                ttk.Label(self.dynamic_container, text=label, style="Muted.TLabel").grid(
                    row=row, column=0, columnspan=2, sticky="w", pady=(0 if row == 0 else 10, 2)
                )
                var = tk.StringVar(value=self.field_values.get(key, ""))
                self.field_widgets[key] = var
                wrap = ttk.Frame(self.dynamic_container, style="Inset.TFrame", padding=(8, 8))
                wrap.grid(row=row + 1, column=0, columnspan=2, sticky="ew")
                wrap.columnconfigure(0, weight=1)
                ttk.Entry(wrap, textvariable=var).grid(row=0, column=0, sticky="ew")
                row_by_column[0] = row + 2
                row_by_column[1] = row + 2
                full_row = row + 2
                continue

            row = row_by_column[column]
            sibling_row = row_by_column[1 - column]
            if row < sibling_row - 1:
                row = sibling_row
                row_by_column[column] = row
            padx = (0, 10) if column == 0 else (10, 0)
            ttk.Label(self.dynamic_container, text=label, style="Muted.TLabel").grid(
                row=row,
                column=column,
                sticky="w",
                padx=padx,
                pady=(0 if row == 0 else 10, 2),
            )
            var = tk.StringVar(value=self.field_values.get(key, ""))
            self.field_widgets[key] = var
            ttk.Entry(self.dynamic_container, textvariable=var).grid(
                row=row + 1,
                column=column,
                sticky="ew",
                padx=padx,
            )
            row_by_column[column] = row + 2
            full_row = max(full_row, row + 2)

    def _capture_current_values(self) -> None:
        for key, variable in self.field_widgets.items():
            self.field_values[key] = variable.get()

    def _selected_template_key(self) -> str:
        return self.template_key_by_label.get(self.template_var.get(), "default")

    def _metadata_to_values(self, metadata: ReportMetadata) -> dict[str, str]:
        values = {
            "title": metadata.title or "",
            "product": metadata.product or "",
            "request_id": metadata.request_id or "",
            "environment": metadata.environment or "",
            "operation": metadata.operation or "",
            "responsible": metadata.responsible or "",
            "initial_notes": metadata.initial_notes or "",
        }
        values.update({key: value for key, value in metadata.extra_fields.items()})
        return values

    def _confirm(self) -> None:
        self._capture_current_values()
        values = dict(self.field_values)
        template_key = self._selected_template_key()
        metadata = ReportMetadata(
            title=values.get("title") or None,
            template_key=template_key,
            product=values.get("product") or None,
            request_id=values.get("request_id") or None,
            environment=values.get("environment") or None,
            operation=values.get("operation") or None,
            responsible=values.get("responsible") or None,
            initial_notes=values.get("initial_notes") or None,
            extra_fields={
                key: value
                for key, value in values.items()
                if key not in BUILTIN_METADATA_KEYS and str(value).strip()
            },
        )
        self.on_confirm(metadata)
        self.result = True
        self.destroy()
