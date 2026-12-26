import winreg
import logging
from utils.helpers import is_admin

logger = logging.getLogger("OptimizerSystems.Startup")


class StartupManager:
    def __init__(self, backup_mgr=None):
        self.backup_mgr = backup_mgr
        self.keys = [
            (
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Run",
            ),
            (
                winreg.HKEY_LOCAL_MACHINE,
                r"Software\Microsoft\Windows\CurrentVersion\Run",
            ),
        ]

    def get_startup_items(self):
        items = []
        for hive, path in self.keys:
            try:
                access = winreg.KEY_READ
                with winreg.OpenKey(hive, path, 0, access) as key:
                    i = 0
                    while True:
                        try:
                            name, value, _ = winreg.EnumValue(key, i)
                            items.append(
                                {
                                    "name": name,
                                    "command": value,
                                    "hive": (
                                        "HKCU"
                                        if hive == winreg.HKEY_CURRENT_USER
                                        else "HKLM"
                                    ),
                                    "path": path,
                                }
                            )
                            i += 1
                        except OSError:
                            break
            except OSError as e:
                logger.debug(
                    f"Não foi possível ler a chave de inicialização {path}: {e}"
                )
        return items

    def remove_startup_item(self, name, hive_name):
        hive = (
            winreg.HKEY_CURRENT_USER
            if hive_name == "HKCU"
            else winreg.HKEY_LOCAL_MACHINE
        )
        path = r"Software\Microsoft\Windows\CurrentVersion\Run"

        if hive == winreg.HKEY_LOCAL_MACHINE and not is_admin():
            raise PermissionError(
                "Privilégios de administrador necessários para remover itens da HKLM."
            )

        try:
            if self.backup_mgr:
                try:
                    self.backup_mgr.create_backup(
                        [(hive, path, name)],
                        description=f"Backup automático antes de remover inicialização: {name}",
                    )
                except (OSError, PermissionError, RuntimeError) as e:
                    logger.exception(
                        f"Falha ao criar backup do item de inicialização {name}: {e}"
                    )
                    raise RuntimeError(
                        "Não foi possível criar o backup antes de alterar a inicialização."
                    ) from e

            with winreg.OpenKey(hive, path, 0, winreg.KEY_SET_VALUE) as key:
                winreg.DeleteValue(key, name)
            logger.info(f"Item de inicialização removido: {name} ({hive_name})")
            return True
        except OSError as e:
            logger.exception(f"Erro ao remover item de inicialização {name}: {e}")
            raise
