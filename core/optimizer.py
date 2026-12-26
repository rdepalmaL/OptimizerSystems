import winreg
import subprocess
import logging
import os
import re
from utils.helpers import get_cpu_caches_kb, get_system_drive, get_total_ram_kb, is_admin

logger = logging.getLogger("OptimizerSystems.Optimizer")

MEMORY_MANAGEMENT_KEY = (
    r"SYSTEM\CurrentControlSet\Control\Session Manager\Memory Management"
)


class SystemOptimizer:
    def __init__(self, backup_mgr=None):
        self.backup_mgr = backup_mgr

    def get_memory_diagnostics(self):
        """Return read-only hardware/memory facts; never writes legacy tweaks."""
        return {
            "total_ram_kb": get_total_ram_kb(),
            "cpu_caches_kb": get_cpu_caches_kb(),
        }

    def set_menu_show_delay(self, value_ms):
        value_ms = self._validate_positive_int(
            value_ms, "MenuShowDelay", minimum=0, maximum=4000
        )

        # Criar backup automático antes de aplicar
        if self.backup_mgr:
            try:
                items_to_backup = [
                    (
                        winreg.HKEY_CURRENT_USER,
                        r"Control Panel\Desktop",
                        "MenuShowDelay",
                    )
                ]
                self.backup_mgr.create_backup(
                    items_to_backup,
                    description=f"Backup Automático antes de definir MenuShowDelay para {value_ms} ms",
                )
            except (OSError, PermissionError, RuntimeError) as e:
                logger.exception(
                    f"Falha ao criar backup automático para MenuShowDelay: {e}"
                )
                raise RuntimeError(
                    "Não foi possível criar o backup antes da alteração do Registro."
                ) from e

        # Usuário atual
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, r"Control Panel\Desktop", 0, winreg.KEY_SET_VALUE
        ) as key:
            winreg.SetValueEx(key, "MenuShowDelay", 0, winreg.REG_SZ, str(value_ms))

        logger.info(f"MenuShowDelay definido para {value_ms} ms")

    def apply_virtual_memory(self, initial_mb, max_mb):
        if not is_admin():
            raise PermissionError("Admin requerido.")

        initial_mb = self._validate_positive_int(initial_mb, "Memória virtual inicial")
        max_mb = self._validate_positive_int(max_mb, "Memória virtual máxima")
        if initial_mb > max_mb:
            raise ValueError("A memória virtual inicial não pode ser maior que a máxima.")

        if self.backup_mgr:
            try:
                pagefile_key = (winreg.HKEY_LOCAL_MACHINE, MEMORY_MANAGEMENT_KEY)
                self.backup_mgr.create_backup(
                    [
                        (*pagefile_key, "PagingFiles"),
                        (*pagefile_key, "ExistingPageFiles"),
                    ],
                    description="Backup automático antes de ajustar a memória virtual",
                )
            except (OSError, PermissionError, RuntimeError) as exc:
                logger.exception("Falha ao criar backup da memória virtual: %s", exc)
                raise RuntimeError(
                    "Não foi possível criar o backup antes da alteração da memória virtual."
                ) from exc

        system_drive = get_system_drive()
        pagefile_path = f"{system_drive}\\pagefile.sys"
        wmi_pagefile_path = pagefile_path.replace("\\", "\\\\")
        # Comando PowerShell para ajustar PageFile via CIM (WMI moderno).
        # O ajuste só é exposto como ação avançada porque o gerenciamento automático
        # do Windows é a opção adequada para a maioria dos computadores.
        ps_cmd = (
            "$computer = Get-CimInstance -ClassName Win32_ComputerSystem; "
            "if ($computer.AutomaticManagedPagefile) { "
            "Set-CimInstance -InputObject $computer -Property @{AutomaticManagedPagefile=$false} "
            "}; "
            f"$name = '{pagefile_path}'; "
            f"$pf = Get-CimInstance -ClassName Win32_PageFileSetting -Filter \"Name='{wmi_pagefile_path}'\"; "
            "if ($null -eq $pf) { "
            f"New-CimInstance -ClassName Win32_PageFileSetting -Property @{{Name=$name; InitialSize={initial_mb}; MaximumSize={max_mb}}} | Out-Null "
            "} else { "
            f"Set-CimInstance -InputObject $pf -Property @{{InitialSize={initial_mb}; MaximumSize={max_mb}}} "
            "}"
        )

        self._run_powershell(ps_cmd)
        logger.info(f"Memória virtual ajustada: {initial_mb}-{max_mb} MB")

    def enable_dep(self):
        if not is_admin():
            raise PermissionError("Admin requerido.")

        # OptIn is the Windows-compatible default. AlwaysOn may break legacy
        # drivers/apps and should not be silently forced by a maintenance tool.
        self._run_command(["bcdedit", "/set", "{current}", "nx", "OptIn"])
        logger.info("DEP configurado como OptIn")

    def create_restore_point(self, description="OptimizerSystems"):
        if not is_admin():
            raise PermissionError("Admin requerido.")
        self._run_powershell(
            "Checkpoint-Computer "
            f"-Description '{description}' -RestorePointType 'MODIFY_SETTINGS'"
        )
        logger.info("Ponto de restauração criado: %s", description)

    def run_defrag(self, drive=None):
        if not is_admin():
            raise PermissionError("Admin requerido.")

        drive = drive or get_system_drive()
        if not isinstance(drive, str) or len(drive) != 2 or drive[1] != ":":
            raise ValueError("Drive inválido para otimização.")

        self._run_command(["defrag", drive, "/O"])
        logger.info(f"Otimização de disco iniciada em {drive}")

    def get_registry_value(self, key_name):
        try:
            with winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE, MEMORY_MANAGEMENT_KEY, 0, winreg.KEY_READ
            ) as key:
                value, _ = winreg.QueryValueEx(key, key_name)
                return value
        except FileNotFoundError:
            return None

    def get_menu_show_delay(self):
        try:
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER, r"Control Panel\Desktop", 0, winreg.KEY_READ
            ) as key:
                value, _ = winreg.QueryValueEx(key, "MenuShowDelay")
                return value
        except FileNotFoundError:
            return None

    def get_dep_status(self):
        try:
            # Verifica o status do DEP via bcdedit
            result = self._run_command(["bcdedit", "/enum", "{current}"])
            match = re.search(
                r"\bnx\s+(alwayson|optin|optout|alwaysoff)\b", result, re.IGNORECASE
            )
            if match:
                return {
                    "alwayson": "AlwaysOn",
                    "optin": "OptIn",
                    "optout": "OptOut",
                    "alwaysoff": "AlwaysOff",
                }[match.group(1).lower()]
            return "Desconhecido"
        except (RuntimeError, OSError, subprocess.CalledProcessError) as e:
            logger.exception(f"Erro ao ler status do DEP: {e}")
            return "Erro ao ler"

    def _run_command(self, cmd):
        flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        result = subprocess.run(
            cmd, capture_output=True, check=False, text=True, creationflags=flags
        )
        if result.returncode != 0:
            error_msg = result.stderr or result.stdout or "Erro desconhecido"
            raise RuntimeError(error_msg.strip())
        return result.stdout

    def _run_powershell(self, cmd):
        full_cmd = [
            "powershell",
            "-NoProfile",
            "-Command",
            cmd,
        ]
        return self._run_command(full_cmd)

    @staticmethod
    def _validate_positive_int(value, field_name, minimum=1, maximum=4_294_967_295):
        try:
            number = int(value)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{field_name} deve ser um número inteiro.") from exc

        if number < minimum:
            raise ValueError(f"{field_name} deve ser maior ou igual a {minimum}.")
        if maximum is not None and number > maximum:
            raise ValueError(f"{field_name} deve ser menor ou igual a {maximum}.")
        return number
