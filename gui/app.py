from __future__ import annotations

import logging
import sys
from pathlib import Path
from tkinter import TclError
import tkinter as tk

import customtkinter as ctk

from core import (
    GPUOptimizer,
    ClipboardMonitor,
    RegistryBackup,
    StartupManager,
    SystemCleaner,
    SystemMonitor,
    SystemOptimizer,
)
from utils import get_documents_path, is_admin

from .frames.analysis_frame import AnalysisFrame
from .frames.dashboard_frame import DashboardFrame
from .frames.gpu_frame import GPUFrame
from .frames.games_frame import GamesFrame
from .frames.clipboard_frame import ClipboardFrame
from .frames.memory_frame import MemoryFrame
from .frames.monitor_frame import MonitorFrame
from .frames.startup_frame import StartupFrame
from .frames.storage_frame import StorageFrame
from .i18n import LANGUAGES, translate
from .settings import SettingsStore
from utils import TaskRunner

logger = logging.getLogger("OptimizerSystems.GUI")


def resource_path(relative_path: Path) -> Path:
    base_path = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return base_path / relative_path


class OptimizerApp(ctk.CTk):
    """Main application shell, including persistent appearance and language controls."""

    def __init__(self):
        self.settings_store = SettingsStore()
        self.settings = self.settings_store.load()
        ctk.set_appearance_mode(self.settings.appearance)
        ctk.set_widget_scaling(self.settings.font_scale)
        ctk.set_default_color_theme("blue")

        super().__init__()
        self._configure_responsive_geometry()
        self._set_window_icon()
        self._build_menu()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        self.backup_mgr = RegistryBackup(self._backup_path())
        self.cleaner = SystemCleaner()
        self.optimizer = SystemOptimizer(self.backup_mgr)
        self.monitor = SystemMonitor()
        self.startup_mgr = StartupManager(self.backup_mgr)
        self.gpu_opt = GPUOptimizer(self.backup_mgr)
        self.clipboard_monitor = ClipboardMonitor()
        self.task_runner = TaskRunner(self)

        self._build_shell()

    def _configure_responsive_geometry(self) -> None:
        """Choose a comfortable size without exceeding the current display."""
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        width = min(1120, max(900, int(screen_width * 0.82)))
        height = min(760, max(620, int(screen_height * 0.82)))
        width = min(width, screen_width - 40)
        height = min(height, screen_height - 80)
        self.geometry(f"{width}x{height}")
        self.minsize(min(900, width), min(620, height))

    def t(self, key: str, **values: object) -> str:
        return translate(self.settings.language, key, **values)

    def _backup_path(self) -> Path:
        try:
            path = get_documents_path() / "OptimizerSystems" / "registry_backups.json"
            path.parent.mkdir(parents=True, exist_ok=True)
            return path
        except OSError as exc:
            fallback = self.settings_store.path.parent / "registry_backups.json"
            logger.warning("Usando local alternativo para backups: %s", exc)
            return fallback

    def _set_window_icon(self) -> None:
        icon_path = resource_path(Path("Imagens") / "app_icon.ico")
        if not icon_path.exists():
            logger.warning("Ícone da janela não encontrado: %s", icon_path)
            return
        try:
            self.iconbitmap(str(icon_path))
        except TclError as exc:
            logger.warning("Não foi possível aplicar o ícone da janela: %s", exc)

    def _build_shell(self) -> None:
        self.title(self.t("app_title"))
        self._build_header()
        self._build_tabs()
        self._build_status_bar()

    def _build_menu(self) -> None:
        menu = tk.Menu(self)
        file_menu = tk.Menu(menu, tearoff=False)
        file_menu.add_command(label=self.t("menu_dashboard"), command=lambda: self._select_tab("dashboard"))
        file_menu.add_separator()
        file_menu.add_command(label=self.t("menu_exit"), command=self._on_close)
        menu.add_cascade(label=self.t("menu_file"), menu=file_menu)

        view_menu = tk.Menu(menu, tearoff=False)
        view_menu.add_command(label=self.t("menu_dashboard"), command=lambda: self._select_tab("dashboard"))
        for identifier, label in (self.tab_names.items() if hasattr(self, "tab_names") else ()):
            view_menu.add_command(label=label, command=lambda identifier=identifier: self._select_tab(identifier))
        menu.add_cascade(label=self.t("menu_view"), menu=view_menu)

        display_menu = tk.Menu(menu, tearoff=False)
        theme_menu = tk.Menu(display_menu, tearoff=False)
        for label, appearance in (
            (self.t("appearance_system"), "system"),
            (self.t("appearance_dark"), "dark"),
            (self.t("appearance_light"), "light"),
        ):
            theme_menu.add_command(label=label, command=lambda value=appearance: self._set_appearance(value))
        display_menu.add_cascade(label=self.t("display_theme"), menu=theme_menu)

        font_menu = tk.Menu(display_menu, tearoff=False)
        for label, scale in (
            (self.t("font_small"), 0.9),
            (self.t("font_normal"), 1.0),
            (self.t("font_large"), 1.15),
            (self.t("font_extra_large"), 1.3),
        ):
            font_menu.add_command(label=label, command=lambda value=scale: self._set_font_scale(value))
        display_menu.add_cascade(label=self.t("display_font_size"), menu=font_menu)

        profile_menu = tk.Menu(display_menu, tearoff=False)
        for label, profile in (
            (self.t("profile_balanced"), "balanced"),
            (self.t("profile_gaming"), "gaming"),
            (self.t("profile_work"), "work"),
            (self.t("profile_power_saving"), "power_saving"),
        ):
            profile_menu.add_command(
                label=label, command=lambda value=profile: self._set_usage_profile(value)
            )
        display_menu.add_cascade(label=self.t("display_profile"), menu=profile_menu)
        menu.add_cascade(label=self.t("menu_display"), menu=display_menu)

        tools_menu = tk.Menu(menu, tearoff=False)
        tools_menu.add_command(label=self.t("dashboard_analysis"), command=lambda: self._select_tab("analysis"))
        tools_menu.add_command(label=self.t("dashboard_storage"), command=lambda: self._select_tab("storage"))
        tools_menu.add_command(label=self.t("dashboard_startup"), command=lambda: self._select_tab("startup"))
        menu.add_cascade(label=self.t("menu_tools"), menu=tools_menu)

        help_menu = tk.Menu(menu, tearoff=False)
        help_menu.add_command(label=self.t("menu_about"), command=self._show_about)
        menu.add_cascade(label=self.t("menu_help"), menu=help_menu)
        self.configure(menu=menu)
        self.main_menu = menu

    def _build_header(self) -> None:
        self.header = ctk.CTkFrame(self, corner_radius=0)
        self.header.pack(fill="x", padx=0, pady=0)

        title_area = ctk.CTkFrame(self.header, fg_color="transparent")
        title_area.pack(side="left", padx=24, pady=14)
        ctk.CTkLabel(
            title_area, text=self.t("app_title"), font=ctk.CTkFont(size=22, weight="bold")
        ).pack(anchor="w")
        ctk.CTkLabel(
            title_area,
            text=self.t("app_subtitle"),
            text_color=("#5D6470", "#A9B2C3"),
        ).pack(anchor="w")

        controls = ctk.CTkFrame(self.header, fg_color="transparent")
        controls.pack(side="right", padx=24, pady=16)

        ctk.CTkLabel(controls, text=self.t("language")).grid(row=0, column=0, padx=(0, 8))
        self.language_names = {name: code for code, name in LANGUAGES.items()}
        selected_language = LANGUAGES[self.settings.language]
        self.language_menu = ctk.CTkOptionMenu(
            controls,
            values=list(self.language_names),
            variable=ctk.StringVar(value=selected_language),
            command=self._change_language,
            width=150,
        )
        self.language_menu.grid(row=0, column=1, padx=(0, 18))

        ctk.CTkLabel(controls, text=self.t("appearance")).grid(row=0, column=2, padx=(0, 8))
        self.appearance_names = {
            self.t("appearance_system"): "system",
            self.t("appearance_dark"): "dark",
            self.t("appearance_light"): "light",
        }
        current_appearance = next(
            label
            for label, value in self.appearance_names.items()
            if value == self.settings.appearance
        )
        self.appearance_menu = ctk.CTkOptionMenu(
            controls,
            values=list(self.appearance_names),
            variable=ctk.StringVar(value=current_appearance),
            command=self._change_appearance,
            width=140,
        )
        self.appearance_menu.grid(row=0, column=3)

    def _build_tabs(self) -> None:
        self.tabview = ctk.CTkTabview(self, segmented_button_selected_color="#2563EB")
        self.tabview.pack(padx=24, pady=(20, 10), fill="both", expand=True)

        tabs = (
            ("dashboard", "tab_dashboard"),
            ("analysis", "tab_analysis"),
            ("monitor", "tab_monitor"),
            ("memory", "tab_memory"),
            ("storage", "tab_storage"),
            ("startup", "tab_startup"),
            ("gpu", "tab_gpu"),
            ("games", "tab_games"),
            ("clipboard", "tab_clipboard"),
        )
        self.tab_names: dict[str, str] = {}
        for identifier, label_key in tabs:
            label = self.t(label_key)
            self.tab_names[identifier] = label
            self.tabview.add(label)

        translator = self.t
        self.dashboard_frame = DashboardFrame(
            self.tabview.tab(self.tab_names["dashboard"]), self.monitor, self.cleaner,
            translator, self.task_runner, self._select_tab,
        )
        self.dashboard_frame.pack(fill="both", expand=True)
        self.analysis_frame = AnalysisFrame(
            self.tabview.tab(self.tab_names["analysis"]), self.optimizer, self.cleaner, translator,
            self.task_runner,
        )
        self.analysis_frame.pack(fill="both", expand=True)
        self.monitor_frame = MonitorFrame(
            self.tabview.tab(self.tab_names["monitor"]), self.monitor, translator
        )
        self.monitor_frame.pack(fill="both", expand=True)
        self.memory_frame = MemoryFrame(
            self.tabview.tab(self.tab_names["memory"]), self.backup_mgr, self.optimizer, translator,
            self.task_runner,
        )
        self.memory_frame.pack(fill="both", expand=True)
        self.storage_frame = StorageFrame(
            self.tabview.tab(self.tab_names["storage"]), self.optimizer, self.cleaner, translator,
            self.task_runner,
        )
        self.storage_frame.pack(fill="both", expand=True)
        self.startup_frame = StartupFrame(
            self.tabview.tab(self.tab_names["startup"]), self.startup_mgr, translator,
            self.task_runner
        )
        self.startup_frame.pack(fill="both", expand=True)
        self.gpu_frame = GPUFrame(
            self.tabview.tab(self.tab_names["gpu"]), self.gpu_opt, translator, self.task_runner
        )
        self.gpu_frame.pack(fill="both", expand=True)
        self.games_frame = GamesFrame(
            self.tabview.tab(self.tab_names["games"]), translator, self.task_runner
        )
        self.games_frame.pack(fill="both", expand=True)
        self.clipboard_frame = ClipboardFrame(
            self.tabview.tab(self.tab_names["clipboard"]), self.clipboard_monitor, translator
        )
        self.clipboard_monitor.on_event = lambda event: self.after(0, self.clipboard_frame.add_event, event)
        self.clipboard_frame.pack(fill="both", expand=True)
        self._build_menu()

    def _select_tab(self, identifier: str) -> None:
        if hasattr(self, "tab_names") and identifier in self.tab_names:
            self.tabview.set(self.tab_names[identifier])
            if identifier == "dashboard" and hasattr(self, "dashboard_frame"):
                self.dashboard_frame.refresh()

    def _show_about(self) -> None:
        from tkinter import messagebox
        messagebox.showinfo(self.t("menu_about"), self.t("about_text"))

    def _build_status_bar(self) -> None:
        self.status_bar = ctk.CTkFrame(self, corner_radius=0, height=36)
        self.status_bar.pack(fill="x", side="bottom")
        self.status_label = ctk.CTkLabel(self.status_bar, text=self.t("ready"), anchor="w")
        self.status_label.pack(side="left", padx=24, pady=7)
        self.status_progress = ctk.CTkProgressBar(self.status_bar, width=160, mode="indeterminate")
        self.status_progress.pack(side="right", padx=(0, 18), pady=12)
        self.status_progress.stop()
        privilege = self.t("admin") if is_admin() else self.t("standard_user")
        color = "#15803D" if is_admin() else "#B45309"
        ctk.CTkLabel(
            self.status_bar,
            text=f"● {privilege}",
            text_color=color,
            anchor="e",
        ).pack(side="right", padx=24, pady=7)

    def _change_language(self, display_name: str) -> None:
        language = self.language_names.get(display_name)
        if not language or language == self.settings.language:
            return
        self.settings.language = language
        self._save_settings()
        self._rebuild_shell()

    def _change_appearance(self, display_name: str) -> None:
        appearance = self.appearance_names.get(display_name)
        if not appearance:
            return
        self._set_appearance(appearance)

    def _set_appearance(self, appearance: str) -> None:
        if appearance not in {"system", "dark", "light"}:
            return
        self.settings.appearance = appearance
        ctk.set_appearance_mode(appearance)
        self._save_settings()

    def _set_font_scale(self, scale: float) -> None:
        if scale not in self.settings_store.VALID_FONT_SCALES:
            return
        self.settings.font_scale = scale
        ctk.set_widget_scaling(scale)
        self._save_settings()
        self._rebuild_shell()

    def _set_usage_profile(self, profile: str) -> None:
        if profile not in self.settings_store.VALID_USAGE_PROFILES:
            return
        self.settings.usage_profile = profile
        self._save_settings()
        self.update_status(self.t("profile_selected", profile=self.t(f"profile_{profile}")))
        self.status_progress.stop()

    def _rebuild_shell(self) -> None:
        clipboard_was_running = self.clipboard_monitor.running
        self.clipboard_monitor.stop()
        self.tabview.destroy()
        self.header.destroy()
        self.status_bar.destroy()
        self._build_shell()
        if clipboard_was_running:
            self.clipboard_monitor.start()

    def _save_settings(self) -> None:
        try:
            self.settings_store.save(self.settings)
        except OSError as exc:
            logger.warning("Não foi possível salvar preferências: %s", exc)

    def update_status(self, text: str) -> None:
        if self.winfo_exists():
            self.status_label.configure(text=text)
            if text in (self.t("ready"), self.t("error")):
                self.status_progress.stop()
            else:
                self.status_progress.start()
        logger.info("Status: %s", text)

    def _on_close(self) -> None:
        if hasattr(self, "games_frame"):
            self.games_frame.manager.restore()
        self.clipboard_monitor.stop()
        self.task_runner.shutdown()
        self._save_settings()
        self.destroy()
