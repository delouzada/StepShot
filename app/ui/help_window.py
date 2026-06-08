from __future__ import annotations

import tkinter as tk
from tkinter import ttk


HELP_SECTIONS = [
    (
        "Antes de começar",
        [
            "Abra Configurações e escolha o monitor correto.",
            "Selecione o perfil de captura conforme o nível de detalhe necessário.",
            "Defina a pasta de saída onde as evidências e o relatório serão salvos.",
        ],
    ),
    (
        "Gravar sem erro",
        [
            "Clique em Iniciar gravação e execute a tarefa normalmente.",
            "Use Pausar quando precisar revisar o que já foi capturado.",
            "Use Continuar para retomar do ponto onde parou.",
            "Pressione ESC ou clique em Terminar ao finalizar a atividade.",
        ],
    ),
    (
        "Revisar os passos",
        [
            "Na lista principal, dê dois cliques em um passo para ajustar a descrição.",
            "Adicione observações curtas quando algo exigir contexto humano.",
            "Remova passos redundantes para deixar o relatório objetivo.",
        ],
    ),
    (
        "Gerar o relatório",
        [
            "Ao encerrar, preencha os metadados do relatório com título, produto e ambiente.",
            "O sistema gera HTML automaticamente e tenta exportar PDF quando disponível.",
            "Use o perfil Web/DevTools apenas quando precisar de console, network, HTML ou URL.",
        ],
    ),
    (
        "Atalhos úteis",
        [
            "F8 cria um passo manual.",
            "F9 pausa ou continua a gravação.",
            "ESC encerra a gravação.",
        ],
    ),
]

LICENSE_NOTE = "Licença de distribuição: MIT."
AUTHOR_NOTE = "Autor: André Torres."


class HelpWindow(tk.Toplevel):
    def __init__(self, master, colors: dict[str, str], on_close) -> None:
        super().__init__(master)
        self.colors = colors
        self.on_close = on_close
        self.title("Ajuda")
        self.geometry("780x660")
        self.minsize(680, 560)
        self.configure(bg=self.colors["bg"])
        self.protocol("WM_DELETE_WINDOW", self._handle_close)
        self._build()

    def _build(self) -> None:
        shell = ttk.Frame(self, style="App.TFrame", padding=16)
        shell.pack(fill="both", expand=True)
        shell.columnconfigure(0, weight=1)
        shell.rowconfigure(1, weight=1)

        header = ttk.Frame(shell, style="Card.TFrame", padding=18)
        header.grid(row=0, column=0, sticky="ew")
        header.columnconfigure(0, weight=1)
        ttk.Label(header, text="Tutorial rápido de uso", style="SectionTitle.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(
            header,
            text="Fluxo simples para configurar, gravar, revisar e fechar um relatório sem depender de conhecimento técnico.",
            style="Muted.TLabel",
            wraplength=680,
            justify="left",
        ).grid(row=1, column=0, sticky="w", pady=(6, 0))

        body = ttk.Frame(shell, style="Card.TFrame", padding=16)
        body.grid(row=1, column=0, sticky="nsew", pady=(12, 0))
        body.columnconfigure(0, weight=1)
        body.rowconfigure(0, weight=1)

        text_wrap = ttk.Frame(body, style="Inset.TFrame", padding=1)
        text_wrap.grid(row=0, column=0, sticky="nsew")
        text_wrap.columnconfigure(0, weight=1)
        text_wrap.rowconfigure(0, weight=1)

        text = tk.Text(
            text_wrap,
            wrap="word",
            relief="flat",
            borderwidth=0,
            padx=16,
            pady=16,
            background=self.colors["panel_alt"],
            foreground=self.colors["text"],
            insertbackground=self.colors["text"],
            spacing1=4,
            spacing2=2,
            spacing3=8,
        )
        text.grid(row=0, column=0, sticky="nsew")
        self._populate_text(text)
        text.configure(state="disabled")

        scroll = ttk.Scrollbar(text_wrap, orient="vertical", command=text.yview)
        scroll.grid(row=0, column=1, sticky="ns")
        text.configure(yscrollcommand=scroll.set)

        footer = ttk.Frame(shell, style="App.TFrame")
        footer.grid(row=2, column=0, sticky="ew", pady=(10, 0))
        ttk.Label(
            footer,
            text=f"{AUTHOR_NOTE}  {LICENSE_NOTE}",
            style="Muted.TLabel",
        ).grid(row=0, column=0, sticky="e")

    def _populate_text(self, text: tk.Text) -> None:
        text.tag_configure("title", font=("Segoe UI", 11, "bold"), foreground=self.colors["primary"])
        text.tag_configure("body", font=("Segoe UI", 10), foreground=self.colors["text"])

        for index, (title, items) in enumerate(HELP_SECTIONS, start=1):
            text.insert("end", f"{index}. {title}\n", ("title",))
            for item in items:
                text.insert("end", f"- {item}\n", ("body",))
            text.insert("end", "\n", ("body",))

        text.insert(
            "end",
            "Dica final: prefira descrições curtas e específicas. Isso torna o relatório mais claro e mais fácil de validar depois.\n",
            ("body",),
        )

    def _handle_close(self) -> None:
        self.on_close()
