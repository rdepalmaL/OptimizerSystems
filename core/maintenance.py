from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path
import logging
from utils.helpers import get_system_drive

logger = logging.getLogger("OptimizerSystems.Maintenance")


class WindowsMaintenance:
    """Operações de manutenção do Windows usadas pela tela de Armazenamento."""

    def __init__(self, cleaner):
        self.cleaner = cleaner

    @staticmethod
    def _run(command: list[str]) -> subprocess.CompletedProcess[str]:
        if os.name != "nt":
            raise RuntimeError("Esta operação requer Windows.")
        return subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )

    @staticmethod
    def _check(result: subprocess.CompletedProcess[str], command: str) -> None:
        if result.returncode != 0:
            output = (result.stderr or result.stdout or "").strip()
            if command == "winsxs" and result.returncode == 2:
                raise RuntimeError(
                    "O DISM não conseguiu analisar o armazenamento de componentes "
                    "(código 2: arquivo não encontrado). Isso normalmente indica "
                    "que a imagem do Windows está incompleta ou precisa de reparo. "
                    "Execute primeiro 'DISM /Online /Cleanup-Image /RestoreHealth' "
                    "como administrador e depois tente novamente. O log fica em "
                    "C:\\Windows\\Logs\\DISM\\dism.log."
                )
            raise RuntimeError(f"{command} retornou código {result.returncode}. {output}")

    @staticmethod
    def _resolve_command(command: str) -> str | None:
        found = shutil.which(command)
        if found or command.lower() != "dotnet":
            return found

        program_files = Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
        local_app_data = Path(os.environ.get("LOCALAPPDATA", ""))
        candidates = (
            program_files / "dotnet" / "dotnet.exe",
            local_app_data / "Microsoft" / "dotnet" / "dotnet.exe",
        )
        return next((str(path) for path in candidates if path.is_file()), None)

    @classmethod
    def _available(cls, command: str) -> bool:
        return cls._resolve_command(command) is not None

    @classmethod
    def _service_is_running(cls, service: str) -> bool:
        result = cls._run(["sc", "query", service])
        return result.returncode == 0 and bool(
            re.search(r"STATE\s*:\s*\d+\s+RUNNING", result.stdout or "", re.IGNORECASE)
        )

    def safe_maintenance(self) -> str:
        """Executa somente as ações explícitas da manutenção segura."""
        results: list[str] = []
        commands = [
            (["DISM", "/Online", "/Cleanup-Image", "/StartComponentCleanup"], "DISM"),
            (["ipconfig", "/flushdns"], "DNS"),
            (["dotnet", "nuget", "locals", "all", "--clear"], "NuGet"),
        ]
        for command, label in commands:
            executable = self._resolve_command(command[0])
            if not executable:
                results.append(f"{label}: ignorado (comando não encontrado)")
                continue
            result = self._run([executable, *command[1:]])
            if result.returncode == 0:
                results.append(f"{label}: OK")
            else:
                detail = (result.stderr or result.stdout or "").strip()
                results.append(f"{label}: falhou ({result.returncode}) {detail}".strip())

        for name, path in self.cleaner.get_standard_paths().items():
            try:
                removed, errors = self.cleaner.clean_folder(path)
                results.append(f"{name}: {removed} itens, {errors} falhas")
            except (OSError, ValueError, PermissionError) as exc:
                results.append(f"{name}: ignorado ({exc})")

        # Executa a ferramenta nativa em modo de baixo impacto, sem apagar
        # arquivos fora das categorias selecionadas pelo Windows.
        if self._available("cleanmgr"):
            result = self._run(["cleanmgr", "/verylowdisk"])
            if result.returncode == 0:
                results.append("cleanmgr: OK")
            else:
                results.append(f"cleanmgr: falhou ({result.returncode})")
        else:
            results.append("cleanmgr: ignorado (comando não encontrado)")
        return "\n".join(results)

    @staticmethod
    def update_cache_path() -> Path:
        system_root = os.environ.get("SystemRoot", r"C:\Windows")
        return Path(system_root) / "SoftwareDistribution" / "Download"

    def update_cache_size(self) -> int:
        path = self.update_cache_path()
        if not path.exists():
            return 0
        total = 0
        for root, dirs, files in os.walk(path, topdown=True):
            dirs[:] = [
                name for name in dirs
                if not self.cleaner._is_link_or_reparse_point(os.path.join(root, name))
            ]
            for name in files:
                item = os.path.join(root, name)
                if not self.cleaner._is_link_or_reparse_point(item):
                    try:
                        total += os.path.getsize(item)
                    except OSError:
                        pass
        return total

    def clear_update_cache(self) -> str:
        """Limpa apenas Download do Windows Update e sempre tenta religar serviços."""
        stopped: list[str] = []
        try:
            for service in ("wuauserv", "bits"):
                if not self._service_is_running(service):
                    continue
                result = self._run(["net", "stop", service])
                if result.returncode != 0:
                    self._check(result, f"net stop {service}")
                stopped.append(service)

            path = self.update_cache_path()
            removed, errors = 0, 0
            if path.exists():
                for root, dirs, files in os.walk(path, topdown=False):
                    for name in files:
                        item = os.path.join(root, name)
                        try:
                            if not self.cleaner._is_link_or_reparse_point(item):
                                os.remove(item)
                                removed += 1
                        except OSError:
                            errors += 1
                    for name in dirs:
                        item = os.path.join(root, name)
                        try:
                            if not self.cleaner._is_link_or_reparse_point(item):
                                os.rmdir(item)
                        except OSError:
                            errors += 1
            return f"{removed} itens removidos; {errors} falhas (arquivos em uso podem permanecer)."
        finally:
            for service in reversed(stopped):
                result = self._run(["net", "start", service])
                if result.returncode != 0:
                    logger.warning("Não foi possível restaurar o serviço %s", service)

    def run_diagnostic(self, kind: str) -> str:
        drive = get_system_drive().rstrip("\\/")
        drive_root = f"{drive}\\"
        drive_name = drive.rstrip(":")
        commands = {
            "winsxs": ["DISM", "/Online", "/Cleanup-Image", "/AnalyzeComponentStore"],
            "disk": ["powershell", "-NoProfile", "-Command", f"Get-PSDrive {drive_name}"],
            "top_files": [
                "powershell", "-NoProfile", "-Command",
                f"Get-ChildItem '{drive_root}' -Recurse -File -ErrorAction SilentlyContinue | "
                "Sort-Object Length -Descending | Select-Object -First 30 FullName,"
                "@{N='GB';E={[math]::Round($_.Length/1GB,2)}}",
            ],
            "top_folders": [
                "powershell", "-NoProfile", "-Command",
                f"Get-ChildItem '{drive_root}' -Directory -Force | ForEach-Object {{ "
                "$size=(Get-ChildItem $_.FullName -Recurse -File -ErrorAction SilentlyContinue | "
                "Measure-Object Length -Sum).Sum / 1GB; "
                "[PSCustomObject]@{Pasta=$_.FullName; GB=[math]::Round($size,2)} "
                "} | Sort-Object GB -Descending",
            ],
        }
        if kind not in commands:
            raise ValueError(f"Diagnóstico desconhecido: {kind}")
        result = self._run(commands[kind])
        self._check(result, kind)
        return (result.stdout or result.stderr or "").strip() or "Sem saída."
