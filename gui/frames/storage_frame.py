from __future__ import annotations

from collections.abc import Callable
from tkinter import messagebox

import customtkinter as ctk

from utils import format_bytes, get_system_drive
from core.maintenance import WindowsMaintenance
from utils.task_runner import OperationBusyError
from ..responsive import bind_responsive_row


class StorageFrame(ctk.CTkFrame):
    def __init__(self, master, optimizer, cleaner, translate: Callable[..., str], task_runner):
        super().__init__(master, fg_color="transparent")
        self.optimizer = optimizer
        self.cleaner = cleaner
        self.maintenance = WindowsMaintenance(cleaner)
        self.t = translate
        self.task_runner = task_runner
        self.is_running = False
        self._setup_ui()

    def _setup_ui(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=22, pady=(24, 12))
        ctk.CTkLabel(
            header, text=self.t("storage_title"), font=ctk.CTkFont(size=20, weight="bold")
        ).pack(anchor="w")
        ctk.CTkLabel(
            header, text=self.t("storage_subtitle"), text_color=("#5D6470", "#A9B2C3")
        ).pack(anchor="w", pady=(4, 0))

        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=16, pady=(0, 16))

        safe_card = ctk.CTkFrame(scroll, corner_radius=14)
        safe_card.pack(fill="x", padx=6, pady=7)
        safe_content = ctk.CTkFrame(safe_card, fg_color="transparent")
        safe_content.pack(fill="x", padx=20, pady=20)
        ctk.CTkLabel(
            safe_content, text=self.t("safe_maintenance"), font=ctk.CTkFont(size=16, weight="bold")
        ).pack(anchor="w")
        ctk.CTkLabel(
            safe_content,
            text=self.t("safe_maintenance_description"),
            justify="left",
            wraplength=780,
            text_color=("#5D6470", "#A9B2C3"),
        ).pack(anchor="w", pady=(5, 14))
        ctk.CTkButton(
            safe_content,
            text=self.t("safe_maintenance"),
            command=self._safe_maintenance,
            fg_color="#15803D",
            hover_color="#166534",
            width=220,
        ).pack(anchor="w")

        cleanup_card = ctk.CTkFrame(scroll, corner_radius=14)
        cleanup_card.pack(fill="x", padx=6, pady=7)
        ctk.CTkLabel(
            cleanup_card, text=self.t("cleanup_title"), font=ctk.CTkFont(size=16, weight="bold")
        ).pack(anchor="w", padx=20, pady=(18, 8))
        for name, path in self.cleaner.get_standard_paths().items():
            row = ctk.CTkFrame(cleanup_card, fg_color="transparent")
            row.pack(fill="x", padx=20, pady=4)
            ctk.CTkLabel(row, text=name).pack(side="left")
            ctk.CTkButton(
                row,
                text=self.t("clean", name=name),
                width=145,
                command=lambda p=path, n=name: self._clean_folder(p, n),
            ).pack(side="right")
        ctk.CTkFrame(cleanup_card, height=8, fg_color="transparent").pack()

        moderate_card = ctk.CTkFrame(scroll, corner_radius=14)
        moderate_card.pack(fill="x", padx=6, pady=7)
        ctk.CTkLabel(
            moderate_card, text=self.t("moderate_cleanup"), font=ctk.CTkFont(size=16, weight="bold")
        ).pack(anchor="w", padx=20, pady=(18, 5))
        ctk.CTkLabel(
            moderate_card, text=self.t("moderate_cleanup_description"), justify="left",
            wraplength=780, text_color=("#5D6470", "#A9B2C3"),
        ).pack(anchor="w", padx=20, pady=(0, 12))
        ctk.CTkButton(
            moderate_card, text=self.t("clear_update_cache"), command=self._clear_update_cache,
            width=230, fg_color="#B45309", hover_color="#92400E",
        ).pack(anchor="w", padx=20, pady=(0, 18))

        diagnostics_card = ctk.CTkFrame(scroll, corner_radius=14)
        diagnostics_card.pack(fill="x", padx=6, pady=7)
        ctk.CTkLabel(
            diagnostics_card, text=self.t("storage_diagnostics"),
            font=ctk.CTkFont(size=16, weight="bold"),
        ).pack(anchor="w", padx=20, pady=(18, 5))
        ctk.CTkLabel(
            diagnostics_card, text=self.t("storage_diagnostics_description"), justify="left",
            wraplength=780, text_color=("#5D6470", "#A9B2C3"),
        ).pack(anchor="w", padx=20, pady=(0, 10))
        diagnostic_actions = ctk.CTkFrame(diagnostics_card, fg_color="transparent")
        diagnostic_actions.pack(fill="x", padx=20, pady=(0, 18))
        diagnostic_buttons = []
        for key in ("winsxs", "disk", "top_files", "top_folders"):
            button = ctk.CTkButton(
                diagnostic_actions, text=self.t(f"diagnostic_{key}"),
                command=lambda kind=key: self._run_storage_diagnostic(kind), width=170,
            )
            button.pack(side="left", padx=(0, 8))
            diagnostic_buttons.append(button)
        bind_responsive_row(diagnostic_actions, diagnostic_buttons, breakpoint=760)

        advanced_card = ctk.CTkFrame(scroll, corner_radius=14)
        advanced_card.pack(fill="x", padx=6, pady=7)
        ctk.CTkLabel(
            advanced_card,
            text=self.t("advanced_title"),
            font=ctk.CTkFont(size=16, weight="bold"),
        ).pack(anchor="w", padx=20, pady=(18, 12))

        vm = ctk.CTkFrame(advanced_card, fg_color="transparent")
        vm.pack(fill="x", padx=20, pady=(0, 12))
        ctk.CTkLabel(vm, text=self.t("virtual_memory")).grid(row=0, column=0, columnspan=2, sticky="w")
        self.entry_init = ctk.CTkEntry(vm, placeholder_text=self.t("initial_size"))
        self.entry_init.grid(row=1, column=0, sticky="ew", padx=(0, 8), pady=(7, 0))
        self.entry_max = ctk.CTkEntry(vm, placeholder_text=self.t("maximum_size"))
        self.entry_max.grid(row=1, column=1, sticky="ew", padx=(8, 8), pady=(7, 0))
        ctk.CTkButton(
            vm, text=self.t("apply_virtual_memory"), command=self._apply_vm, width=190
        ).grid(row=1, column=2, sticky="e", pady=(7, 0))
        vm.grid_columnconfigure((0, 1), weight=1)

        actions = ctk.CTkFrame(advanced_card, fg_color="transparent")
        actions.pack(fill="x", padx=20, pady=(0, 20))
        system_drive = get_system_drive()
        disk_button = ctk.CTkButton(
            actions,
            text=self.t("optimize_disk", drive=system_drive),
            command=self._run_defrag,
            width=220,
        )
        disk_button.pack(side="left", padx=(0, 8), pady=4)
        dep_button = ctk.CTkButton(
            actions, text=self.t("configure_dep"), command=self._enable_dep, width=160
        )
        dep_button.pack(side="left", padx=8, pady=4)
        fast_button = ctk.CTkButton(
            actions, text=self.t("menu_delay_fast"), command=lambda: self._set_menu_delay(0), width=190
        )
        fast_button.pack(side="left", padx=8, pady=4)
        default_button = ctk.CTkButton(
            actions,
            text=self.t("menu_delay_default"),
            command=lambda: self._set_menu_delay(400),
            width=210,
        )
        default_button.pack(side="left", padx=8, pady=4)
        bind_responsive_row(actions, [disk_button, dep_button, fast_button, default_button], breakpoint=900)

    def _update_status(self, text: str) -> None:
        node = self
        while node:
            if hasattr(node, "update_status"):
                node.update_status(text)
                return
            node = getattr(node, "master", None)

    def _run_in_thread(
        self, title: str, task_fn, success_message: str | None = None, *, show_result: bool = False
    ) -> None:
        if self.is_running:
            messagebox.showwarning(self.t("warning"), self.t("operation_running"))
            return
        self.is_running = True
        self._update_status(self.t("running", title=title))

        try:
            self.task_runner.submit(
                task_fn,
                lambda result: self._on_success(title, result, success_message, show_result),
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

    def _on_success(self, title: str, result, success_message: str | None, show_result: bool = False) -> None:
        self.is_running = False
        self._update_status(self.t("ready"))
        if show_result:
            self._show_scrollable_result(title, str(result or ""))
            return
        messagebox.showinfo(self.t("success"), success_message or result or self.t("operation_done", title=title))

    def _show_scrollable_result(self, title: str, result: str) -> None:
        window = ctk.CTkToplevel(self)
        window.title(title)
        window.geometry("760x560")
        window.minsize(520, 320)
        window.transient(self.winfo_toplevel())

        textbox = ctk.CTkTextbox(window, font=("Consolas", 11), wrap="none")
        textbox.pack(fill="both", expand=True, padx=14, pady=(14, 8))
        textbox.insert("1.0", result)
        textbox.configure(state="disabled")
        ctk.CTkButton(window, text=self.t("success"), command=window.destroy, width=120).pack(
            anchor="e", padx=14, pady=(0, 14)
        )
        window.grab_set()

    def _on_error(self, title: str, exc: Exception) -> None:
        self.is_running = False
        self._update_status(self.t("error"))
        messagebox.showerror(self.t("error"), self.t("operation_failed", title=title, error=exc))

    def _apply_vm(self) -> None:
        initial, maximum = self.entry_init.get(), self.entry_max.get()
        if not initial.isdigit() or not maximum.isdigit():
            messagebox.showerror(self.t("error"), self.t("invalid_vm_values"))
            return
        if int(initial) > int(maximum):
            messagebox.showerror(self.t("error"), self.t("invalid_vm_order"))
            return
        if not messagebox.askyesno(self.t("confirm"), self.t("confirm_virtual_memory")):
            return
        self._run_in_thread(
            self.t("apply_virtual_memory"),
            lambda: self.optimizer.apply_virtual_memory(int(initial), int(maximum)),
            self.t("virtual_memory_done", initial=initial, maximum=maximum),
        )

    def _run_defrag(self) -> None:
        drive = get_system_drive()
        if messagebox.askyesno(self.t("confirm"), self.t("confirm_disk", drive=drive)):
            self._run_in_thread(
                self.t("optimize_disk", drive=drive),
                lambda: self.optimizer.run_defrag(drive),
                self.t("disk_done", drive=drive),
            )

    def _enable_dep(self) -> None:
        if messagebox.askyesno(self.t("confirm"), self.t("confirm_dep")):
            self._run_in_thread(
                self.t("configure_dep"), self.optimizer.enable_dep, self.t("dep_done")
            )

    def _set_menu_delay(self, value: int) -> None:
        self._run_in_thread(
            self.t("menu_delay_fast") if value == 0 else self.t("menu_delay_default"),
            lambda: self.optimizer.set_menu_show_delay(value),
            self.t("menu_delay_done", value=value),
        )

    def _safe_maintenance(self) -> None:
        if not messagebox.askyesno(self.t("confirm"), self.t("safe_maintenance_confirm")):
            return

        self._run_in_thread(
            self.t("safe_maintenance"),
            self.maintenance.safe_maintenance,
            None,
        )

    def _clear_update_cache(self) -> None:
        try:
            size = self.maintenance.update_cache_size()
        except OSError as exc:
            messagebox.showerror(self.t("error"), str(exc))
            return
        if not messagebox.askyesno(
            self.t("confirm"),
            self.t("confirm_update_cache", size=format_bytes(size)),
        ):
            return
        self._run_in_thread(
            self.t("clear_update_cache"),
            self.maintenance.clear_update_cache,
            self.t("update_cache_done"),
        )

    def _run_storage_diagnostic(self, kind: str) -> None:
        self._run_in_thread(
            self.t(f"diagnostic_{kind}"),
            lambda: self.maintenance.run_diagnostic(kind),
            None,
            show_result=True,
        )

    def _clean_folder(self, path: str, name: str) -> None:
        try:
            stats = self.cleaner.preview_cleanup(path)
        except (FileNotFoundError, ValueError, PermissionError, OSError) as exc:
            messagebox.showerror(self.t("error"), str(exc))
            return
        if not messagebox.askyesno(
            self.t("confirm"),
            self.t("confirm_cleanup", name=name, files=stats["files"], size=format_bytes(stats["size"])),
        ):
            return

        def run_clean() -> str:
            removed, errors = self.cleaner.clean_folder(path)
            return self.t("cleanup_done", removed=removed, errors=errors)

        self._run_in_thread(self.t("clean", name=name), run_clean)
