from types import SimpleNamespace

from core.game_profiles import GamePriorityManager, GameProfile


class FakeProcess:
    def __init__(self, pid, name, priority=32):
        self.pid = pid
        self.info = {"pid": pid, "name": name}
        self.priority = priority

    def nice(self, value=None):
        if value is not None:
            self.priority = value
        return self.priority


def test_apply_and_restore_priority(monkeypatch):
    process = FakeProcess(12, "game.exe", priority=8)
    manager = GamePriorityManager()
    monkeypatch.setattr("core.game_profiles.os.name", "nt")
    monkeypatch.setattr(manager, "find_processes", lambda profile: [process])
    monkeypatch.setattr("core.game_profiles.psutil.Process", lambda pid: process)
    monkeypatch.setattr("core.game_profiles.psutil.HIGH_PRIORITY_CLASS", 128, raising=False)

    assert manager.apply(GameProfile("Game", ("game.exe",))) == 1
    assert process.priority == 128
    assert manager.restore() == 1
    assert process.priority == 8
