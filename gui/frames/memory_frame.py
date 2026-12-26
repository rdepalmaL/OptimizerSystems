from __future__ import annotations

from collections.abc import Callable
from tkinter import messagebox

import customtkinter as ctk
from utils.task_runner import OperationBusyError

from core.backup import MANUAL_BACKUP_ITEMS
from core.standby_cleaner import StandbyCleaner
from utils.helpers import format_bytes
from ..responsive import bind_responsive_row


class MemoryFrame(ctk.CTkFrame):
    """Recovery controls without exposing obsolete cache-registry tweaks."""

    BACKUP_ITEMS = MANUAL_BACKUP_ITEMS

    def __init__(self, master, backup_mgr, optimizer, translate: Callable[..., str], task_runner):
        super().__init__(master, fg_color="transparent")
        self.backup_mgr = backup_mgr
        self.optimizer = optimizer
        self.standby_cleaner = StandbyCleaner()
        self.t = translate
        self.task_runner = task_runner
        self.is_running = False
        self._setup_ui()

    def _setup_ui(self) -> None:
        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=16, pady=(10, 16))

        header = ctk.CTkFrame(scroll, fg_color="transparent")
        header.pack(fill="x", padx=22, pady=(24, 16))
        ctk.CTkLabel(
            header, text=self.t("memory_title"), font=ctk.CTkFont(size=20, weight="bold")
        ).pack(anchor="w")
        ctk.CTkLabel(
            header,
            text=self.t("memory_subtitle"),
            justify="left",
            wraplength=800,
            text_color=("#5D6470", "#A9B2C3"),
        ).pack(anchor="w", pady=(5, 0))

        backup_card = ctk.CTkFrame(scroll, corner_radius=14)
        backup_card.pack(fill="x", padx=22, pady=8)
        content = ctk.CTkFrame(backup_card, fg_color="transparent")
        content.pack(fill="x", padx=22, pady=22)
        ctk.CTkLabel(
            content, text=self.t("backup_title"), font=ctk.CTkFont(size=16, weight="bold")
        ).pack(anchor="w")
        ctk.CTkLabel(
            content,
            text=self.t("backup_description"),
            justify="left",
            wraplength=760,
            text_color=("#5D6470", "#A9B2C3"),
        ).pack(anchor="w", pady=(5, 16))
        actions = ctk.CTkFrame(content, fg_color="transparent")
        actions.pack(anchor="w")
        backup_button = ctk.CTkButton(
            actions, text=self.t("create_backup"), command=self._create_backup, width=185
        )
        backup_button.pack(side="left", padx=(0, 10))
        restore_button = ctk.CTkButton(
            actions,
            text=self.t("restore_backup"),
            command=self._restore_backup,
            width=185,
            fg_color="#B91C1C",
            hover_color="#991B1B",
        )
        restore_button.pack(side="left")
        point_button = ctk.CTkButton(
            actions,
            text=self.t("create_restore_point"),
            command=self._create_restore_point,
            width=190,
        )
        point_button.pack(side="left", padx=(10, 0))
        bind_responsive_row(actions, [backup_button, restore_button, point_button], breakpoint=760)

        diagnostic_card = ctk.CTkFrame(scroll, corner_radius=14, fg_color=("#EFF6FF", "#172554"))
        diagnostic_card.pack(fill="x", padx=22, pady=8)
        ctk.CTkLabel(
            diagnostic_card,
            text=self.t("memory_diagnostics_title"),
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=("#1D4ED8", "#93C5FD"),
        ).pack(anchor="w", padx=22, pady=(18, 4))
        ctk.CTkLabel(
            diagnostic_card,
            text=self.t("memory_diagnostics_description"),
            justify="left",
            wraplength=780,
            text_color=("#1E40AF", "#BFDBFE"),
        ).pack(anchor="w", padx=22, pady=(0, 10))
        self.memory_diagnostic_label = ctk.CTkLabel(
            diagnostic_card,
            text=self.t("memory_diagnostics_ready"),
            justify="left",
            anchor="w",
            text_color=("#1E3A8A", "#DBEAFE"),
        )
        self.memory_diagnostic_label.pack(fill="x", padx=22, pady=(0, 10))
        ctk.CTkButton(
            diagnostic_card,
            text=self.t("memory_diagnostics_action"),
            command=self._run_memory_diagnostic,
            width=230,
        ).pack(anchor="w", padx=22, pady=(0, 18))

        standby_card = ctk.CTkFrame(scroll, corner_radius=14, fg_color=("#EFF6FF", "#172554"))
        standby_card.pack(fill="x", padx=22, pady=8)
        ctk.CTkLabel(
            standby_card,
            text=self.t("standby_title"),
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=("#1D4ED8", "#93C5FD"),
        ).pack(anchor="w", padx=22, pady=(18, 4))
        ctk.CTkLabel(
            standby_card,
            text=self.t("standby_description"),
            justify="left",
            wraplength=780,
            text_color=("#1E40AF", "#BFDBFE"),
        ).pack(anchor="w", padx=22, pady=(0, 14))
        ctk.CTkButton(
            standby_card,
            text=self.t("standby_action"),
            command=self._clear_standby,
            width=220,
        ).pack(anchor="w", padx=22, pady=(0, 18))

    def _update_status(self, text: str) -> None:
        node = self
        while node:
            if hasattr(node, "update_status"):
                node.update_status(text)
                return
            node = getattr(node, "master", None)

    def _run_in_thread(self, title: str, task_fn, success_message: str) -> None:
        if self.is_running:
            messagebox.showwarning(self.t("warning"), self.t("operation_running"))
            return
        self.is_running = True
        self._update_status(self.t("running", title=title))

        try:
            self.task_runner.submit(
                task_fn,
                lambda _result: self._on_success(success_message),
                lambda exc: self._on_error(title, exc),
                exclusive=True,
                operation_name=title,
            )
        except OperationBusyError as exc:
            self.is_running = False
            messagebox.showwarning(self.t("warning"), str(exc))

    def _schedule(self, callback) -> None:
        try:
            self.after(0, callback)
        except RuntimeError:
            pass

    def _on_success(self, message: str) -> None:
        self.is_running = False
        self._update_status(self.t("ready"))
        messagebox.showinfo(self.t("success"), message)

    def _on_error(self, title: str, exc: Exception) -> None:
        self.is_running = False
        self._update_status(self.t("error"))
        messagebox.showerror(self.t("error"), self.t("operation_failed", title=title, error=exc))

    def _create_backup(self) -> None:
        self._run_in_thread(
            self.t("create_backup"),
            lambda: self.backup_mgr.create_backup(
                list(self.BACKUP_ITEMS), description="Manual backup from OptimizerSystems"
            ),
            self.t("create_backup_success"),
        )

    def _restore_backup(self) -> None:
        if messagebox.askyesno(self.t("confirm"), self.t("restore_warning")):
            self._run_in_thread(
                self.t("restore_backup"),
                self.backup_mgr.restore_backup,
                self.t("restore_backup_success"),
            )

    def _create_restore_point(self) -> None:
        if messagebox.askyesno(self.t("confirm"), self.t("restore_point_warning")):
            self._run_in_thread(
                self.t("create_restore_point"),
                self.optimizer.create_restore_point,
                self.t("restore_point_success"),
            )

    def _clear_standby(self) -> None:
        if not messagebox.askyesno(self.t("confirm"), self.t("standby_confirm")):
            return
        self._run_in_thread(
            self.t("standby_action"),
            self.standby_cleaner.clear,
            self.t("standby_done"),
        )

    def _run_memory_diagnostic(self) -> None:
        def worker() -> None:
            try:
                data = self.optimizer.get_memory_diagnostics()
                caches = data["cpu_caches_kb"]
                result = self.t(
                    "memory_diagnostics_result",
                    ram=format_bytes(data["total_ram_kb"] * 1024),
                    l2=f"{caches.get('l2', 0)} KB",
                    l3=f"{caches.get('l3', 0)} KB",
                )
                self._schedule(lambda: self.memory_diagnostic_label.configure(text=result))
            except Exception as exc:  # noqa: BLE001 - diagnostic failures are shown in the UI
                self._schedule(
                    lambda: self.memory_diagnostic_label.configure(
                        text=self.t("memory_diagnostics_error", error=exc)
                    )
                )

        self.task_runner.submit(worker)
