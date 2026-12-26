from __future__ import annotations

from collections.abc import Callable
from tkinter import TclError

import customtkinter as ctk


class MonitorFrame(ctk.CTkFrame):
    REFRESH_MS = 2_000

    def __init__(self, master, monitor, translate: Callable[..., str]):
        super().__init__(master, fg_color="transparent")
        self.monitor = monitor
        self.t = translate
        self._after_id: str | None = None
        self._setup_ui()
        self._update_loop()

    def _setup_ui(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=22, pady=(24, 14))
        ctk.CTkLabel(
            header, text=self.t("monitor_title"), font=ctk.CTkFont(size=20, weight="bold")
        ).pack(anchor="w")
        ctk.CTkLabel(
            header, text=self.t("monitor_subtitle"), text_color=("#5D6470", "#A9B2C3")
        ).pack(anchor="w", pady=(4, 0))

        grid = ctk.CTkFrame(self, fg_color="transparent")
        grid.pack(fill="both", expand=True, padx=18, pady=(0, 18))
        grid.grid_columnconfigure((0, 1), weight=1)
        grid.grid_rowconfigure((0, 1), weight=1)

        self.cpu_value, self.cpu_bar = self._metric_card(grid, 0, 0, self.t("cpu"))
        self.ram_value, self.ram_bar = self._metric_card(grid, 0, 1, self.t("memory"))
        self.disk_value, self.disk_bar = self._metric_card(grid, 1, 0, self.t("disk"))

        network_card = ctk.CTkFrame(grid, corner_radius=14)
        network_card.grid(row=1, column=1, sticky="nsew", padx=7, pady=7)
        ctk.CTkLabel(
            network_card, text=self.t("network"), font=ctk.CTkFont(size=15, weight="bold")
        ).pack(anchor="w", padx=20, pady=(18, 4))
        self.network_value = ctk.CTkLabel(
            network_card, text="—", font=ctk.CTkFont(size=22, weight="bold"), justify="left"
        )
        self.network_value.pack(anchor="w", padx=20, pady=(12, 18))
        self.history_label = ctk.CTkLabel(
            self, text=self.t("monitor_history_waiting"), anchor="w", justify="left"
        )
        self.history_label.pack(fill="x", padx=28, pady=(0, 18))

    @staticmethod
    def _metric_card(parent, row: int, column: int, label: str):
        card = ctk.CTkFrame(parent, corner_radius=14)
        card.grid(row=row, column=column, sticky="nsew", padx=7, pady=7)
        ctk.CTkLabel(card, text=label, font=ctk.CTkFont(size=15, weight="bold")).pack(
            anchor="w", padx=20, pady=(18, 4)
        )
        value = ctk.CTkLabel(card, text="—", font=ctk.CTkFont(size=30, weight="bold"))
        value.pack(anchor="w", padx=20, pady=(4, 14))
        bar = ctk.CTkProgressBar(card, height=10)
        bar.pack(fill="x", padx=20, pady=(0, 20))
        bar.set(0)
        return value, bar

    def _update_loop(self) -> None:
        if not self.winfo_exists():
            return
        stats = self.monitor.get_stats()
        self._set_percent(self.cpu_value, self.cpu_bar, stats["cpu"])
        self._set_percent(self.ram_value, self.ram_bar, stats["ram"])
        self._set_percent(self.disk_value, self.disk_bar, stats["disk"])

        if stats.get("net_available", True):
            self.network_value.configure(
                text=(
                    f"{self.t('upload')}: {stats['net_up']:.1f} KB/s\n"
                    f"{self.t('download')}: {stats['net_down']:.1f} KB/s"
                ),
                text_color=("#1F2937", "#F3F4F6"),
            )
        else:
            self.network_value.configure(
                text=self.t("network_unavailable"), text_color="#DC2626"
            )
        summary = self.monitor.get_history_summary()
        self.history_label.configure(
            text=self.t(
                "monitor_history",
                samples=summary["samples"],
                cpu=summary["cpu_avg"],
                ram=summary["ram_avg"],
                disk=summary["disk_avg"],
            )
        )
        self._after_id = self.after(self.REFRESH_MS, self._update_loop)

    def destroy(self):
        if self._after_id is not None:
            try:
                self.after_cancel(self._after_id)
            except (RuntimeError, TclError):
                pass
            self._after_id = None
        super().destroy()

    @staticmethod
    def _set_percent(label, bar, value: float) -> None:
        value = max(0.0, min(float(value), 100.0))
        label.configure(text=f"{value:.0f}%")
        bar.set(value / 100)
