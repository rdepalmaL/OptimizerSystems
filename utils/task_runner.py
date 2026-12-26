"""Shared background-task executor for the desktop UI."""

from __future__ import annotations

import logging
import threading
from concurrent.futures import Future, ThreadPoolExecutor
from collections.abc import Callable
from typing import Any

from tkinter import TclError

logger = logging.getLogger("OptimizerSystems.Tasks")


class OperationBusyError(RuntimeError):
    """Raised when an exclusive system operation is already running."""


class TaskRunner:
    """Run blocking work off the Tk thread and marshal results back safely."""

    def __init__(self, root, max_workers: int = 4) -> None:
        self.root = root
        self._executor = ThreadPoolExecutor(
            max_workers=max_workers, thread_name_prefix="OptimizerTask"
        )
        self._closed = False
        self._operation_lock = threading.Lock()
        self._active_operation: str | None = None

    def submit(
        self,
        task: Callable[[], Any],
        on_success: Callable[[Any], None] | None = None,
        on_error: Callable[[Exception], None] | None = None,
        *,
        exclusive: bool = False,
        operation_name: str = "operação do sistema",
    ) -> Future[Any]:
        if self._closed:
            raise RuntimeError("Executor de tarefas encerrado.")
        if exclusive:
            with self._operation_lock:
                if self._active_operation is not None:
                    raise OperationBusyError(
                        f"Já existe uma operação em andamento: {self._active_operation}."
                    )
                self._active_operation = operation_name
        future = self._executor.submit(task)

        def completed(done: Future[Any]) -> None:
            try:
                result = done.result()
            except Exception as exc:  # noqa: BLE001 - delivered to the UI callback
                if on_error:
                    self._schedule(lambda: on_error(exc))
                else:
                    logger.exception("Tarefa em segundo plano falhou", exc_info=exc)
            else:
                if on_success:
                    self._schedule(lambda: on_success(result))
            finally:
                if exclusive:
                    with self._operation_lock:
                        self._active_operation = None

        future.add_done_callback(completed)
        return future

    def _schedule(self, callback: Callable[[], None]) -> None:
        try:
            if not self._closed and self.root.winfo_exists():
                self.root.after(0, callback)
        except (RuntimeError, TclError):
            logger.debug("Janela encerrada antes do callback da tarefa")

    def shutdown(self) -> None:
        if self._closed:
            return
        self._closed = True
        self._executor.shutdown(wait=False, cancel_futures=True)

    @property
    def active_operation(self) -> str | None:
        with self._operation_lock:
            return self._active_operation
