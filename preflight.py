from __future__ import annotations

import hashlib
import importlib.util
import os
import platform
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class CheckResult:
    name: str
    ok: bool
    required: bool
    detail: str


EXPECTED_STANDBY_SHA256 = (
    "6D2B18F8A8BA787D3FA4C6E36ED6C7AF66B10083CE555A21EC24B2ADA3821CBE"
)


def _command_result(name: str, required: bool = False) -> CheckResult:
    found = shutil.which(name)
    if not found and name.lower() == "dotnet":
        program_files = Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
        local_app_data = Path(os.environ.get("LOCALAPPDATA", ""))
        candidates = (
            program_files / "dotnet" / "dotnet.exe",
            local_app_data / "Microsoft" / "dotnet" / "dotnet.exe",
        )
        found = next((str(path) for path in candidates if path.is_file()), None)
    if found:
        return CheckResult(name, True, required, f"encontrado em {found}")
    return CheckResult(name, False, required, "não encontrado no PATH")


def _standby_result() -> CheckResult:
    filename = "EmptyStandbyList.exe"
    executable_dir = Path(sys.executable).resolve().parent
    source_root = Path(__file__).resolve().parent
    windows_root = Path(os.environ.get("SystemRoot", r"C:\Windows"))
    candidates = [
        windows_root / "System32" / filename,
        executable_dir / "ArquivosOtimizacao" / filename,
        executable_dir / filename,
        source_root / "ArquivosOtimizacao" / filename,
    ]
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        candidates.insert(0, Path(meipass) / "ArquivosOtimizacao" / filename)

    for candidate in dict.fromkeys(candidates):
        if not candidate.is_file():
            continue
        try:
            digest = hashlib.sha256(candidate.read_bytes()).hexdigest().upper()
        except OSError as exc:
            return CheckResult(filename, False, False, f"não pôde ser lido: {exc}")
        if digest == EXPECTED_STANDBY_SHA256:
            return CheckResult(filename, True, False, f"válido em {candidate}")
        return CheckResult(filename, False, False, "encontrado, mas com hash inválido")
    return CheckResult(filename, False, False, "não encontrado na instalação")


def check_environment() -> list[CheckResult]:
    """Check startup prerequisites without importing the GUI or third parties."""
    results: list[CheckResult] = []
    is_windows = (
        os.name == "nt"
        and sys.platform == "win32"
        and platform.system().lower() == "windows"
    )
    results.append(
        CheckResult(
            "Windows",
            is_windows,
            True,
            platform.platform() if is_windows else "este aplicativo requer Windows",
        )
    )
    if not is_windows:
        return results

    for module in ("psutil", "customtkinter"):
        available = importlib.util.find_spec(module) is not None
        results.append(
            CheckResult(
                module,
                available,
                True,
                "instalado" if available else "dependência não instalada",
            )
        )

    for command, required in (
        ("powershell", True),
        ("ipconfig", True),
        ("DISM", False),
        ("sfc", False),
        ("cleanmgr", False),
        ("dotnet", False),
    ):
        results.append(_command_result(command, required))

    results.append(_standby_result())

    try:
        import psutil

        memory_gb = psutil.virtual_memory().total / (1024**3)
        results.append(
            CheckResult("Memória", memory_gb >= 2, False, f"{memory_gb:.1f} GB detectados")
        )
        drive = os.environ.get("SystemDrive", "C:") + "\\"
        free_gb = psutil.disk_usage(drive).free / (1024**3)
        results.append(
            CheckResult(
                "Espaço livre", free_gb >= 1, False, f"{free_gb:.1f} GB livres em {drive}"
            )
        )
    except (ImportError, OSError, ValueError) as exc:
        results.append(CheckResult("Recursos do sistema", False, False, str(exc)))

    try:
        import ctypes

        admin = bool(ctypes.windll.shell32.IsUserAnAdmin())
    except (AttributeError, OSError):
        admin = False
    results.append(
        CheckResult(
            "Administrador",
            admin,
            False,
            "privilégios elevados disponíveis"
            if admin
            else "o aplicativo abrirá, mas ações protegidas podem falhar",
        )
    )
    return results


def format_report(results: list[CheckResult]) -> str:
    lines = []
    for result in results:
        marker = "OK" if result.ok else ("ERRO" if result.required else "AVISO")
        lines.append(f"[{marker}] {result.name}: {result.detail}")
    return "\n".join(lines)


def has_required_failure(results: list[CheckResult]) -> bool:
    return any(result.required and not result.ok for result in results)
