from __future__ import annotations

from collections.abc import Callable
from tkinter import messagebox

import customtkinter as ctk


class StartupFrame(ctk.CTkFrame):
    def __init__(self, master, startup_mgr, translate: Callable[..., str], task_runner):
        super().__init__(master, fg_color="transparent")
        self.startup_mgr = startup_mgr
        self.t = translate
        self.task_runner = task_runner
        self.refresh_in_progress = False
        self._setup_ui()
        self.refresh_list()

    def _setup_ui(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=22, pady=(24, 12))
        title = ctk.CTkFrame(header, fg_color="transparent")
        title.pack(side="left")
        ctk.CTkLabel(
            title, text=self.t("startup_title"), font=ctk.CTkFont(size=20, weight="bold")
        ).pack(anchor="w")
        ctk.CTkLabel(
            title, text=self.t("startup_subtitle"), text_color=("#5D6470", "#A9B2C3")
        ).pack(anchor="w", pady=(4, 0))
        self.refresh_button = ctk.CTkButton(
            header, text=self.t("refresh"), width=110, command=self.refresh_list
        )
        self.refresh_button.pack(side="right", pady=6)

        self.scroll_frame = ctk.CTkScrollableFrame(self, corner_radius=12)
        self.scroll_frame.pack(fill="both", expand=True, padx=18, pady=(0, 18))

    def refresh_list(self) -> None:
        if self.refresh_in_progress:
            return
        self.refresh_in_progress = True
        self.refresh_button.configure(state="disabled")
        for widget in self.scroll_frame.winfo_children():
            widget.destroy()

        def task() -> None:
            try:
                items = self.startup_mgr.get_startup_items()
                self._schedule(lambda: self._populate_list(items))
            except Exception as exc:  # noqa: BLE001 - worker errors are presented to the user
                self._schedule(lambda exc=exc: self._show_refresh_error(exc))

        self.task_runner.submit(task)

    def _schedule(self, callback) -> None:
        try:
            self.after(0, callback)
        except RuntimeError:
            pass

    def _show_refresh_error(self, exc: Exception) -> None:
        self.refresh_in_progress = False
        self.refresh_button.configure(state="normal")
        messagebox.showerror(self.t("error"), str(exc))

    def _populate_list(self, items: list[dict[str, str]]) -> None:
        self.refresh_in_progress = False
        self.refresh_button.configure(state="normal")
        if not items:
            ctk.CTkLabel(self.scroll_frame, text=self.t("no_startup_items")).pack(pady=26)
            return

        for item in items:
            item_row = ctk.CTkFrame(self.scroll_frame, corner_radius=9)
            item_row.pack(fill="x", pady=4, padx=4)
            command = item["command"]
            if len(command) > 90:
                command = f"{command[:87]}…"
            info = ctk.CTkFrame(item_row, fg_color="transparent")
            info.pack(side="left", fill="x", expand=True, padx=14, pady=10)
            ctk.CTkLabel(
                info, text=f"{item['name']}  ·  {item['hive']}", anchor="w", font=ctk.CTkFont(weight="bold")
            ).pack(anchor="w")
            ctk.CTkLabel(
                info, text=command, anchor="w", text_color=("#5D6470", "#A9B2C3")
            ).pack(anchor="w", pady=(2, 0))
            ctk.CTkButton(
                item_row,
                text=self.t("disable"),
                width=100,
                fg_color="#B91C1C",
                hover_color="#991B1B",
                command=lambda n=item["name"], h=item["hive"]: self._confirm_remove(n, h),
            ).pack(side="right", padx=14)

    def _confirm_remove(self, name: str, hive: str) -> None:
        if not messagebox.askyesno(
            self.t("confirm"), self.t("confirm_disable_startup", name=name)
        ):
            return

        def task() -> None:
            try:
                self.startup_mgr.remove_startup_item(name, hive)
                self._schedule(lambda: self._removed(name))
            except (PermissionError, OSError, RuntimeError) as exc:
                self._schedule(
                    lambda exc=exc: messagebox.showerror(self.t("error"), str(exc))
                )

        self.task_runner.submit(task)

    def _removed(self, name: str) -> None:
        messagebox.showinfo(self.t("success"), self.t("startup_disabled", name=name))
        self.refresh_list()
