from __future__ import annotations

from collections.abc import Callable
import time
from tkinter import messagebox

import customtkinter as ctk

from core.clipboard_monitor import ClipboardEvent, ClipboardMonitor


class ClipboardFrame(ctk.CTkFrame):
    """Live clipboard audit dashboard."""

    def __init__(self, master, monitor: ClipboardMonitor, translate: Callable[..., str]):
        super().__init__(master, fg_color="transparent")
        self.monitor = monitor
        self.t = translate
        self._events: list[ClipboardEvent] = []
        self._rows: list[ctk.CTkFrame] = []
        self._last_popup_at = 0.0
        self._setup_ui()

    def _setup_ui(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=22, pady=(24, 12))
        ctk.CTkLabel(header, text=self.t("clipboard_title"), font=ctk.CTkFont(size=20, weight="bold")).pack(anchor="w")
        ctk.CTkLabel(header, text=self.t("clipboard_subtitle"), text_color=("#5D6470", "#A9B2C3"), wraplength=900, justify="left").pack(anchor="w", pady=(4, 0))

        controls = ctk.CTkFrame(self, corner_radius=12)
        controls.pack(fill="x", padx=22, pady=(0, 10))
        self.status = ctk.CTkLabel(controls, text=self.t("clipboard_stopped"), anchor="w")
        self.status.pack(side="left", padx=16, pady=12)
        self.toggle = ctk.CTkButton(controls, text=self.t("clipboard_start"), width=150, command=self._toggle)
        self.toggle.pack(side="right", padx=(6, 10), pady=8)
        ctk.CTkButton(controls, text=self.t("clipboard_clear"), width=100, fg_color="transparent", border_width=1, command=self._clear).pack(side="right", padx=6, pady=8)

        self.summary = ctk.CTkLabel(self, text=self.t("clipboard_summary", count=0, uwp=0), anchor="w")
        self.summary.pack(fill="x", padx=26, pady=(0, 8))
        self.list = ctk.CTkScrollableFrame(self, corner_radius=12)
        self.list.pack(fill="both", expand=True, padx=22, pady=(0, 18))

    def _toggle(self) -> None:
        if self.monitor.running:
            self.monitor.stop()
            self.status.configure(text=self.t("clipboard_stopped"))
            self.toggle.configure(text=self.t("clipboard_start"))
        else:
            if self.monitor.start():
                self.status.configure(text=self.t("clipboard_running"))
                self.toggle.configure(text=self.t("clipboard_stop"))
            else:
                messagebox.showwarning(self.t("warning"), self.t("clipboard_unavailable"))

    def _clear(self) -> None:
        self._events.clear()
        for row in self._rows:
            row.destroy()
        self._rows.clear()
        self._update_summary()

    def add_event(self, event: ClipboardEvent) -> None:
        if not self.winfo_exists():
            return
        self._events.insert(0, event)
        del self._events[100:]
        self._render()
        now = time.monotonic()
        if now - self._last_popup_at >= 2.0:
            self._last_popup_at = now
            self._popup(event)

    def _render(self) -> None:
        for row in self._rows:
            row.destroy()
        self._rows.clear()
        for event in self._events:
            row = ctk.CTkFrame(self.list, corner_radius=10)
            row.pack(fill="x", padx=4, pady=4)
            app = f"{event.process_name}  •  PID {event.pid or '-'}"
            if event.is_uwp:
                app += f"  •  UWP {event.package_name or 'host'}"
            ctk.CTkLabel(row, text=app, anchor="w", font=ctk.CTkFont(weight="bold")).pack(fill="x", padx=14, pady=(9, 1))
            detail = f"{event.timestamp:%H:%M:%S}  |  {event.content_type} ({event.content_size} B)  |  {event.window_title or self.t('clipboard_no_window')}"
            ctk.CTkLabel(row, text=detail, anchor="w", text_color=("#5D6470", "#A9B2C3")).pack(fill="x", padx=14, pady=(0, 1))
            ctk.CTkLabel(row, text=event.executable_path, anchor="w", justify="left", wraplength=900).pack(fill="x", padx=14, pady=(0, 9))
            self._rows.append(row)
        self._update_summary()

    def _update_summary(self) -> None:
        self.summary.configure(text=self.t("clipboard_summary", count=len(self._events), uwp=sum(e.is_uwp for e in self._events)))

    def _popup(self, event: ClipboardEvent) -> None:
        popup = ctk.CTkToplevel(self)
        popup.title(self.t("clipboard_popup_title"))
        popup.geometry("470x150")
        popup.attributes("-topmost", True)
        ctk.CTkLabel(popup, text=self.t("clipboard_popup_text", pid=event.pid or "-", process=event.process_name), justify="left", wraplength=430).pack(anchor="w", padx=18, pady=(18, 4))
        ctk.CTkLabel(popup, text=event.executable_path, justify="left", wraplength=430, text_color=("#5D6470", "#A9B2C3")).pack(anchor="w", padx=18)
        popup.after(5000, popup.destroy)

    def destroy(self):
        self.monitor.stop()
        super().destroy()
