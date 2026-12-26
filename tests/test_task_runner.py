from threading import Event

import pytest

from utils.task_runner import OperationBusyError, TaskRunner


class FakeRoot:
    def winfo_exists(self):
        return True

    def after(self, _delay, callback):
        callback()


def test_task_runner_returns_result_on_ui_callback():
    received = []
    finished = Event()
    runner = TaskRunner(FakeRoot(), max_workers=1)
    try:
        runner.submit(
            lambda: 42,
            lambda result: (received.append(result), finished.set()),
        ).result(timeout=2)
        assert finished.wait(1)
        assert received == [42]
    finally:
        runner.shutdown()


def test_task_runner_routes_errors_and_rejects_after_shutdown():
    errors = []
    runner = TaskRunner(FakeRoot(), max_workers=1)
    try:
        future = runner.submit(lambda: 1 / 0, on_error=errors.append)
        with pytest.raises(ZeroDivisionError):
            future.result(timeout=2)
        assert len(errors) == 1
        assert isinstance(errors[0], ZeroDivisionError)
    finally:
        runner.shutdown()

    with pytest.raises(RuntimeError):
        runner.submit(lambda: None)


def test_task_runner_rejects_overlapping_exclusive_operations():
    runner = TaskRunner(FakeRoot(), max_workers=1)
    try:
        first = runner.submit(lambda: 7, exclusive=True, operation_name="primeira")
        first.result(timeout=2)
        assert runner.active_operation is None
        second = runner.submit(lambda: 8, exclusive=True, operation_name="segunda")
        assert second.result(timeout=2) == 8
    finally:
        runner.shutdown()


def test_task_runner_reports_busy_exclusive_operation():
    gate = Event()
    runner = TaskRunner(FakeRoot(), max_workers=2)
    try:
        runner.submit(lambda: gate.wait(2), exclusive=True, operation_name="primeira")
        with pytest.raises(OperationBusyError):
            runner.submit(lambda: 8, exclusive=True, operation_name="segunda")
        gate.set()
    finally:
        runner.shutdown()
