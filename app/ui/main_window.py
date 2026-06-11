from __future__ import annotations

import ctypes
import os
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from PIL import ImageGrab

from app.core.paths import bundled_path, user_documents_root
from app.core.app_controller import ApplicationController
from app.core.models import RecordingSession, ReportMetadata
from app.report.report_template_catalog import ReportTemplateCatalog
from app.core.settings import UiPreferencesService
from app.ui.config_panel import ConfigPanel
from app.ui.help_window import HelpWindow
from app.ui.pause_preview_window import PausePreviewWindow
from app.ui.report_metadata_dialog import ReportMetadataDialog
from app.ui.settings_window import SettingsWindow
from app.ui.step_editor import StepEditor
from app.ui.theme_catalog import THEMES, THEME_ORDER


class MainWindow:
    POLL_MS = 150
    APP_ICON_PATH = bundled_path("assets", "app_icon.png")
    THEMES = {
        "default": {
            "label": "Padrão",
            "font": "Segoe UI",
            "colors": {
                "bg": "#eef2f8",
                "panel": "#ffffff",
                "panel_alt": "#f7f9fd",
                "sidebar": "#f8faff",
                "border": "#d6deec",
                "text": "#182235",
                "muted": "#657089",
                "primary": "#183a8f",
                "primary_soft": "#e7eeff",
                "warning": "#b87400",
                "warning_soft": "#fff3d9",
                "success": "#1d8f57",
                "success_soft": "#e6f7ef",
                "danger": "#cc3d3d",
                "danger_soft": "#fff3f3",
                "table_header": "#f3f6fc",
                "table_selected": "#dfe8ff",
                "debug_bg": "#111826",
                "debug_fg": "#d7e1f9",
            },
        },
        "night": {
            "label": "Noite",
            "font": "Segoe UI",
            "colors": {
                "bg": "#0f1728",
                "panel": "#162033",
                "panel_alt": "#101827",
                "sidebar": "#131d2e",
                "border": "#2a3854",
                "text": "#edf3ff",
                "muted": "#9eacc8",
                "primary": "#6ea8ff",
                "primary_soft": "#1b2b47",
                "warning": "#ffbf5f",
                "warning_soft": "#3a2a10",
                "success": "#6ed3a0",
                "success_soft": "#173628",
                "danger": "#ff8b8b",
                "danger_soft": "#3b1a1f",
                "table_header": "#1b2942",
                "table_selected": "#26406b",
                "debug_bg": "#060b14",
                "debug_fg": "#cde0ff",
            },
        },
        "dracula": {
            "label": "Dracula",
            "font": "Consolas",
            "colors": {
                "bg": "#1e1f29",
                "panel": "#282a36",
                "panel_alt": "#343746",
                "sidebar": "#232530",
                "border": "#44475a",
                "text": "#f8f8f2",
                "muted": "#b2b6cc",
                "primary": "#bd93f9",
                "primary_soft": "#312845",
                "warning": "#ffb86c",
                "warning_soft": "#3d3123",
                "success": "#50fa7b",
                "success_soft": "#21392a",
                "danger": "#ff5555",
                "danger_soft": "#43272b",
                "table_header": "#313442",
                "table_selected": "#44475a",
                "debug_bg": "#191a21",
                "debug_fg": "#f8f8f2",
            },
        },
        "azul": {
            "label": "Azul",
            "font": "Segoe UI",
            "colors": {
                "bg": "#f2f5fa",
                "panel": "#ffffff",
                "panel_alt": "#eef3f9",
                "sidebar": "#f6f9fd",
                "border": "#c5d1e3",
                "text": "#123a74",
                "muted": "#6b7c97",
                "primary": "#123a74",
                "primary_soft": "#dbe7f7",
                "warning": "#ef8b1e",
                "warning_soft": "#fff3e3",
                "success": "#2f8c5a",
                "success_soft": "#e7f5ee",
                "danger": "#d14d3f",
                "danger_soft": "#fff0ed",
                "table_header": "#edf2f8",
                "table_selected": "#d7e5f8",
                "debug_bg": "#123a74",
                "debug_fg": "#f7fbff",
            },
        },
        "day": {
            "label": "Dia",
            "font": "Trebuchet MS",
            "colors": {
                "bg": "#fff8ef",
                "panel": "#fffdf8",
                "panel_alt": "#fff3df",
                "sidebar": "#fff9f0",
                "border": "#ecd9bc",
                "text": "#49341f",
                "muted": "#85684b",
                "primary": "#c56a2d",
                "primary_soft": "#ffe6cd",
                "warning": "#b9770e",
                "warning_soft": "#fff0cf",
                "success": "#2c8f5a",
                "success_soft": "#e6f8ec",
                "danger": "#c54d3f",
                "danger_soft": "#fff0ee",
                "table_header": "#fff1df",
                "table_selected": "#ffe3bf",
                "debug_bg": "#2f2a24",
                "debug_fg": "#fff0d8",
            },
        },
        "vampire": {
            "label": "Vampire",
            "font": "Georgia",
            "colors": {
                "bg": "#140c13",
                "panel": "#231221",
                "panel_alt": "#31172c",
                "sidebar": "#1a0f1a",
                "border": "#53304f",
                "text": "#f8eaf2",
                "muted": "#c8a8ba",
                "primary": "#d14b77",
                "primary_soft": "#3a1527",
                "warning": "#efb76e",
                "warning_soft": "#3a2717",
                "success": "#74cf96",
                "success_soft": "#1b3625",
                "danger": "#ff8fb0",
                "danger_soft": "#421927",
                "table_header": "#341a2b",
                "table_selected": "#56263f",
                "debug_bg": "#09050a",
                "debug_fg": "#ffe0ec",
            },
        },
        "rose": {
            "label": "Rosa",
            "font": "Candara",
            "colors": {
                "bg": "#fff0f6",
                "panel": "#ffffff",
                "panel_alt": "#ffe2ee",
                "sidebar": "#fff5fa",
                "border": "#efc5d9",
                "text": "#5d2541",
                "muted": "#946179",
                "primary": "#d34788",
                "primary_soft": "#ffddeb",
                "warning": "#c58a2c",
                "warning_soft": "#fff0d2",
                "success": "#2f9b77",
                "success_soft": "#e0f8ed",
                "danger": "#d9486b",
                "danger_soft": "#fff0f4",
                "table_header": "#ffe8f2",
                "table_selected": "#ffd3e6",
                "debug_bg": "#351623",
                "debug_fg": "#ffe5ef",
            },
        },
        "military": {
            "label": "Militar",
            "font": "Franklin Gothic Medium",
            "colors": {
                "bg": "#ecefe5",
                "panel": "#f7f8f1",
                "panel_alt": "#dfe5d4",
                "sidebar": "#f0f3e9",
                "border": "#c3ccb5",
                "text": "#2d3722",
                "muted": "#5e6852",
                "primary": "#566c30",
                "primary_soft": "#d9e4c3",
                "warning": "#9d7a2d",
                "warning_soft": "#f0e6c8",
                "success": "#3d7c46",
                "success_soft": "#dfedde",
                "danger": "#92513e",
                "danger_soft": "#f4ebe6",
                "table_header": "#e4ead8",
                "table_selected": "#d0d8c1",
                "debug_bg": "#1a2116",
                "debug_fg": "#dce7cf",
            },
        },
        "hell": {
            "label": "Devs",
            "font": "Segoe UI",
            "colors": {
                "bg": "#1e1f29",
                "panel": "#252736",
                "panel_alt": "#2b2d3c",
                "sidebar": "#232533",
                "border": "#3b3f52",
                "text": "#f3f4f7",
                "muted": "#a9afc6",
                "primary": "#ff6b3d",
                "primary_soft": "#40261f",
                "warning": "#ffb347",
                "warning_soft": "#44331f",
                "success": "#4ec9b0",
                "success_soft": "#1f3c3a",
                "danger": "#ff5c57",
                "danger_soft": "#442122",
                "table_header": "#2f3244",
                "table_selected": "#3a3f5a",
                "debug_bg": "#11131b",
                "debug_fg": "#d7dbef",
            },
        },
    }
    THEME_ORDER = ["default", "night", "dracula", "azul", "day", "hell", "vampire", "rose", "military"]

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("StepShot")
        self.root.geometry("1380x860")
        self.root.minsize(1120, 720)
        self._app_icon = None
        self._apply_app_icon()
        self.style = ttk.Style()
        self.controller = ApplicationController()
        self.report_template_catalog = ReportTemplateCatalog()
        self.template_hint_path = self.report_template_catalog.ensure_example_template()
        self.ui_preferences = UiPreferencesService()
        self.profile_map = dict(self.controller.settings_service.list_profiles())
        self.profile_labels = {key: label for key, label in self.profile_map.items()}
        self.profile_labels_reverse = {label: key for key, label in self.profile_map.items()}
        self.theme_labels = {key: self.THEMES[key]["label"] for key in self.THEME_ORDER}
        self.theme_labels_reverse = {label: key for key, label in self.theme_labels.items()}
        self.current_theme_key = self._load_saved_theme_key()
        self.COLORS = dict(self.THEMES[self.current_theme_key]["colors"])
        self.custom_overrides: dict = {}
        self.settings_window: SettingsWindow | None = None
        self.help_window: tk.Toplevel | None = None
        self.pause_preview_window: PausePreviewWindow | None = None
        default_output_dir = user_documents_root() / "output"
        default_output_dir.mkdir(parents=True, exist_ok=True)
        self.output_dir_var = tk.StringVar(value=str(default_output_dir.resolve()))
        self.profile_var = tk.StringVar(value=self.profile_labels["simple"])
        self.theme_var = tk.StringVar(value=self.theme_labels[self.current_theme_key])
        self.status_var = tk.StringVar(value="Pronto")
        self.state_var = tk.StringVar(value="READY")
        self.timer_var = tk.StringVar(value="00:00:00")
        self.steps_count_var = tk.StringVar(value="0 passos")
        self.session_var = tk.StringVar(value="Nenhuma sessão ativa")
        self.short_status_var = tk.StringVar(value="Pronto para iniciar uma nova gravação.")
        self.monitor_options = self.controller.screenshot_service.list_monitors()
        self.monitor_label_to_id = {item["label"]: item["id"] for item in self.monitor_options}
        self.monitor_var = tk.StringVar(value=self.monitor_options[0]["label"])
        self.metadata_vars = {
            "template_key": tk.StringVar(value="default"),
            "title": tk.StringVar(value="Relatório de Passos"),
            "product": tk.StringVar(),
            "request_id": tk.StringVar(),
            "environment": tk.StringVar(),
            "operation": tk.StringVar(),
            "responsible": tk.StringVar(),
            "initial_notes": tk.StringVar(),
        }
        self.template_labels = {key: label for key, label in self.report_template_catalog.list_templates()}
        self.template_labels_reverse = {label: key for key, label in self.template_labels.items()}
        self.template_var = tk.StringVar(value=self.template_labels.get("default", "default"))
        self.extra_metadata_values: dict[str, str] = {}
        self._last_steps_version = -1
        self._step_iid_to_number: dict[str, int] = {}
        self._configure_styles()
        self._build()
        self.on_profile_changed()
        self._refresh_ui_state()
        self._poll_controller()

    def _active_theme(self) -> dict:
        return self.THEMES[self.current_theme_key]

    def _apply_app_icon(self) -> None:
        if not self.APP_ICON_PATH.exists():
            return
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("azul.stepshot")
        except Exception:
            pass
        try:
            base_icon = tk.PhotoImage(file=str(self.APP_ICON_PATH))
            scale_16 = max(1, round(base_icon.width() / 16))
            scale_32 = max(1, round(base_icon.width() / 32))
            scale_48 = max(1, round(base_icon.width() / 48))
            self._app_icon = base_icon
            self._app_icon_16 = base_icon.subsample(scale_16, scale_16)
            self._app_icon_32 = base_icon.subsample(scale_32, scale_32)
            self._app_icon_48 = base_icon.subsample(scale_48, scale_48)
            self.root.iconphoto(True, self._app_icon_16, self._app_icon_32, self._app_icon_48)
        except Exception:
            self._app_icon = None

    def _configure_styles(self) -> None:
        theme = self._active_theme()
        self.COLORS = dict(theme["colors"])
        font_family = theme["font"]
        self.style.theme_use("clam")

        self.root.configure(bg=self.COLORS["bg"])
        self.root.option_add("*Font", f"{{{font_family}}} 10")
        self.root.option_add("*TCombobox*Listbox.font", f"{{{font_family}}} 10")
        self.root.option_add("*TCombobox*Listbox.background", self.COLORS["panel"])
        self.root.option_add("*TCombobox*Listbox.foreground", self.COLORS["text"])
        self.root.option_add("*TCombobox*Listbox.selectBackground", self.COLORS["primary"])
        self.root.option_add("*TCombobox*Listbox.selectForeground", "#ffffff")

        heading_font = (font_family, 12, "bold")
        section_font = (font_family, 11, "bold")
        title_font = (font_family, 12, "bold")
        meta_font = (font_family, 8, "bold")
        body_font = (font_family, 10)
        small_font = (font_family, 9)

        self.style.configure(".", background=self.COLORS["bg"], foreground=self.COLORS["text"])
        self.style.configure("App.TFrame", background=self.COLORS["bg"])
        self.style.configure("Panel.TFrame", background=self.COLORS["panel"])
        self.style.configure(
            "Sidebar.TFrame",
            background=self.COLORS["sidebar"],
            relief="solid",
            borderwidth=1,
            bordercolor=self.COLORS["border"],
        )
        self.style.configure(
            "Card.TFrame",
            background=self.COLORS["panel"],
            relief="solid",
            borderwidth=1,
            bordercolor=self.COLORS["border"],
        )
        self.style.configure(
            "Inset.TFrame",
            background=self.COLORS["panel_alt"],
            relief="solid",
            borderwidth=1,
            bordercolor=self.COLORS["border"],
        )
        self.style.configure(
            "TLabelframe",
            background=self.COLORS["panel"],
            relief="solid",
            borderwidth=1,
            bordercolor=self.COLORS["border"],
        )
        self.style.configure(
            "TLabelframe.Label",
            background=self.COLORS["panel"],
            foreground=self.COLORS["primary"],
            font=(font_family, 9, "bold"),
        )
        self.style.configure("SidebarTitle.TLabel", background=self.COLORS["sidebar"], foreground=self.COLORS["text"], font=title_font)
        self.style.configure("SidebarMeta.TLabel", background=self.COLORS["sidebar"], foreground=self.COLORS["muted"], font=(font_family, 8))
        self.style.configure("SectionTitle.TLabel", background=self.COLORS["panel"], foreground=self.COLORS["text"], font=section_font)
        self.style.configure("Body.TLabel", background=self.COLORS["panel"], foreground=self.COLORS["text"], font=body_font)
        self.style.configure("Muted.TLabel", background=self.COLORS["panel"], foreground=self.COLORS["muted"], font=small_font)
        self.style.configure("CardTitle.TLabel", background=self.COLORS["panel"], foreground=self.COLORS["muted"], font=meta_font)
        self.style.configure("Value.TLabel", background=self.COLORS["panel"], foreground=self.COLORS["text"], font=(font_family, 11, "bold"))
        self.style.configure("StatusLine.TLabel", background=self.COLORS["panel_alt"], foreground=self.COLORS["text"], font=body_font)
        self.style.configure(
            "Primary.TButton",
            font=(font_family, 10, "bold"),
            padding=(14, 10),
            foreground="#ffffff",
            background=self.COLORS["primary"],
            borderwidth=0,
        )
        self.style.map("Primary.TButton", background=[("disabled", self.COLORS["muted"]), ("active", self.COLORS["primary"])])
        self.style.configure(
            "Secondary.TButton",
            font=body_font,
            padding=(12, 9),
            background=self.COLORS["panel"],
            foreground=self.COLORS["text"],
            bordercolor=self.COLORS["border"],
            relief="solid",
        )
        self.style.map("Secondary.TButton", background=[("active", self.COLORS["panel_alt"])], foreground=[("disabled", self.COLORS["muted"])])
        self.style.configure(
            "Danger.TButton",
            font=body_font,
            padding=(12, 9),
            foreground=self.COLORS["danger"],
            background=self.COLORS["danger_soft"],
            bordercolor=self.COLORS["danger"],
            relief="solid",
        )
        self.style.map("Danger.TButton", background=[("active", self.COLORS["danger_soft"])])
        self.style.configure(
            "Pause.TButton",
            font=(font_family, 10, "bold"),
            padding=(14, 10),
            foreground=self.COLORS["warning"],
            background=self.COLORS["warning_soft"],
            bordercolor=self.COLORS["warning"],
            relief="solid",
        )
        self.style.map("Pause.TButton", background=[("disabled", self.COLORS["panel_alt"]), ("active", self.COLORS["warning_soft"])])
        self.style.configure(
            "Resume.TButton",
            font=(font_family, 10, "bold"),
            padding=(14, 10),
            foreground=self.COLORS["success"],
            background=self.COLORS["success_soft"],
            bordercolor=self.COLORS["success"],
            relief="solid",
        )
        self.style.map("Resume.TButton", background=[("disabled", self.COLORS["panel_alt"]), ("active", self.COLORS["success_soft"])])
        self.style.configure("Nav.TButton", anchor="w", padding=(12, 8), background=self.COLORS["sidebar"], foreground=self.COLORS["text"], borderwidth=0)
        self.style.map("Nav.TButton", background=[("active", self.COLORS["panel_alt"])])
        self.style.configure("NavActive.TButton", anchor="w", padding=(12, 8), background=self.COLORS["primary_soft"], foreground=self.COLORS["primary"], borderwidth=0)
        self.style.map("NavActive.TButton", background=[("active", self.COLORS["primary_soft"])])
        self.style.configure(
            "Treeview",
            background=self.COLORS["panel"],
            fieldbackground=self.COLORS["panel"],
            foreground=self.COLORS["text"],
            rowheight=30,
            bordercolor=self.COLORS["border"],
            lightcolor=self.COLORS["border"],
            darkcolor=self.COLORS["border"],
            font=body_font,
        )
        self.style.configure(
            "Treeview.Heading",
            background=self.COLORS["table_header"],
            foreground=self.COLORS["muted"],
            font=(font_family, 9, "bold"),
            relief="flat",
            padding=(8, 9),
        )
        self.style.map("Treeview", background=[("selected", self.COLORS["table_selected"])], foreground=[("selected", self.COLORS["text"])])
        self.style.configure(
            "TEntry",
            padding=7,
            fieldbackground=self.COLORS["panel"],
            foreground=self.COLORS["text"],
            insertcolor=self.COLORS["text"],
        )
        self.style.configure(
            "TCombobox",
            padding=6,
            fieldbackground=self.COLORS["panel"],
            background=self.COLORS["panel"],
            foreground=self.COLORS["text"],
            arrowcolor=self.COLORS["text"],
            bordercolor=self.COLORS["border"],
            lightcolor=self.COLORS["border"],
            darkcolor=self.COLORS["border"],
            insertcolor=self.COLORS["text"],
        )
        self.style.map(
            "TCombobox",
            fieldbackground=[
                ("readonly", self.COLORS["panel_alt"]),
                ("disabled", self.COLORS["panel_alt"]),
            ],
            background=[
                ("readonly", self.COLORS["panel_alt"]),
                ("disabled", self.COLORS["panel_alt"]),
            ],
            foreground=[
                ("readonly", self.COLORS["text"]),
                ("disabled", self.COLORS["muted"]),
            ],
            selectbackground=[("readonly", self.COLORS["primary_soft"])],
            selectforeground=[("readonly", self.COLORS["text"])],
            arrowcolor=[
                ("readonly", self.COLORS["text"]),
                ("disabled", self.COLORS["muted"]),
            ],
        )
        self.style.configure("TCheckbutton", background=self.COLORS["panel"], foreground=self.COLORS["text"], font=body_font)
        self.style.configure(
            "Vertical.TScrollbar",
            background=self.COLORS["panel_alt"],
            troughcolor=self.COLORS["bg"],
            bordercolor=self.COLORS["border"],
            arrowcolor=self.COLORS["text"],
            darkcolor=self.COLORS["panel_alt"],
            lightcolor=self.COLORS["panel_alt"],
            relief="flat",
        )
        self.style.map("Vertical.TScrollbar", background=[("active", self.COLORS["primary_soft"])])
        self.style.configure(
            "Horizontal.TScrollbar",
            background=self.COLORS["panel_alt"],
            troughcolor=self.COLORS["bg"],
            bordercolor=self.COLORS["border"],
            arrowcolor=self.COLORS["text"],
            darkcolor=self.COLORS["panel_alt"],
            lightcolor=self.COLORS["panel_alt"],
            relief="flat",
        )
        self.style.map("Horizontal.TScrollbar", background=[("active", self.COLORS["primary_soft"])])

        if self.settings_window and self.settings_window.winfo_exists():
            self.settings_window.apply_theme(self.COLORS)

    def _build(self) -> None:
        shell = ttk.Frame(self.root, style="App.TFrame", padding=12)
        shell.pack(fill="both", expand=True)
        shell.columnconfigure(1, weight=1)
        shell.rowconfigure(0, weight=1)

        sidebar = ttk.Frame(shell, style="Sidebar.TFrame", padding=(12, 16))
        sidebar.grid(row=0, column=0, sticky="nsw")
        sidebar.configure(width=150)
        sidebar.grid_propagate(False)
        sidebar.rowconfigure(4, weight=1)
        ttk.Label(sidebar, text="StepShot", style="SidebarTitle.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Button(sidebar, text="◉  Gravação", style="NavActive.TButton").grid(row=1, column=0, sticky="ew", pady=(14, 2))
        ttk.Button(sidebar, text="⚙  Configurações", style="Nav.TButton", command=self.open_settings_window).grid(row=2, column=0, sticky="ew", pady=2)
        ttk.Button(sidebar, text="❓  Ajuda", style="Nav.TButton", command=self.open_help_window).grid(row=3, column=0, sticky="ew", pady=2)

        main = ttk.Frame(shell, style="App.TFrame")
        main.grid(row=0, column=1, sticky="nsew", padx=(12, 0))
        main.columnconfigure(0, weight=1)
        main.rowconfigure(2, weight=1)

        toolbar = ttk.Frame(main, style="Card.TFrame", padding=12)
        toolbar.grid(row=0, column=0, sticky="ew")
        toolbar.columnconfigure(0, weight=1)
        controls = ttk.Frame(toolbar, style="Panel.TFrame")
        controls.grid(row=0, column=0, sticky="w")
        extras = ttk.Frame(toolbar, style="Panel.TFrame")
        extras.grid(row=0, column=1, sticky="e")

        self.start_button = ttk.Button(controls, text="▶  Iniciar gravação", style="Primary.TButton", command=self.start_recording)
        self.pause_button = ttk.Button(controls, text="⏸  Pausar", style="Pause.TButton", command=self.pause_recording)
        self.resume_button = ttk.Button(controls, text="▷  Continuar", style="Resume.TButton", command=self.resume_recording)
        self.stop_button = ttk.Button(controls, text="■  Terminar", style="Secondary.TButton", command=self.stop_recording)
        self.clear_button = ttk.Button(extras, text="✕  Limpar", style="Danger.TButton", command=self.clear_recording)
        self.print_main_button = ttk.Button(extras, text="Print principal", style="Secondary.TButton", command=self.print_main_screen)
        self.print_settings_button = ttk.Button(extras, text="Print configurações", style="Secondary.TButton", command=self.print_settings_screen)
        for button in [self.start_button, self.pause_button, self.resume_button, self.stop_button]:
            button.pack(side="left", padx=(0, 8))
        self.print_main_button.pack(side="left", padx=(0, 8))
        self.print_settings_button.pack(side="left", padx=(0, 8))
        self.clear_button.pack(side="left")

        summary = ttk.Frame(main, style="Card.TFrame", padding=(14, 12))
        summary.grid(row=1, column=0, sticky="ew", pady=(10, 0))
        summary.columnconfigure(3, weight=1)
        self._build_metric(summary, 0, "Sessão", self.session_var)
        self._build_metric(summary, 1, "Monitor", self.monitor_var)
        self._build_metric(summary, 2, "Passos", self.steps_count_var)
        status_bar = ttk.Frame(summary, style="Inset.TFrame", padding=(12, 8))
        status_bar.grid(row=0, column=3, sticky="ew", padx=(14, 0))
        status_bar.columnconfigure(0, weight=1)
        ttk.Label(status_bar, text="STATUS", style="CardTitle.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(status_bar, textvariable=self.short_status_var, style="StatusLine.TLabel", wraplength=520, justify="left").grid(row=1, column=0, sticky="w", pady=(4, 0))

        steps_wrap = ttk.Frame(main, style="Card.TFrame", padding=12)
        steps_wrap.grid(row=2, column=0, sticky="nsew", pady=(10, 0))
        steps_wrap.columnconfigure(0, weight=1)
        steps_wrap.rowconfigure(2, weight=1)

        header = ttk.Frame(steps_wrap, style="Panel.TFrame")
        header.grid(row=0, column=0, sticky="ew")
        header.columnconfigure(0, weight=1)
        ttk.Label(header, text="Lista de passos capturados", style="SectionTitle.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(header, text="Clique duas vezes em um passo para editar a descrição ou as observações.", style="Muted.TLabel").grid(row=1, column=0, sticky="w", pady=(4, 0))
        step_actions = ttk.Frame(header, style="Panel.TFrame")
        step_actions.grid(row=0, column=1, rowspan=2, sticky="e")
        ttk.Button(step_actions, text="Editar passo", style="Secondary.TButton", command=self.edit_selected_step).pack(side="left", padx=(0, 8))
        ttk.Button(step_actions, text="Remover passo", style="Danger.TButton", command=self.remove_selected_step).pack(side="left")

        tree_wrap = ttk.Frame(steps_wrap, style="Inset.TFrame", padding=1)
        tree_wrap.grid(row=2, column=0, sticky="nsew", pady=(12, 0))
        tree_wrap.columnconfigure(0, weight=1)
        tree_wrap.rowconfigure(0, weight=1)

        columns = ("id", "tempo", "acao", "descricao", "elemento")
        self.steps_tree = ttk.Treeview(tree_wrap, columns=columns, show="headings", selectmode="browse")
        headings = {
            "id": ("ID", 70, "center"),
            "tempo": ("Tempo", 95, "center"),
            "acao": ("Ação", 140, "w"),
            "descricao": ("Descrição", 420, "w"),
            "elemento": ("Elemento", 380, "w"),
        }
        for key, (label, width, anchor) in headings.items():
            self.steps_tree.heading(key, text=label)
            self.steps_tree.column(key, width=width, anchor=anchor, stretch=(key in {"descricao", "elemento"}))
        self.steps_tree.grid(row=0, column=0, sticky="nsew")
        self.steps_tree.bind("<Double-Button-1>", lambda _event: self.edit_selected_step())

        tree_scroll = ttk.Scrollbar(tree_wrap, orient="vertical", command=self.steps_tree.yview)
        tree_scroll.grid(row=0, column=1, sticky="ns")
        self.steps_tree.configure(yscrollcommand=tree_scroll.set)

    def _build_metric(self, master: ttk.Frame, column: int, title: str, variable: tk.StringVar) -> None:
        card = ttk.Frame(master, style="Panel.TFrame")
        card.grid(row=0, column=column, sticky="w", padx=(0 if column == 0 else 18, 0))
        ttk.Label(card, text=title.upper(), style="CardTitle.TLabel").pack(anchor="w")
        ttk.Label(card, textvariable=variable, style="Value.TLabel", wraplength=220, justify="left").pack(anchor="w", pady=(4, 0))

    def _show_nav_message(self, label: str) -> None:
        self._set_status(f"Área '{label}' ainda não foi implementada.")

    def _current_metadata(self) -> ReportMetadata:
        return ReportMetadata(
            **{key: variable.get() or None for key, variable in self.metadata_vars.items()},
            extra_fields=dict(self.extra_metadata_values),
        )

    def _apply_metadata(self, metadata: ReportMetadata) -> None:
        self.template_var.set(self.template_labels.get(metadata.template_key or "default", self.template_var.get()))
        self.metadata_vars["template_key"].set(metadata.template_key or "default")
        self.metadata_vars["title"].set(metadata.title or "Relatório de Passos")
        self.metadata_vars["product"].set(metadata.product or "")
        self.metadata_vars["request_id"].set(metadata.request_id or "")
        self.metadata_vars["environment"].set(metadata.environment or "")
        self.metadata_vars["operation"].set(metadata.operation or "")
        self.metadata_vars["responsible"].set(metadata.responsible or "")
        self.metadata_vars["initial_notes"].set(metadata.initial_notes or "")
        self.extra_metadata_values = dict(metadata.extra_fields)

    def select_output_dir(self) -> None:
        selected = filedialog.askdirectory(initialdir=self.output_dir_var.get())
        if selected:
            self.output_dir_var.set(selected)

    def on_template_changed(self) -> None:
        selected_key = self.template_labels_reverse.get(self.template_var.get(), "default")
        self.metadata_vars["template_key"].set(selected_key)
        self._set_status(f"Template selecionado: {self.template_var.get()}")

    def on_profile_changed(self) -> None:
        key = self.profile_labels_reverse[self.profile_var.get()]
        overrides = self.custom_overrides if key == "custom" else None
        profile = self.controller.update_profile(key, overrides)
        self.controller.set_monitor(self.monitor_label_to_id[self.monitor_var.get()])
        if self.settings_window and self.settings_window.winfo_exists():
            self.settings_window.set_cdp_enabled(profile.get("chrome_cdp_enabled", False))
            self.settings_window.cdp_panel.configure_from_profile(profile)
        self._set_status(f"Perfil selecionado: {self.controller.current_profile['label']}")

    def on_monitor_changed(self) -> None:
        self.controller.set_monitor(self.monitor_label_to_id[self.monitor_var.get()])
        self._set_status(f"Monitor selecionado: {self.monitor_var.get()}")

    def on_theme_changed(self) -> None:
        key = self.theme_labels_reverse[self.theme_var.get()]
        self.current_theme_key = key
        self._save_theme_key(key)
        self._configure_styles()

    def _load_saved_theme_key(self) -> str:
        try:
            saved_key = self.ui_preferences.load().get("theme")
        except Exception:
            return "default"
        if saved_key == "prognum":
            return "azul"
        return saved_key if saved_key in self.THEMES else "default"

    def _save_theme_key(self, key: str) -> None:
        try:
            preferences = self.ui_preferences.load()
            preferences["theme"] = key
            self.ui_preferences.save(preferences)
        except Exception:
            pass

    def open_custom_config(self) -> None:
        profile = self.controller.settings_service.get_profile("custom")
        profile.update(self.custom_overrides)
        ConfigPanel(self.root, profile, self.save_custom_config)

    def save_custom_config(self, overrides: dict) -> None:
        self.custom_overrides = overrides
        if self.profile_labels_reverse[self.profile_var.get()] == "custom":
            self.controller.update_profile("custom", self.custom_overrides)
        self._set_status("Configuração personalizada atualizada.")

    def open_settings_window(self) -> None:
        if self.settings_window and self.settings_window.winfo_exists():
            self.settings_window.focus_force()
            return
        self.settings_window = SettingsWindow(
            self.root,
            output_dir_var=self.output_dir_var,
            on_select_output_dir=self.select_output_dir,
            profile_var=self.profile_var,
            profile_values=list(self.profile_map.values()),
            template_var=self.template_var,
            template_values=list(self.template_labels.values()),
            on_template_changed=self.on_template_changed,
            custom_profile_label=self.profile_labels["custom"],
            on_profile_changed=self.on_profile_changed,
            monitor_var=self.monitor_var,
            monitor_values=[item["label"] for item in self.monitor_options],
            on_monitor_changed=self.on_monitor_changed,
            theme_var=self.theme_var,
            theme_values=[self.theme_labels[key] for key in self.THEME_ORDER],
            on_theme_changed=self.on_theme_changed,
            on_open_custom_config=self.open_custom_config,
            on_connect_cdp=self.connect_cdp,
            theme_getter=lambda: self.COLORS,
            step_context_getter=self._current_debug_step_number,
            profile_getter=lambda: self.controller.current_profile,
        )
        self.settings_window.set_cdp_enabled(self.controller.current_profile.get("chrome_cdp_enabled", False))
        self.settings_window.cdp_panel.configure_from_profile(self.controller.current_profile)
        self.settings_window.protocol("WM_DELETE_WINDOW", self._close_settings_window)

    def _close_settings_window(self) -> None:
        if self.settings_window and self.settings_window.winfo_exists():
            self.settings_window.destroy()
        self.settings_window = None

    def open_help_window(self) -> None:
        if self.help_window and self.help_window.winfo_exists():
            self.help_window.focus_force()
            return

        self.help_window = tk.Toplevel(self.root)
        self.help_window.title("Ajuda")
        self.help_window.geometry("760x620")
        self.help_window.minsize(640, 520)
        self.help_window.configure(bg=self.COLORS["bg"])
        self.help_window.protocol("WM_DELETE_WINDOW", self._close_help_window)

        shell = ttk.Frame(self.help_window, style="App.TFrame", padding=16)
        shell.pack(fill="both", expand=True)
        shell.columnconfigure(0, weight=1)
        shell.rowconfigure(1, weight=1)

        header = ttk.Frame(shell, style="Card.TFrame", padding=16)
        header.grid(row=0, column=0, sticky="ew")
        header.columnconfigure(0, weight=1)
        ttk.Label(header, text="Como usar o StepShot", style="SectionTitle.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(
            header,
            text="Guia rápido para configurar, gravar, revisar e gerar o relatório final.",
            style="Muted.TLabel",
        ).grid(row=1, column=0, sticky="w", pady=(4, 0))

        body = ttk.Frame(shell, style="Card.TFrame", padding=16)
        body.grid(row=1, column=0, sticky="nsew", pady=(12, 0))
        body.columnconfigure(0, weight=1)
        body.rowconfigure(0, weight=1)

        help_text = (
            "1. Configuração inicial\n"
            "Abra Configurações para escolher o monitor, o tipo de captura, o tema visual e a pasta de saída.\n\n"
            "2. Tipo de captura\n"
            "Use Simples para gravações rápidas. Use Web / DevTools completo ou Personalizado quando precisar de mais detalhes técnicos.\n\n"
            "3. Configuração personalizada\n"
            "O botão Configuração personalizada só fica disponível quando o perfil Personalizado estiver selecionado.\n\n"
            "4. Iniciar a gravação\n"
            "Clique em Iniciar gravação para começar a capturar os passos da sessão.\n\n"
            "5. Pausar e continuar\n"
            "Durante a captura, use Pausar para interromper temporariamente e Continuar para retomar.\n\n"
            "6. Encerrar e salvar\n"
            "Clique em Terminar para encerrar a sessão, preencher os metadados e gerar o relatório HTML.\n\n"
            "7. Revisar os passos\n"
            "Na lista principal, dê dois cliques em um passo para editar a descrição ou adicionar observações.\n\n"
            "8. Recursos de navegador\n"
            "Use a integração com CDP apenas quando precisar capturar informações de páginas, console, rede ou elementos da aba.\n\n"
            "9. Limpar sessão\n"
            "Use Limpar para descartar a sessão atual e começar uma nova captura do zero.\n\n"
            "Atalhos úteis\n"
            "F8 cria uma captura manual.\n"
            "F9 pausa ou continua a gravação.\n"
            "ESC finaliza a gravação.\n"
        )

        text_wrap = ttk.Frame(body, style="Inset.TFrame", padding=1)
        text_wrap.grid(row=0, column=0, sticky="nsew")
        text_wrap.columnconfigure(0, weight=1)
        text_wrap.rowconfigure(0, weight=1)

        text = tk.Text(
            text_wrap,
            wrap="word",
            relief="flat",
            borderwidth=0,
            padx=12,
            pady=12,
            background=self.COLORS["panel_alt"],
            foreground=self.COLORS["text"],
            insertbackground=self.COLORS["text"],
        )
        text.grid(row=0, column=0, sticky="nsew")
        text.insert("1.0", help_text)
        text.configure(state="disabled")

        scroll = ttk.Scrollbar(text_wrap, orient="vertical", command=text.yview)
        scroll.grid(row=0, column=1, sticky="ns")
        text.configure(yscrollcommand=scroll.set)

    def _close_help_window(self) -> None:
        if self.help_window and self.help_window.winfo_exists():
            self.help_window.destroy()
        self.help_window = None

    def connect_cdp(self, websocket_url: str, debug_callback=None, callback=None) -> None:
        self.controller.set_cdp_debug_callback(debug_callback)

        def wrapped(done: bool, message: str) -> None:
            self._set_status(message if done else f"Erro CDP: {message}")
            if callback:
                callback(done, message)

        self.controller.connect_cdp_async(websocket_url, wrapped)

    def _current_debug_step_number(self) -> int:
        if self.controller.state.status in {"RECORDING", "PAUSED"}:
            return len(self.controller.state.steps) + 1
        if self.controller.state.steps:
            return self.controller.state.steps[-1].number
        return 0

    def start_recording(self) -> None:
        try:
            self.on_profile_changed()
            session = self.controller.start_recording(self.output_dir_var.get(), self._current_metadata())
            self._sync_session_banner(session)
            self._set_status("Gravação iniciada.")
            self._refresh_ui_state()
        except Exception as exc:
            messagebox.showerror("Erro", f"Não foi possível iniciar a gravação.\n{exc}")

    def pause_recording(self) -> None:
        self.controller.pause_recording()
        self._set_status("Gravação pausada.")
        self._refresh_ui_state()
        self._open_pause_preview()

    def resume_recording(self) -> None:
        self.controller.resume_recording()
        self._close_pause_preview()
        self._set_status("Gravação retomada.")
        self._refresh_ui_state()

    def stop_recording(self) -> None:
        self._run_report_flow(stop_first=True)

    def _run_report_flow(self, stop_first: bool) -> None:
        try:
            if stop_first:
                session = self.controller.stop_recording()
                if session:
                    self._sync_session_banner(session)
                self.refresh_steps()
                self._refresh_ui_state()
            self._close_pause_preview()
            if not self.controller.session:
                raise RuntimeError("Nenhuma sessão disponível para salvar.")

            dialog = ReportMetadataDialog(
                self.root,
                self._current_metadata(),
                self._confirm_report_save,
                self.COLORS,
                self.report_template_catalog,
                self.template_hint_path,
            )
            self.root.wait_window(dialog)
            if not dialog.result:
                self._set_status("Fluxo de relatório cancelado.")
        except Exception as exc:
            messagebox.showerror("Erro", f"Não foi possível concluir o fluxo do relatório.\n{exc}")

    def _confirm_report_save(self, metadata: ReportMetadata) -> None:
        self._apply_metadata(metadata)
        self.controller.set_metadata(metadata)
        artifacts = self.controller.persist_session_artifacts()
        report_names = [Path(path).name for path in artifacts.values()]
        report_path = ", ".join(report_names) if report_names else "relatorio"
        self._set_status(f"Relatório salvo: {Path(report_path).name}")

    def clear_recording(self) -> None:
        self._close_pause_preview()
        self.controller.reset_session()
        self._apply_metadata(ReportMetadata())
        for item in self.steps_tree.get_children():
            self.steps_tree.delete(item)
        self._step_iid_to_number.clear()
        self.session_var.set("Nenhuma sessão ativa")
        self._set_status("Sessão limpa.")
        self._refresh_ui_state()

    def refresh_steps(self) -> None:
        current_version = self.controller.step_change_version
        if current_version == self._last_steps_version:
            return
        self._last_steps_version = current_version
        for item in self.steps_tree.get_children():
            self.steps_tree.delete(item)
        self._step_iid_to_number.clear()
        for step in self.controller.state.steps:
            element = step.clicked_element_name or step.page_title or "-"
            iid = self.steps_tree.insert(
                "",
                "end",
                values=(f"{step.number:03d}", step.elapsed_time, step.action, step.description, element),
            )
            self._step_iid_to_number[iid] = step.number
        self.steps_count_var.set(f"{len(self.controller.state.steps)} passos")

    def edit_selected_step(self) -> None:
        selection = self.steps_tree.selection()
        if not selection:
            messagebox.showinfo("Passos", "Selecione um passo.")
            return
        step_number = self._step_iid_to_number.get(selection[0])
        if step_number is None:
            return
        step = next((item for item in self.controller.state.steps if item.number == step_number), None)
        if not step:
            messagebox.showwarning("Passos", "O passo selecionado não está mais disponível.")
            return
        StepEditor(self.root, step, self._save_step, self._remove_step)

    def remove_selected_step(self) -> None:
        selection = self.steps_tree.selection()
        if not selection:
            messagebox.showinfo("Passos", "Selecione um passo.")
            return
        step_number = self._step_iid_to_number.get(selection[0])
        if step_number is None:
            return
        self._remove_step(step_number)

    def _save_step(self, step_number: int, description: str, notes: str | None) -> None:
        self.controller.update_step(step_number, description, notes)
        self.refresh_steps()
        self._set_status(f"Passo {step_number:03d} atualizado.")
        if self.controller.state.status == "PAUSED":
            self._open_pause_preview(force_refresh=True)

    def _remove_step(self, step_number: int) -> None:
        self.controller.remove_step(step_number)
        self.refresh_steps()
        self._set_status(f"Passo {step_number:03d} removido.")
        if self.controller.state.status == "PAUSED":
            self._open_pause_preview(force_refresh=True)

    def _open_pause_preview(self, force_refresh: bool = False) -> None:
        if not self.controller.session:
            return
        session_dir = Path(self.controller.session.output_dir)
        if self.pause_preview_window and self.pause_preview_window.winfo_exists():
            if force_refresh:
                self.pause_preview_window.refresh_steps(self.controller.state.steps, session_dir)
            self.pause_preview_window.focus_force()
            return
        self.pause_preview_window = PausePreviewWindow(
            self.root,
            steps=self.controller.state.steps,
            session_dir=session_dir,
            colors=self.COLORS,
            on_close=self._close_pause_preview,
        )

    def _close_pause_preview(self) -> None:
        if self.pause_preview_window and self.pause_preview_window.winfo_exists():
            self.pause_preview_window.destroy()
        self.pause_preview_window = None

    def _print_capture_dir(self) -> Path:
        if self.controller.session:
            target = Path(self.controller.session.output_dir) / "ui_prints"
        else:
            target = Path(self.output_dir_var.get()).resolve() / "ui_prints"
        target.mkdir(parents=True, exist_ok=True)
        return target

    def _capture_window_to_file(self, window: tk.Misc, target_name: str) -> Path:
        window.update_idletasks()
        window.lift()
        x = window.winfo_rootx()
        y = window.winfo_rooty()
        width = window.winfo_width()
        height = window.winfo_height()
        image = ImageGrab.grab(bbox=(x, y, x + width, y + height))
        target = self._print_capture_dir() / target_name
        image.save(target)
        return target

    def _send_file_to_printer(self, target: Path) -> None:
        try:
            os.startfile(str(target), "print")
        except OSError as exc:
            raise RuntimeError(f"Falha ao enviar arquivo para impressão: {exc}") from exc

    def print_main_screen(self) -> None:
        try:
            target = self._capture_window_to_file(self.root, "tela_principal.png")
            self._send_file_to_printer(target)
            self._set_status(f"Tela principal enviada para impressão: {target.name}")
        except Exception as exc:
            messagebox.showerror("Impressão", str(exc))

    def print_settings_screen(self) -> None:
        if not self.settings_window or not self.settings_window.winfo_exists():
            messagebox.showinfo("Impressão", "Abra a janela Configurações para imprimir essa tela.")
            return
        try:
            target = self._capture_window_to_file(self.settings_window, "tela_configuracoes.png")
            self._send_file_to_printer(target)
            self._set_status(f"Tela de configurações enviada para impressão: {target.name}")
        except Exception as exc:
            messagebox.showerror("Impressão", str(exc))

    def _refresh_ui_state(self) -> None:
        state = self.controller.state.status
        self.state_var.set(state)
        self.timer_var.set(self.controller.time_service.elapsed_hhmmss())
        self.steps_count_var.set(f"{len(self.controller.state.steps)} passos")
        if self.controller.session:
            self._sync_session_banner(self.controller.session)

        state_matrix = {
            "READY": {
                self.start_button: "normal",
                self.pause_button: "disabled",
                self.resume_button: "disabled",
                self.stop_button: "disabled",
            },
            "RECORDING": {
                self.start_button: "disabled",
                self.pause_button: "normal",
                self.resume_button: "disabled",
                self.stop_button: "normal",
            },
            "PAUSED": {
                self.start_button: "disabled",
                self.pause_button: "disabled",
                self.resume_button: "normal",
                self.stop_button: "normal",
            },
            "STOPPED": {
                self.start_button: "normal",
                self.pause_button: "disabled",
                self.resume_button: "disabled",
                self.stop_button: "disabled",
            },
        }
        for button, button_state in state_matrix.get(state, {}).items():
            button.configure(state=button_state)

        if state == "RECORDING":
            self.pause_button.configure(style="Pause.TButton")
            self.resume_button.configure(style="Secondary.TButton")
        elif state == "PAUSED":
            self.pause_button.configure(style="Secondary.TButton")
            self.resume_button.configure(style="Resume.TButton")
        else:
            self.pause_button.configure(style="Pause.TButton")
            self.resume_button.configure(style="Resume.TButton")

    def _poll_controller(self) -> None:
        self.controller.process_pending_events(self._set_status_from_event)
        self.refresh_steps()
        self._refresh_ui_state()
        self.root.after(self.POLL_MS, self._poll_controller)

    def _set_status_from_event(self, message: str) -> None:
        self._set_status(message)

    def _sync_session_banner(self, session: RecordingSession) -> None:
        self.session_var.set(session.session_id)

    def _set_status(self, message: str) -> None:
        self.status_var.set(message)
        short = message.strip()
        if len(short) > 110:
            short = short[:107].rstrip() + "..."
        self.short_status_var.set(short)

    def open_help_window(self) -> None:
        if self.help_window and self.help_window.winfo_exists():
            self.help_window.focus_force()
            return
        self.help_window = HelpWindow(self.root, self.COLORS, self._close_help_window)


def main() -> None:
    root = tk.Tk()
    MainWindow(root)
    root.mainloop()


MainWindow.THEMES = THEMES
MainWindow.THEME_ORDER = THEME_ORDER
