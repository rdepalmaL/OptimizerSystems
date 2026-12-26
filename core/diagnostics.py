from __future__ import annotations

import os
import re
import subprocess
import threading
from collections.abc import Callable

import psutil


class WindowsDiagnostics:
    """Run optional Windows integrity checks without changing optimization settings."""

    def __init__(self):
        self._process = None
        self._lock = threading.Lock()
        self._cancel_requested = False

    def _run(self, command: list[str]) -> subprocess.CompletedProcess[str]:
        if os.name != "nt":
            raise RuntimeError("Este diagnóstico requer Windows.")
        flags = subprocess.CREATE_NO_WINDOW
        return subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="cp850",
            errors="replace",
            check=False,
            creationflags=flags,
        )

    def run_sfc(self) -> subprocess.CompletedProcess[str]:
        return self._run(["sfc", "/scannow"])

    def run_dism(self) -> subprocess.CompletedProcess[str]:
        return self._run(["DISM", "/Online", "/Cleanup-Image", "/RestoreHealth"])

    def run_with_progress(
        self,
        command: list[str],
        on_output: Callable[[str, int | None], None],
        priority=None,
    ) -> tuple[int, str]:
        """Run a check while forwarding output and any reported percentage."""
        if os.name != "nt":
            raise RuntimeError("Este diagnóstico requer Windows.")
        process = subprocess.Popen(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="cp850",
            errors="replace",
            bufsize=1,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        with self._lock:
            self._process = process
            self._cancel_requested = False
        process_handle = None
        original_priority = None
        lines: list[str] = []
        try:
            if priority is not None:
                try:
                    process_handle = psutil.Process(process.pid)
                    original_priority = process_handle.nice()
                    process_handle.nice(priority)
                except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.Error):
                    process_handle = None

            assert process.stdout is not None
            for line in process.stdout:
                clean = line.rstrip()
                lines.append(clean)
                match = re.search(r"\b(\d{1,3})(?:\.\d+)?%", clean)
                percent = min(100, int(match.group(1))) if match else None
                on_output(clean, percent)
            return process.wait(), "\n".join(lines)
        finally:
            with self._lock:
                self._process = None
            if process_handle is not None and original_priority is not None:
                try:
                    process_handle.nice(original_priority)
                except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.Error):
                    pass

    def cancel(self) -> bool:
        """Request cancellation of the active check."""
        with self._lock:
            process = self._process
        if process is None or process.poll() is not None:
            return False
        with self._lock:
            self._cancel_requested = True
        process.terminate()
        return True

    @property
    def was_cancelled(self) -> bool:
        with self._lock:
            return self._cancel_requested

    def run_sfc_with_progress(self, on_output):
        return self.run_with_progress(
            ["sfc", "/scannow"], on_output, psutil.ABOVE_NORMAL_PRIORITY_CLASS
        )

    def run_checkhealth_with_progress(self, on_output):
        return self.run_with_progress(
            ["DISM", "/Online", "/Cleanup-Image", "/CheckHealth"], on_output
        )

    def run_scanhealth_with_progress(self, on_output):
        return self.run_with_progress(
            ["DISM", "/Online", "/Cleanup-Image", "/ScanHealth"], on_output
        )

    def run_dism_with_progress(self, on_output):
        return self.run_with_progress(
            ["DISM", "/Online", "/Cleanup-Image", "/RestoreHealth"],
            on_output,
            psutil.ABOVE_NORMAL_PRIORITY_CLASS,
        )
