from __future__ import annotations

import os
import hashlib
import subprocess
import sys
from pathlib import Path


class StandbyCleaner:
    """Runs the bundled EmptyStandbyList utility with fixed, safe arguments."""

    COMMANDS = ("workingsets", "modifiedpagelist", "standbylist")
    EXECUTABLE_NAME = "EmptyStandbyList.exe"
    EXPECTED_SHA256 = "6D2B18F8A8BA787D3FA4C6E36ED6C7AF66B10083CE555A21EC24B2ADA3821CBE"

    def _candidate_paths(self) -> tuple[Path, ...]:
        executable_dir = Path(sys.executable).resolve().parent
        source_root = Path(__file__).resolve().parents[1]
        windows_root = Path(os.environ.get("SystemRoot", r"C:\Windows"))
        candidates = [
            windows_root / "System32" / self.EXECUTABLE_NAME,
            executable_dir / "ArquivosOtimizacao" / self.EXECUTABLE_NAME,
            executable_dir / self.EXECUTABLE_NAME,
            source_root / "ArquivosOtimizacao" / self.EXECUTABLE_NAME,
        ]
        # PyInstaller may place data files below its temporary extraction folder.
        if getattr(sys, "_MEIPASS", None):
            candidates.insert(0, Path(sys._MEIPASS) / "ArquivosOtimizacao" / self.EXECUTABLE_NAME)
        return tuple(dict.fromkeys(candidates))

    def find_executable(self) -> Path:
        for candidate in self._candidate_paths():
            if candidate.is_file():
                return candidate
        raise FileNotFoundError(
            f"{self.EXECUTABLE_NAME} não foi encontrado na instalação da aplicação."
        )

    def clear(self) -> str:
        executable = self.find_executable()
        digest = hashlib.sha256(executable.read_bytes()).hexdigest().upper()
        if digest != self.EXPECTED_SHA256:
            raise RuntimeError("O componente EmptyStandbyList.exe falhou na verificação de integridade.")
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        failures: list[str] = []

        for command in self.COMMANDS:
            completed = subprocess.run(
                [os.fspath(executable), command],
                cwd=os.fspath(executable.parent),
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
                creationflags=creationflags,
            )
            if completed.returncode != 0:
                detail = (completed.stderr or completed.stdout or "").strip()
                failures.append(f"{command}: código {completed.returncode} {detail}".strip())

        if failures:
            raise RuntimeError("; ".join(failures))
        return "Memória standby liberada com sucesso."
