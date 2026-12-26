from __future__ import annotations

from collections.abc import Callable
from tkinter import messagebox

import customtkinter as ctk
from utils.task_runner import OperationBusyError


class GPUFrame(ctk.CTkFrame):
    def __init__(self, master, gpu_opt, translate: Callable[..., str], task_runner):
        super().__init__(master, fg_color="transparent")
        self.gpu_opt = gpu_opt
        self.t = translate
        self.task_runner = task_runner
        self.is_running = False
        self._setup_ui()

    def _setup_ui(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=22, pady=(24, 12))
        ctk.CTkLabel(
            header, text=self.t("gpu_title"), font=ctk.CTkFont(size=20, weight="bold")
        ).pack(anchor="w")
        ctk.CTkLabel(
            header, text=self.t("gpu_subtitle"), text_color=("#5D6470", "#A9B2C3")
        ).pack(anchor="w", pady=(4, 0))
        names = self.gpu_opt.get_gpu_names()
        gpu_text = ", ".join(names) if names else self.t("gpu_not_detected")
        ctk.CTkLabel(
            header,
            text=self.t("gpu_detected", name=gpu_text),
            text_color=("#5D6470", "#A9B2C3"),
            wraplength=850,
            justify="left",
        ).pack(anchor="w", pady=(10, 0))

        content = ctk.CTkFrame(self, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=18, pady=(0, 18))
        self._action_card(
            content,
            self.t("nvidia_action"),
            self.t("nvidia_description"),
            self._apply_nvidia,
            "#2563EB",
            "#1D4ED8",
            self.gpu_opt.is_nvidia(),
        )
        self._action_card(
            content,
            self.t("amd_action"),
            self.t("amd_description"),
            self._apply_amd,
            "#B91C1C",
            "#991B1B",
            self.gpu_opt.is_amd(),
        )

    def _action_card(
        self, parent, title: str, description: str, command, color: str, hover: str, enabled: bool
    ) -> None:
        card = ctk.CTkFrame(parent, corner_radius=14)
        card.pack(fill="x", padx=5, pady=7)
        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="x", padx=22, pady=20)
        ctk.CTkLabel(inner, text=title, font=ctk.CTkFont(size=16, weight="bold")).pack(anchor="w")
        ctk.CTkLabel(
            inner,
            text=description,
            justify="left",
            wraplength=760,
            text_color=("#5D6470", "#A9B2C3"),
        ).pack(anchor="w", pady=(5, 14))
        ctk.CTkButton(
            inner,
            text=title,
            command=command,
            state="normal" if enabled else "disabled",
            fg_color=color,
            hover_color=hover,
            width=250,
        ).pack(anchor="w")

    def _update_status(self, text: str) -> None:
        node = self
        while node:
            if hasattr(node, "update_status"):
                node.update_status(text)
                return
            node = getattr(node, "master", None)

    def _run_in_thread(self, title: str, task_fn) -> None:
        if self.is_running:
            messagebox.showwarning(self.t("warning"), self.t("operation_running"))
            return
        self.is_running = True
        self._update_status(self.t("running", title=title))

        try:
            self.task_runner.submit(
                task_fn,
                lambda result: self._on_success(title, result),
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

    def _on_success(self, title: str, result: str) -> None:
        self.is_running = False
        self._update_status(self.t("ready"))
        messagebox.showinfo(self.t("success"), result or self.t("operation_done", title=title))

    def _on_error(self, title: str, exc: Exception) -> None:
        self.is_running = False
        self._update_status(self.t("error"))
        messagebox.showerror(self.t("error"), self.t("operation_failed", title=title, error=exc))

    def _apply_nvidia(self) -> None:
        if messagebox.askyesno(self.t("confirm"), self.t("confirm_nvidia")):
            self._run_in_thread(self.t("nvidia_action"), self.gpu_opt.apply_nvidia_max_performance)

    def _apply_amd(self) -> None:
        if messagebox.askyesno(self.t("confirm"), self.t("confirm_amd")):
            self._run_in_thread(self.t("amd_action"), self.gpu_opt.apply_amd_disable_ulps)
