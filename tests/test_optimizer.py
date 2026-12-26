from core.optimizer import SystemOptimizer


def test_enable_dep_uses_compatible_optin(monkeypatch):
    so = SystemOptimizer()
    monkeypatch.setattr("core.optimizer.is_admin", lambda: True)
    commands = []
    monkeypatch.setattr(so, "_run_command", lambda command: commands.append(command))

    so.enable_dep()

    assert commands == [["bcdedit", "/set", "{current}", "nx", "OptIn"]]


def test_dep_status_accepts_variable_whitespace(monkeypatch):
    so = SystemOptimizer()
    monkeypatch.setattr(so, "_run_command", lambda command: "nx                    OptIn")

    assert so.get_dep_status() == "OptIn"


def test_memory_diagnostics_are_read_only(monkeypatch):
    so = SystemOptimizer()
    monkeypatch.setattr("core.optimizer.get_total_ram_kb", lambda: 16384)
    monkeypatch.setattr("core.optimizer.get_cpu_caches_kb", lambda: {"l2": 1024, "l3": 8192})

    assert so.get_memory_diagnostics() == {
        "total_ram_kb": 16384,
        "cpu_caches_kb": {"l2": 1024, "l3": 8192},
    }

