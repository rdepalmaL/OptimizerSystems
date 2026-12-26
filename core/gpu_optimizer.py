import winreg
import logging
import subprocess
import os
import re
from utils.helpers import is_admin

logger = logging.getLogger("OptimizerSystems.GPU")


class GPUOptimizer:
    def __init__(self, backup_mgr=None):
        self.backup_mgr = backup_mgr
        self.gpu_info = self._get_gpu_info()

    def _get_gpu_info(self):
        try:
            # Usando PowerShell para maior compatibilidade
            cmd = [
                "powershell",
                "-NoProfile",
                "-Command",
                "Get-CimInstance Win32_VideoController | Select-Object -ExpandProperty Name",
            ]
            flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
            return subprocess.check_output(
                cmd, text=True, creationflags=flags, timeout=10
            )
        except (
            subprocess.CalledProcessError,
            subprocess.TimeoutExpired,
            FileNotFoundError,
            OSError,
        ) as e:
            logger.exception(f"Erro ao detectar GPU: {e}")
            return ""

    def is_nvidia(self):
        return "NVIDIA" in self.gpu_info.upper()

    def is_amd(self):
        info = self.gpu_info.upper()
        return "AMD" in info or "RADEON" in info

    def get_gpu_names(self):
        """Return normalized display-adapter names for the interface."""
        names = []
        for line in self.gpu_info.splitlines():
            name = re.sub(r"^\s*Name\s*:\s*", "", line, flags=re.IGNORECASE).strip()
            if name and name not in names:
                names.append(name)
        return names

    def apply_nvidia_max_performance(self):
        if not is_admin():
            raise PermissionError("Admin requerido para alterar drivers.")

        # O NVIDIA PowerMizer é controlado por várias chaves GUID.
        # Vamos tentar localizar as chaves de vídeo ativas.
        video_key_path = r"SYSTEM\CurrentControlSet\Control\Video"
        applied_count = 0

        try:
            with winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE, video_key_path, 0, winreg.KEY_READ
            ) as video_key:
                items_to_backup = []
                i = 0
                while True:
                    try:
                        guid = winreg.EnumKey(video_key, i)
                        i += 1
                        full_path = rf"{video_key_path}\{guid}\0000"
                        try:
                            with winreg.OpenKey(
                                winreg.HKEY_LOCAL_MACHINE,
                                full_path,
                                0,
                                winreg.KEY_QUERY_VALUE,
                            ) as adapter_key:
                                driver_desc, _ = winreg.QueryValueEx(
                                    adapter_key, "DriverDesc"
                                )
                            if "NVIDIA" not in str(driver_desc).upper():
                                continue
                        except OSError:
                            continue
                        items_to_backup.extend(
                            [
                                (winreg.HKEY_LOCAL_MACHINE, full_path, "PerfLevelSrc"),
                                (
                                    winreg.HKEY_LOCAL_MACHINE,
                                    full_path,
                                    "PowerMizerEnable",
                                ),
                                (
                                    winreg.HKEY_LOCAL_MACHINE,
                                    full_path,
                                    "PowerMizerLevel",
                                ),
                                (
                                    winreg.HKEY_LOCAL_MACHINE,
                                    full_path,
                                    "PowerMizerLevelAC",
                                ),
                            ]
                        )
                    except OSError:
                        break

            self._create_backup(
                items_to_backup, "Backup automático antes da otimização NVIDIA"
            )

            with winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE, video_key_path, 0, winreg.KEY_READ
            ) as video_key:
                i = 0
                while True:
                    try:
                        guid = winreg.EnumKey(video_key, i)
                        i += 1
                        full_path = rf"{video_key_path}\{guid}\0000"
                        try:
                            with winreg.OpenKey(
                                winreg.HKEY_LOCAL_MACHINE,
                                full_path,
                                0,
                                winreg.KEY_SET_VALUE | winreg.KEY_QUERY_VALUE,
                            ) as subkey:
                                driver_desc, _ = winreg.QueryValueEx(
                                    subkey, "DriverDesc"
                                )
                                if "NVIDIA" not in str(driver_desc).upper():
                                    continue
                                # Tweaks de Performance NVIDIA (PowerMizer)
                                winreg.SetValueEx(
                                    subkey, "PerfLevelSrc", 0, winreg.REG_DWORD, 0x3322
                                )
                                winreg.SetValueEx(
                                    subkey, "PowerMizerEnable", 0, winreg.REG_DWORD, 1
                                )
                                winreg.SetValueEx(
                                    subkey, "PowerMizerLevel", 0, winreg.REG_DWORD, 1
                                )
                                winreg.SetValueEx(
                                    subkey, "PowerMizerLevelAC", 0, winreg.REG_DWORD, 1
                                )
                                applied_count += 1
                        except OSError:
                            continue
                    except OSError:
                        break

            logger.info(f"Otimização NVIDIA aplicada em {applied_count} instâncias.")
            return (
                f"Otimização NVIDIA aplicada em {applied_count} instâncias de registro."
            )
        except OSError as e:
            logger.exception(f"Erro ao aplicar otimização NVIDIA: {e}")
            raise

    def apply_amd_disable_ulps(self):
        if not is_admin():
            raise PermissionError("Admin requerido.")

        # AMD ULPS costuma ficar em Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}
        class_path = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
        applied_count = 0

        try:
            with winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE, class_path, 0, winreg.KEY_READ
            ) as class_key:
                items_to_backup = []
                i = 0
                while True:
                    try:
                        subkey_name = winreg.EnumKey(class_key, i)
                        i += 1
                        if not subkey_name.isdigit():
                            continue

                        full_path = rf"{class_path}\{subkey_name}"
                        try:
                            with winreg.OpenKey(
                                winreg.HKEY_LOCAL_MACHINE,
                                full_path,
                                0,
                                winreg.KEY_QUERY_VALUE,
                            ) as subkey:
                                driver_desc, _ = winreg.QueryValueEx(
                                    subkey, "DriverDesc"
                                )
                                driver_name = str(driver_desc).upper()
                                if "AMD" not in driver_name and "RADEON" not in driver_name:
                                    continue
                                try:
                                    winreg.QueryValueEx(subkey, "EnableUlps")
                                    items_to_backup.append(
                                        (
                                            winreg.HKEY_LOCAL_MACHINE,
                                            full_path,
                                            "EnableUlps",
                                        )
                                    )
                                except FileNotFoundError:
                                    continue
                        except OSError:
                            continue
                    except OSError:
                        break

            self._create_backup(
                items_to_backup, "Backup automático antes de desativar AMD ULPS"
            )

            with winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE, class_path, 0, winreg.KEY_READ
            ) as class_key:
                i = 0
                while True:
                    try:
                        subkey_name = winreg.EnumKey(class_key, i)
                        i += 1
                        if not subkey_name.isdigit():
                            continue

                        full_path = rf"{class_path}\{subkey_name}"
                        try:
                            with winreg.OpenKey(
                                winreg.HKEY_LOCAL_MACHINE,
                                full_path,
                                0,
                                winreg.KEY_SET_VALUE | winreg.KEY_QUERY_VALUE,
                            ) as subkey:
                                driver_desc, _ = winreg.QueryValueEx(
                                    subkey, "DriverDesc"
                                )
                                driver_name = str(driver_desc).upper()
                                if "AMD" not in driver_name and "RADEON" not in driver_name:
                                    continue
                                try:
                                    winreg.QueryValueEx(subkey, "EnableUlps")
                                    winreg.SetValueEx(
                                        subkey, "EnableUlps", 0, winreg.REG_DWORD, 0
                                    )
                                    applied_count += 1
                                except FileNotFoundError:
                                    continue
                        except OSError:
                            continue
                    except OSError:
                        break

            logger.info(f"AMD ULPS desativado em {applied_count} instâncias.")
            return f"AMD ULPS desativado em {applied_count} instâncias."
        except OSError as e:
            logger.exception(f"Erro ao desativar AMD ULPS: {e}")
            raise

    def _create_backup(self, items, description):
        if not items:
            return
        if not self.backup_mgr:
            raise RuntimeError("Gerenciador de backup indisponível.")
        try:
            self.backup_mgr.create_backup(items, description=description)
        except (OSError, PermissionError, RuntimeError) as e:
            logger.exception(f"Falha ao criar backup de GPU: {e}")
            raise RuntimeError(
                "Não foi possível criar o backup antes de alterar o driver."
            ) from e
