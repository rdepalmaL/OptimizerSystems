from __future__ import annotations

import logging
import os
import fnmatch
from dataclasses import dataclass

import psutil

logger = logging.getLogger("OptimizerSystems.GameProfiles")


@dataclass(frozen=True)
class GameProfile:
    name: str
    executables: tuple[str, ...]


GAME_PROFILES: tuple[GameProfile, ...] = (
    GameProfile("Fortnite", ("FortniteClient-Win64-Shipping.exe",)),
    GameProfile("GTA V", ("GTA5.exe",)),
    GameProfile("FiveM", ("FiveM_GTAProcess.exe", "FiveM_b*_GTAProcess.exe")),
    GameProfile("CS2", ("cs2.exe",)),
    GameProfile("Minecraft", ("javaw.exe",)),
    GameProfile("Valorant", ("VALORANT-Win64-Shipping.exe",)),
    GameProfile("Warzone", ("cod.exe", "ModernWarfare.exe", "cod*-cod.exe")),
    GameProfile("Roblox", ("RobloxPlayerBeta.exe",)),
    GameProfile("Red Dead Redemption 2", ("RDR2.exe",)),
    GameProfile("Battlefield", ("BF2042.exe", "bf4.exe")),
)


class GamePriorityManager:
    """Apply high priority only to running game processes and restore it later."""

    def __init__(self) -> None:
        self._original_priorities: dict[int, object] = {}

    def find_processes(self, profile: GameProfile) -> list[psutil.Process]:
        patterns = tuple(name.casefold() for name in profile.executables)
        found: list[psutil.Process] = []
        for process in psutil.process_iter(["pid", "name"]):
            try:
                process_name = (process.info.get("name") or "").casefold()
                if any(fnmatch.fnmatchcase(process_name, pattern) for pattern in patterns):
                    found.append(process)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        return found

    def apply(self, profile: GameProfile) -> int:
        if os.name != "nt":
            raise RuntimeError("A prioridade temporária requer Windows.")
        changed = 0
        for process in self.find_processes(profile):
            try:
                if process.pid not in self._original_priorities:
                    self._original_priorities[process.pid] = process.nice()
                process.nice(psutil.HIGH_PRIORITY_CLASS)
                changed += 1
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.Error) as exc:
                logger.warning("Não foi possível ajustar PID %s: %s", process.pid, exc)
        return changed

    def restore(self) -> int:
        restored = 0
        for pid, priority in list(self._original_priorities.items()):
            try:
                psutil.Process(pid).nice(priority)
                restored += 1
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.Error) as exc:
                logger.warning("Não foi possível restaurar PID %s: %s", pid, exc)
            finally:
                self._original_priorities.pop(pid, None)
        return restored

    @property
    def active_count(self) -> int:
        return len(self._original_priorities)
