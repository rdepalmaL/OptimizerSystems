from __future__ import annotations

import logging
from datetime import datetime
from collections.abc import Callable

import customtkinter as ctk

from utils.helpers import format_bytes
from core.diagnostics import WindowsDiagnostics
from ..responsive import bind_responsive_row

logger = logging.getLogger("OptimizerSystems.GUI.Diagnostics")


class AnalysisFrame(ctk.CTkFrame):
    def __init__(self, master, optimizer, cleaner, translate: Callable[..., str], task_runner):
        super().__init__(master, fg_color="transparent")
        self.optimizer = optimizer
        self.cleaner = cleaner
        self.diagnostics = WindowsDiagnostics()
        self.history: list[str] = []
        self.t = translate
        self.task_runner = task_runner
        self._setup_ui()

    def _setup_ui(self) -> None:
        header = ctk.CTkFrame(self, corner_radius=12)
        header.pack(fill="x", padx=18, pady=(18, 12))
        content = ctk.CTkFrame(header, fg_color="transparent")
        content.pack(fill="x", padx=20, pady=18)
        ctk.CTkLabel(
            content, text=self.t("analysis_title"), font=ctk.CTkFont(size=20, weight="bold")
        ).pack(anchor="w")
        ctk.CTkLabel(
            content, text=self.t("analysis_subtitle"), text_color=("#5D6470", "#A9B2C3")
        ).pack(anchor="w", pady=(4, 0))
        buttons = ctk.CTkFrame(content, fg_color="transparent")
        buttons.pack(anchor="e", pady=(10, 0))
        self.btn_analyze = ctk.CTkButton(
            buttons, text=self.t("start_analysis"), command=self.run_analysis, width=170
        )
        self.btn_analyze.pack(side="left")
        self.btn_sfc = ctk.CTkButton(
            buttons, text=self.t("run_sfc"), command=self.run_sfc, width=150
        )
        self.btn_sfc.pack(side="left", padx=(8, 0))
        self.btn_dism = ctk.CTkButton(
            buttons, text=self.t("run_dism"), command=self.run_dism, width=180
        )
        self.btn_dism.pack(side="left", padx=(8, 0))
        self.btn_smart = ctk.CTkButton(
            buttons, text=self.t("smart_repair"), command=self.run_smart_repair, width=180
        )
        self.btn_smart.pack(side="left", padx=(8, 0))
        self.btn_cancel = ctk.CTkButton(
            buttons,
            text=self.t("cancel_diagnostic"),
            command=self.cancel_diagnostic,
            width=150,
            fg_color="#B91C1C",
            hover_color="#991B1B",
            state="disabled",
        )
        self.btn_cancel.pack(side="left", padx=(8, 0))
        bind_responsive_row(buttons, [self.btn_analyze, self.btn_sfc, self.btn_dism, self.btn_smart, self.btn_cancel], breakpoint=900)
        self.progress = ctk.CTkProgressBar(content, width=520)
        self.progress.set(0)
        self.progress.pack(anchor="e", pady=(10, 0))
        self.progress_label = ctk.CTkLabel(content, text=self.t("diagnostic_ready"))
        self.progress_label.pack(anchor="e")
        self.activity_label = ctk.CTkLabel(content, text=self.t("diagnostic_activity_none"))
        self.activity_label.pack(anchor="e")
        self.history_label = ctk.CTkLabel(
            content, text=self.t("diagnostic_history_none"), justify="right"
        )
        self.history_label.pack(anchor="e", pady=(2, 0))

        self.report_box = ctk.CTkTextbox(
            self, state="disabled", font=("Consolas", 12), corner_radius=12
        )
        self.report_box.pack(fill="both", expand=True, padx=18, pady=(0, 18))

    def run_analysis(self) -> None:
        self.btn_analyze.configure(state="disabled", text=self.t("analyzing"))
        self._write_report(f"{self.t('analysis_started')}\n{'=' * 58}")

        def task() -> None:
            try:
                self._write_report(f"\n[{self.t('registry')}]")
                svc = self.optimizer.get_registry_value("SvcHostSplitThresholdInKB")
                svc_value = f"{svc} KB" if svc else self.t("not_set")
                self._write_report(f" - SvcHostSplitThresholdInKB: {svc_value}")
                menu_delay = self.optimizer.get_menu_show_delay()
                self._write_report(f" - MenuShowDelay: {menu_delay if menu_delay is not None else self.t('not_set')} ms")

                self._write_report(f"\n[{self.t('security')}]")
                self._write_report(f" - DEP: {self.optimizer.get_dep_status()}")

                self._write_report(f"\n[{self.t('storage')}]")
                total_recoverable = 0
                for name, path in self.cleaner.get_standard_paths().items():
                    try:
                        stats = self.cleaner.preview_cleanup(path)
                        self._write_report(
                            f" - {name}: "
                            f"{self.t('analysis_files', files=stats['files'], size=format_bytes(stats['size']))}"
                        )
                        total_recoverable += stats["size"]
                    except (OSError, FileNotFoundError, PermissionError, ValueError) as exc:
                        self._write_report(self.t("analysis_error", name=name, error=exc))

                self._write_report(
                    f"\n{self.t('recoverable_space', size=format_bytes(total_recoverable))}"
                )
                self._write_report(f"\n{'=' * 58}\n{self.t('analysis_done')}")
            except Exception as exc:  # noqa: BLE001 - diagnostics must report all provider failures
                self._write_report(f"\n{self.t('error')}: {exc}")
            finally:
                self._schedule(
                    lambda: self.btn_analyze.configure(
                        state="normal", text=self.t("start_analysis")
                    )
                )

        self.task_runner.submit(task)

    def _run_integrity_check(self, name, button, command) -> None:
        button.configure(state="disabled")
        self.btn_analyze.configure(state="disabled")
        self.btn_sfc.configure(state="disabled")
        self.btn_dism.configure(state="disabled")
        self.btn_smart.configure(state="disabled")
        self.btn_cancel.configure(state="normal")
        self.progress.set(0)
        self.progress_label.configure(text=self.t("diagnostic_running"))
        self._write_report(f"\n[{name}]\n{self.t('diagnostic_started')}")

        def task() -> None:
            try:
                def on_output(line: str, percent: int | None) -> None:
                    if line:
                        self._schedule(
                            lambda: self.activity_label.configure(
                                text=self.t("diagnostic_activity", line=line[-120:])
                            )
                        )
                    if percent is not None:
                        self._schedule(lambda: self.progress.set(percent / 100))
                        self._schedule(
                            lambda: self.progress_label.configure(
                                text=self.t("diagnostic_progress", percent=percent)
                            )
                        )

                return_code, output = command(on_output)
                summary = self._summarize_result(name, return_code, output)
                if self.diagnostics.was_cancelled:
                    summary = self.t("diagnostic_cancelled")
                elif "reboot required=yes" in output.casefold() or "restart required" in output.casefold():
                    summary += f" ({self.t('reboot_required')})"
                self._record_history(name, summary)
                self._write_report(
                    f"{self.t('diagnostic_summary')}: {summary}\n"
                    f"{self.t('diagnostic_exit_code', code=return_code)}\n{output[-4000:]}"
                )
            except Exception as exc:  # noqa: BLE001
                self._record_history(name, self.t("diagnostic_failed"))
                self._write_report(f"{self.t('error')}: {exc}")
            finally:
                self._schedule(lambda: self._finish_integrity_check(button))

        self.task_runner.submit(task)

    def run_sfc(self) -> None:
        self._run_integrity_check(
            self.t("run_sfc"), self.btn_sfc, self.diagnostics.run_sfc_with_progress
        )

    def run_dism(self) -> None:
        self._run_integrity_check(
            self.t("run_dism"), self.btn_dism, self.diagnostics.run_dism_with_progress
        )

    def _finish_integrity_check(self, button) -> None:
        button.configure(state="normal")
        self.btn_analyze.configure(state="normal")
        self.btn_sfc.configure(state="normal")
        self.btn_dism.configure(state="normal")
        self.btn_smart.configure(state="normal")
        self.btn_cancel.configure(state="disabled")
        self.progress.set(1)
        self.progress_label.configure(text=self.t("diagnostic_finished"))

    def cancel_diagnostic(self) -> None:
        if self.diagnostics.cancel():
            self.progress_label.configure(text=self.t("diagnostic_cancel_requested"))
            self._write_report(f"\n{self.t('diagnostic_cancel_requested')}")

    def run_smart_repair(self) -> None:
        self._run_integrity_check(
            self.t("smart_repair"), self.btn_smart, self._smart_repair
        )

    def _smart_repair(self, on_output):
        code, check = self.diagnostics.run_checkhealth_with_progress(on_output)
        if self.diagnostics.was_cancelled or code != 0:
            return code, check
        if "no component store corruption detected" in check.casefold():
            return code, check + "\n" + self.t("smart_repair_not_needed")
        scan_code, scan = self.diagnostics.run_scanhealth_with_progress(on_output)
        if self.diagnostics.was_cancelled or scan_code != 0:
            return scan_code, check + "\n" + scan
        repair_code, repair = self.diagnostics.run_dism_with_progress(on_output)
        return repair_code, check + "\n" + scan + "\n" + repair

    def _summarize_result(self, name: str, code: int, output: str) -> str:
        text = output.casefold()
        if code == 0:
            if "did not find any integrity violations" in text:
                return self.t("sfc_clean")
            if "found corrupt files and successfully repaired" in text:
                return self.t("sfc_repaired")
            if "restore operation completed successfully" in text or "operation completed successfully" in text:
                return self.t("dism_repaired")
            return self.t("diagnostic_success")
        return self.t("diagnostic_code_result", code=code)

    def _record_history(self, name: str, summary: str) -> None:
        entry = f"{datetime.now():%H:%M:%S} — {name}: {summary}"
        self.history.insert(0, entry)
        logger.info("Diagnóstico: %s | %s", name, summary)
        del self.history[5:]
        text = "\n".join(self.history) if self.history else self.t("diagnostic_history_none")
        self._schedule(
            lambda: self.history_label.configure(
                text=f"{self.t('diagnostic_history_title')}\n{text}"
            )
        )

    def _write_report(self, text: str) -> None:
        self._schedule(lambda: self._update_textbox(text))

    def _schedule(self, callback: Callable[[], None]) -> None:
        try:
            self.after(0, callback)
        except RuntimeError:
            # The application was closed while a worker was finishing.
            pass

    def _update_textbox(self, text: str) -> None:
        if not self.winfo_exists():
            return
        self.report_box.configure(state="normal")
        self.report_box.insert("end", text + "\n")
        self.report_box.see("end")
        self.report_box.configure(state="disabled")
