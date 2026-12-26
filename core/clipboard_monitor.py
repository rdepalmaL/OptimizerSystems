"""Windows clipboard access monitor.

The monitor observes clipboard sequence changes and resolves the process that
owns the clipboard window.  It intentionally records metadata rather than
clipboard contents, keeping the audit useful without copying secrets into a
log file.
"""

from __future__ import annotations

import ctypes
import ctypes.wintypes as wintypes
import logging
import threading
import time
from dataclasses import dataclass
from datetime import datetime
from typing import Callable

import psutil

logger = logging.getLogger("OptimizerSystems.Clipboard")


@dataclass(frozen=True)
class ClipboardEvent:
    timestamp: datetime
    pid: int | None
    process_name: str
    executable_path: str
    window_title: str
    content_type: str
    content_size: int
    package_name: str
    is_uwp: bool


class ClipboardMonitor:
    """Poll the Windows clipboard sequence number on a background thread."""

    POLL_SECONDS = 0.35
    _UWP_HOSTS = {"applicationframehost.exe", "wwahost.exe", "widgetservice.exe"}

    def __init__(self, on_event: Callable[[ClipboardEvent], None] | None = None):
        self.on_event = on_event
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._last_sequence: int | None = None

    @property
    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def start(self) -> bool:
        if self.running:
            return False
        if not hasattr(ctypes, "windll"):
            logger.warning("Monitor de clipboard indisponível fora do Windows")
            return False
        self._stop.clear()
        self._last_sequence = self._sequence_number()
        self._thread = threading.Thread(target=self._run, name="ClipboardMonitor", daemon=True)
        self._thread.start()
        logger.info("Monitor de clipboard iniciado")
        return True

    def stop(self) -> None:
        self._stop.set()
        thread = self._thread
        if thread and thread is not threading.current_thread():
            thread.join(timeout=1.5)
        self._thread = None
        logger.info("Monitor de clipboard encerrado")

    def _run(self) -> None:
        while not self._stop.wait(self.POLL_SECONDS):
            sequence = self._sequence_number()
            if sequence is None or sequence == self._last_sequence:
                continue
            self._last_sequence = sequence
            event = self._read_event()
            if event is None:
                continue
            logger.info(
                "Clipboard detectado: processo=%s tipo=%s tamanho=%s",
                event.process_name, event.content_type, event.content_size,
                extra={
                    "event": "clipboard_access",
                    "pid": event.pid,
                    "process_path": event.executable_path,
                    "uwp": event.is_uwp,
                    "package": event.package_name or None,
                },
            )
            if self.on_event:
                try:
                    self.on_event(event)
                except Exception:  # noqa: BLE001 - observer must not kill monitor
                    logger.exception("Falha ao notificar a interface sobre clipboard")

    @staticmethod
    def _sequence_number() -> int | None:
        try:
            return int(ctypes.windll.user32.GetClipboardSequenceNumber())
        except (AttributeError, OSError):
            return None

    def _read_event(self) -> ClipboardEvent | None:
        hwnd = 0
        pid: int | None = None
        process_name = "Processo não identificado"
        executable_path = "Caminho não disponível"
        window_title = ""
        package_name = ""
        try:
            user32 = ctypes.windll.user32
            hwnd = int(user32.GetClipboardOwner())
            if hwnd:
                pid_value = wintypes.DWORD()
                user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid_value))
                pid = int(pid_value.value) or None
                title_size = int(user32.GetWindowTextLengthW(hwnd)) + 1
                title = ctypes.create_unicode_buffer(max(title_size, 1))
                user32.GetWindowTextW(hwnd, title, len(title))
                window_title = title.value
            if pid:
                try:
                    process = psutil.Process(pid)
                    process_name = process.name()
                    executable_path = process.exe()
                except (psutil.Error, OSError):
                    process_name = f"PID {pid}"
                package_name = self._package_name(pid)

            content_type, content_size = self._clipboard_format()
            host = process_name.lower()
            is_uwp = bool(package_name) or host in self._UWP_HOSTS
            return ClipboardEvent(
                timestamp=datetime.now(), pid=pid, process_name=process_name,
                executable_path=executable_path, window_title=window_title,
                content_type=content_type, content_size=content_size,
                package_name=package_name, is_uwp=is_uwp,
            )
        except (AttributeError, OSError, ctypes.ArgumentError) as exc:
            logger.debug("Não foi possível resolver acesso ao clipboard: %s", exc)
            return None

    @staticmethod
    def _clipboard_format() -> tuple[str, int]:
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        if not user32.OpenClipboard(0):
            return "indisponível", 0
        try:
            formats = ((13, "texto Unicode"), (1, "texto"), (2, "bitmap"), (8, "metarquivo"))
            for fmt, name in formats:
                if user32.IsClipboardFormatAvailable(fmt):
                    handle = user32.GetClipboardData(fmt)
                    size = int(kernel32.GlobalSize(handle)) if handle else 0
                    return name, size
            return "outro formato", 0
        finally:
            user32.CloseClipboard()

    @staticmethod
    def _package_name(pid: int) -> str:
        """Return the Windows package identity when the process has one."""
        kernel32 = ctypes.windll.kernel32
        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not handle:
            return ""
        try:
            length = wintypes.DWORD(0)
            kernel32.GetPackageFullName(handle, ctypes.byref(length), None)
            if not length.value:
                return ""
            buffer = ctypes.create_unicode_buffer(length.value)
            if kernel32.GetPackageFullName(handle, ctypes.byref(length), buffer) == 0:
                return buffer.value
            return ""
        except (AttributeError, OSError, ctypes.ArgumentError):
            return ""
        finally:
            kernel32.CloseHandle(handle)
