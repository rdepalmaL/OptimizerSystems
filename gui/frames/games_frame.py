from __future__ import annotations

import threading
from collections.abc import Callable
from tkinter import messagebox

import customtkinter as ctk

from core.game_profiles import GAME_PROFILES, GamePriorityManager, GameProfile


class GamesFrame(ctk.CTkFrame):
    def __init__(self, master, translate: Callable[..., str], task_runner=None):
        super().__init__(master, fg_color="transparent")
        self.t = translate
        self.task_runner = task_runner
        self.manager = GamePriorityManager()
        self._setup_ui()

    def _setup_ui(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=22, pady=(24, 12))
        ctk.CTkLabel(header, text=self.t("games_title"), font=ctk.CTkFont(size=20, weight="bold")).pack(anchor="w")
        ctk.CTkLabel(header, text=self.t("games_subtitle"), justify="left", wraplength=820, text_color=("#5D6470", "#A9B2C3")).pack(anchor="w", pady=(4, 0))

        card = ctk.CTkScrollableFrame(self, fg_color="transparent")
        card.pack(fill="both", expand=True, padx=16, pady=(0, 16))
        for profile in GAME_PROFILES:
            row = ctk.CTkFrame(card, corner_radius=12)
            row.pack(fill="x", padx=6, pady=5)
            ctk.CTkLabel(row, text=profile.name, anchor="w", width=220).pack(side="left", padx=16, pady=12)
            ctk.CTkButton(row, text=self.t("prioritize_game"), width=190, command=lambda p=profile: self._prioritize(p)).pack(side="right", padx=(6, 16), pady=8)

        actions = ctk.CTkFrame(self, fg_color="transparent")
        actions.pack(fill="x", padx=22, pady=(0, 16))
        ctk.CTkButton(actions, text=self.t("restore_game_priority"), command=self._restore).pack(side="left")
        self.status = ctk.CTkLabel(actions, text=self.t("no_game_priority"), anchor="w")
        self.status.pack(side="left", padx=16)

    def _prioritize(self, profile: GameProfile) -> None:
        if not messagebox.askyesno(self.t("confirm"), self.t("confirm_game_priority", name=profile.name)):
            return
        def task():
            return self.manager.apply(profile)

        def success(changed):
            if changed:
                self.status.configure(text=self.t("game_priority_applied", count=changed))
            else:
                messagebox.showinfo(self.t("warning"), self.t("game_not_running"))

        if self.task_runner:
            try:
                self.task_runner.submit(task, success, lambda exc: messagebox.showerror(self.t("error"), str(exc)), exclusive=True, operation_name=self.t("prioritize_game"))
            except RuntimeError as exc:
                messagebox.showwarning(self.t("warning"), str(exc))
        else:
            try:
                success(task())
            except Exception as exc:  # noqa: BLE001
                messagebox.showerror(self.t("error"), str(exc))

    def _restore(self) -> None:
        def task():
            return self.manager.restore()

        def success(restored):
            self.status.configure(text=self.t("game_priority_restored", count=restored))

        if self.task_runner:
            try:
                self.task_runner.submit(
                    task, success,
                    lambda exc: messagebox.showerror(self.t("error"), str(exc)),
                    exclusive=True, operation_name=self.t("restore_game_priority"),
                )
            except RuntimeError as exc:
                messagebox.showwarning(self.t("warning"), str(exc))
        else:
            success(task())
