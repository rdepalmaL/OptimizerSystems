import ctypes
import os
import sys
import platform
import uuid
import subprocess
from pathlib import Path
import logging

logger = logging.getLogger("OptimizerSystems.Utils")


def is_admin():
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except AttributeError as e:
        logger.exception("Falha ao verificar privilégios de administrador")
        return False


def is_windows():
    return (
        os.name == "nt"
        and sys.platform == "win32"
        and platform.system().lower() == "windows"
    )


def get_documents_path():
    if is_windows():
        try:

            class GUID(ctypes.Structure):
                _fields_ = [
                    ("Data1", ctypes.c_ulong),
                    ("Data2", ctypes.c_ushort),
                    ("Data3", ctypes.c_ushort),
                    ("Data4", ctypes.c_ubyte * 8),
                ]

            folder_id = uuid.UUID("fdd39ad0-238f-46af-adb4-6c85480369c7")
            folder_guid = GUID(
                folder_id.time_low,
                folder_id.time_mid,
                folder_id.time_hi_version,
                (ctypes.c_ubyte * 8)(
                    folder_id.clock_seq_hi_variant,
                    folder_id.clock_seq_low,
                    *folder_id.node.to_bytes(6, "big"),
                ),
            )
            caminho = ctypes.c_wchar_p()
            resultado = ctypes.windll.shell32.SHGetKnownFolderPath(
                ctypes.byref(folder_guid),
                0,
                None,
                ctypes.byref(caminho),
            )
            if resultado == 0 and caminho.value:
                documentos = Path(caminho.value)
                ctypes.windll.ole32.CoTaskMemFree(caminho)
                return documentos
            ctypes.windll.ole32.CoTaskMemFree(caminho)
        except (AttributeError, OSError) as e:
            logger.exception("Falha ao obter pasta Documentos via SHGetKnownFolderPath")

    user_profile = os.environ.get("USERPROFILE")
    if user_profile:
        return Path(user_profile) / "Documents"
    return Path.home() / "Documents"


def format_bytes(total):
    for unidade in ("B", "KB", "MB", "GB"):
        if total < 1024:
            return f"{total:.1f} {unidade}"
        total /= 1024
    return f"{total:.1f} TB"


def get_system_drive():
    return os.environ.get("SystemDrive", "C:")


def get_total_ram_kb():
    try:
        import psutil

        return psutil.virtual_memory().total // 1024
    except ImportError:
        logger.debug("psutil não instalado — get_total_ram_kb retorna 0")
        return 0
    except OSError:
        logger.exception("Erro ao obter memória total")
        return 0


def get_cpu_caches_kb():
    caches = {"l2": 0, "l3": 0}
    try:
        cmd = [
            "powershell",
            "-NoProfile",
            "-Command",
            "Get-CimInstance Win32_Processor | Select-Object L2CacheSize, L3CacheSize | Format-List",
        ]
        flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        output = subprocess.check_output(cmd, text=True, creationflags=flags)
        for line in output.splitlines():
            if ":" in line:
                key, val = line.split(":", 1)
                key = key.strip()
                val = val.strip()
                if key == "L2CacheSize" and val.isdigit():
                    caches["l2"] = int(val)
                elif key == "L3CacheSize" and val.isdigit():
                    caches["l3"] = int(val)
    except subprocess.CalledProcessError:
        logger.exception("Erro ao executar PowerShell para detectar caches CPU")
    except OSError:
        logger.exception("Erro ao detectar caches CPU")
    return caches
