from __future__ import annotations

from collections.abc import Callable

import customtkinter as ctk
from core.health import evaluate_system_health
from ..responsive import bind_responsive_row


class DashboardFrame(ctk.CTkFrame):
    """A calm starting point with system health and safe quick actions."""

    def __init__(self, master, monitor, cleaner, translate: Callable[..., str], task_runner, on_open):
        super().__init__(master, fg_color="transparent")
        self.monitor = monitor
        self.cleaner = cleaner
        self.t = translate
        self.task_runner = task_runner
        self.on_open = on_open
        self._refresh_id = None
        self._setup_ui()
        self.refresh()
        self._schedule_refresh()

    def _setup_ui(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=24, pady=(24, 14))
        ctk.CTkLabel(header, text=self.t("dashboard_title"), font=ctk.CTkFont(size=24, weight="bold")).pack(anchor="w")
        ctk.CTkLabel(header, text=self.t("dashboard_subtitle"), text_color=("#5D6470", "#A9B2C3")).pack(anchor="w", pady=(4, 0))

        metrics = ctk.CTkFrame(self, fg_color="transparent")
        metrics.pack(fill="x", padx=18, pady=4)
        metrics.grid_columnconfigure((0, 1, 2), weight=1)
        self.values = {}
        for column, key in enumerate(("cpu", "memory", "disk")):
            card = ctk.CTkFrame(metrics, corner_radius=14)
            card.grid(row=0, column=column, sticky="nsew", padx=6, pady=6)
            ctk.CTkLabel(card, text=self.t(key), font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w", padx=18, pady=(16, 2))
            value = ctk.CTkLabel(card, text="—", font=ctk.CTkFont(size=28, weight="bold"))
            value.pack(anchor="w", padx=18, pady=(0, 16))
            self.values[key] = value

        actions = ctk.CTkFrame(self, corner_radius=14)
        actions.pack(fill="x", padx=24, pady=12)
        ctk.CTkLabel(actions, text=self.t("dashboard_actions"), font=ctk.CTkFont(size=16, weight="bold")).pack(anchor="w", padx=20, pady=(18, 8))
        row = ctk.CTkFrame(actions, fg_color="transparent")
        row.pack(fill="x", padx=20, pady=(0, 18))
        quick_buttons = []
        for key, tab in (("dashboard_analysis", "analysis"), ("dashboard_storage", "storage"), ("dashboard_startup", "startup")):
            button = ctk.CTkButton(row, text=self.t(key), command=lambda tab=tab: self.on_open(tab), width=190)
            button.pack(side="left", padx=(0, 8), pady=4)
            quick_buttons.append(button)
        bind_responsive_row(row, quick_buttons)

        health_card = ctk.CTkFrame(self, corner_radius=14)
        health_card.pack(fill="x", padx=24, pady=(0, 8))
        ctk.CTkLabel(
            health_card, text=self.t("health_title"), font=ctk.CTkFont(size=16, weight="bold")
        ).pack(anchor="w", padx=20, pady=(16, 4))
        self.health_value = ctk.CTkLabel(
            health_card, text="—", font=ctk.CTkFont(size=25, weight="bold")
        )
        self.health_value.pack(anchor="w", padx=20)
        self.health_recommendation = ctk.CTkLabel(
            health_card, text="", justify="left", anchor="w", wraplength=900
        )
        self.health_recommendation.pack(fill="x", padx=20, pady=(3, 16))

        self.status = ctk.CTkLabel(self, text=self.t("dashboard_ready"), anchor="w", justify="left")
        self.status.pack(fill="x", padx=28, pady=8)

    def refresh(self) -> None:
        stats = self.monitor.get_stats()
        # SystemMonitor exposes RAM usage as ``ram`` (the same key used by
        # MonitorFrame), while the dashboard label is translated as
        # ``memory``. Keep the UI label independent from the stats contract.
        metric_keys = (("cpu", "cpu"), ("memory", "ram"), ("disk", "disk"))
        for label_key, stats_key in metric_keys:
            self.values[label_key].configure(text=f"{stats[stats_key]:.0f}%")
        health = evaluate_system_health(stats)
        self.health_value.configure(text=self.t("health_score", score=health.score))
        recommendations = (
            "\n".join(f"• {self.t(f'health_{item}')}" for item in health.recommendations)
            if health.recommendations
            else self.t("health_no_recommendations")
        )
        self.health_recommendation.configure(text=recommendations)
        self.status.configure(text=self.t("dashboard_ready"))

    def _schedule_refresh(self) -> None:
        if self.winfo_exists():
            self._refresh_id = self.after(2_000, self._refresh_dashboard)

    def _refresh_dashboard(self) -> None:
        if not self.winfo_exists():
            return
        self.refresh()
        self._schedule_refresh()

    def destroy(self):
        if self._refresh_id is not None:
            try:
                self.after_cancel(self._refresh_id)
            except RuntimeError:
                pass
            self._refresh_id = None
        super().destroy()
