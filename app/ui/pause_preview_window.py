from __future__ import annotations

import os
import tkinter as tk
from pathlib import Path
from tkinter import ttk

from PIL import Image, ImageTk

from app.core.models import Step


class PausePreviewWindow(tk.Toplevel):
    def __init__(self, master, steps: list[Step], session_dir: Path, colors: dict, on_close) -> None:
        super().__init__(master)
        self.title("Preview da pausa")
        self.geometry("980x680")
        self.minsize(760, 520)
        self.colors = colors
        self.session_dir = session_dir
        self.on_close = on_close
        self._thumbnails: list[ImageTk.PhotoImage] = []

        self.configure(bg=self.colors["bg"])
        self.protocol("WM_DELETE_WINDOW", self._handle_close)

        shell = ttk.Frame(self, style="App.TFrame", padding=12)
        shell.pack(fill="both", expand=True)
        shell.columnconfigure(0, weight=1)
        shell.rowconfigure(1, weight=1)

        header = ttk.Frame(shell, style="Card.TFrame", padding=16)
        header.grid(row=0, column=0, sticky="ew")
        header.columnconfigure(0, weight=1)
        ttk.Label(header, text="Preview da pausa", style="SectionTitle.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(
            header,
            text="Miniaturas das capturas já feitas na sessão. Clique na imagem para abrir o arquivo completo.",
            style="Muted.TLabel",
        ).grid(row=1, column=0, sticky="w", pady=(4, 0))

        canvas_wrap = ttk.Frame(shell, style="Card.TFrame", padding=8)
        canvas_wrap.grid(row=1, column=0, sticky="nsew", pady=(12, 0))
        canvas_wrap.columnconfigure(0, weight=1)
        canvas_wrap.rowconfigure(0, weight=1)

        self.canvas = tk.Canvas(canvas_wrap, highlightthickness=0, borderwidth=0, background=self.colors["panel"])
        self.canvas.grid(row=0, column=0, sticky="nsew")

        scrollbar = ttk.Scrollbar(canvas_wrap, orient="vertical", command=self.canvas.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.canvas.configure(yscrollcommand=scrollbar.set)

        self.content = ttk.Frame(self.canvas, style="Panel.TFrame")
        self.content.columnconfigure(0, weight=1)
        self._content_window = self.canvas.create_window((0, 0), window=self.content, anchor="nw")

        self.content.bind("<Configure>", self._sync_scrollregion)
        self.canvas.bind("<Configure>", self._resize_content)
        self.canvas.bind("<MouseWheel>", self._on_mousewheel)

        self.refresh_steps(steps, session_dir)

    def refresh_steps(self, steps: list[Step], session_dir: Path) -> None:
        self.session_dir = session_dir
        self._thumbnails.clear()
        for child in self.content.winfo_children():
            child.destroy()

        if not steps:
            ttk.Label(
                self.content,
                text="Nenhum passo foi capturado ainda.",
                style="Muted.TLabel",
            ).grid(row=0, column=0, sticky="w", padx=16, pady=16)
            return

        visible_row = 0
        for step in reversed(steps):
            image_path = self._resolve_image(step)
            if image_path is None:
                continue

            card = ttk.Frame(self.content, style="Inset.TFrame", padding=12)
            card.grid(row=visible_row, column=0, sticky="ew", padx=10, pady=(10, 0))
            card.columnconfigure(1, weight=1)

            thumbnail = self._load_thumbnail(image_path)
            image_label = ttk.Label(card, image=thumbnail, style="Body.TLabel")
            image_label.grid(row=0, column=0, rowspan=3, sticky="nw")
            image_label.bind("<Button-1>", lambda _event, path=image_path: self._open_image(path))
            self._thumbnails.append(thumbnail)

            ttk.Label(card, text=f"Passo {step.number:03d}", style="SectionTitle.TLabel").grid(row=0, column=1, sticky="w", padx=(14, 0))
            ttk.Label(card, text=f"{step.action}  |  {step.clock_time}", style="Muted.TLabel").grid(row=1, column=1, sticky="w", padx=(14, 0), pady=(4, 0))
            ttk.Label(
                card,
                text=step.description,
                style="Body.TLabel",
                wraplength=560,
                justify="left",
            ).grid(row=2, column=1, sticky="w", padx=(14, 0), pady=(8, 0))
            visible_row += 1

        if visible_row == 0:
            ttk.Label(
                self.content,
                text="A sessão está pausada, mas ainda não há screenshots para mostrar.",
                style="Muted.TLabel",
            ).grid(row=0, column=0, sticky="w", padx=16, pady=16)

    def _resolve_image(self, step: Step) -> Path | None:
        if not step.screenshot_path:
            return None
        path = self.session_dir / step.screenshot_path
        return path if path.exists() else None

    def _load_thumbnail(self, path: Path) -> ImageTk.PhotoImage:
        image = Image.open(path)
        image.thumbnail((220, 140))
        return ImageTk.PhotoImage(image)

    def _open_image(self, path: Path) -> None:
        os.startfile(str(path))

    def _sync_scrollregion(self, _event=None) -> None:
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _resize_content(self, event) -> None:
        self.canvas.itemconfigure(self._content_window, width=event.width)

    def _on_mousewheel(self, event) -> None:
        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def _handle_close(self) -> None:
        self.on_close()
