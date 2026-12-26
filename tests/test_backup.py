import json
from core.backup import RegistryBackup


def test_create_and_load_backup(tmp_path, monkeypatch):
    backup_file = tmp_path / "backups.json"
    rb = RegistryBackup(str(backup_file))

    # Patch _get_registry_value to return predictable entry
    def fake_get(hive, path, name):
        return {
            "hive": "HKLM",
            "path": path,
            "name": name,
            "exists": True,
            "type": 1,
            "value": {"kind": "plain", "data": "abc"},
        }

    monkeypatch.setattr(rb, "_get_registry_value", fake_get)

    batch_id = rb.create_backup([(1, r"SOME\PATH", "Val")], description="Teste")
    assert batch_id is not None

    data = rb.load_backups()
    assert "registry_history" in data
    assert any(b["id"] == batch_id for b in data["registry_history"])


def test_restore_backup_calls_set(tmp_path, monkeypatch):
    backup_file = tmp_path / "backups.json"
    rb = RegistryBackup(str(backup_file))

    # prepare a fake history file
    batch = {
        "id": "batch1",
        "entries": [
            {
                "hive": "HKLM",
                "path": "SOME\\PATH",
                "name": "Val",
                "exists": True,
                "type": 1,
                "value": {"kind": "plain", "data": "abc"},
            }
        ],
        "timestamp": "now",
        "description": "d",
    }
    rb.save_backups({"registry_history": [batch]})

    # ensure is_admin returns True
    monkeypatch.setattr("core.backup.is_admin", lambda: True)

    called = {"count": 0}

    def fake_set(entry):
        called["count"] += 1

    monkeypatch.setattr(rb, "_set_registry_value", fake_set)

    restored = rb.restore_backup()
    assert restored == 1
    assert called["count"] == 1
