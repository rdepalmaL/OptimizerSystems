from core.monitor import SystemMonitor


def test_monitor_history_summary_empty(monkeypatch):
    monkeypatch.setattr("core.monitor.psutil.net_io_counters", lambda: None)
    monitor = SystemMonitor()
    assert monitor.get_history_summary()["samples"] == 0
