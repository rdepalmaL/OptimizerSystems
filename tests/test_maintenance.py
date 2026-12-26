from types import SimpleNamespace
import subprocess

from core.maintenance import WindowsMaintenance


class Cleaner:
    def get_standard_paths(self):
        return {}


def test_update_cache_only_restarts_services_that_were_running(monkeypatch, tmp_path):
    calls = []
    running = {"wuauserv": True, "bits": False}

    def fake_run(command):
        calls.append(command)
        if command[:2] == ["sc", "query"]:
            service = command[2]
            state = "RUNNING" if running[service] else "STOPPED"
            return SimpleNamespace(returncode=0, stdout=f"STATE : 4 {state}", stderr="")
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    monkeypatch.setattr("core.maintenance.os.name", "nt")
    monkeypatch.setattr(WindowsMaintenance, "_run", staticmethod(fake_run))
    maintenance = WindowsMaintenance(Cleaner())
    monkeypatch.setattr(maintenance, "update_cache_path", lambda: tmp_path)

    maintenance.clear_update_cache()

    assert [cmd for cmd in calls if cmd[:2] == ["net", "start"]] == [["net", "start", "wuauserv"]]


def test_winsxs_error_explains_component_store_repair():
    result = subprocess.CompletedProcess(
        ["DISM"], 2, "", "O sistema não pode encontrar o arquivo especificado."
    )
    try:
        WindowsMaintenance._check(result, "winsxs")
    except RuntimeError as exc:
        message = str(exc)
    else:
        raise AssertionError("Expected a diagnostic error")
    assert "RestoreHealth" in message
    assert "dism.log" in message


def test_storage_diagnostics_use_the_system_drive(monkeypatch):
    commands = []

    def fake_run(command):
        commands.append(command)
        return SimpleNamespace(returncode=0, stdout="ok", stderr="")

    monkeypatch.setattr("core.maintenance.os.name", "nt")
    monkeypatch.setattr("core.maintenance.get_system_drive", lambda: "D:")
    monkeypatch.setattr(WindowsMaintenance, "_run", staticmethod(fake_run))

    result = WindowsMaintenance(Cleaner()).run_diagnostic("top_files")

    assert result == "ok"
    assert "Get-ChildItem 'D:\\" in commands[0][-1]
