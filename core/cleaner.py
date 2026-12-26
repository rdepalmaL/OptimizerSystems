import os
import shutil
import logging
from pathlib import Path
from utils.helpers import get_system_drive

logger = logging.getLogger("OptimizerSystems.Cleaner")


class SystemCleaner:
    def __init__(self):
        system_drive = get_system_drive()
        self.protected_paths = {
            os.path.normcase(os.path.realpath(os.path.abspath(f"{system_drive}\\Windows"))),
            os.path.normcase(
                os.path.realpath(os.path.abspath(f"{system_drive}\\Windows\\System32"))
            ),
            os.path.normcase(os.path.realpath(os.path.abspath(f"{system_drive}\\Users"))),
            os.path.normcase(os.path.realpath(os.path.abspath(f"{system_drive}\\"))),
        }

    def get_standard_paths(self):
        system_drive = get_system_drive()
        paths = {}
        system_temp = os.path.join(system_drive, "Windows", "Temp")
        user_temp = os.environ.get("TEMP") or os.path.expandvars("%TEMP%")
        if os.path.isdir(system_temp):
            paths["System Temp"] = system_temp
        if os.path.isdir(user_temp):
            paths["User Temp"] = user_temp

        # Adicionando Navegadores
        local_app_data = os.environ.get("LOCALAPPDATA")
        if local_app_data:
            chrome_cache = os.path.join(
                local_app_data, r"Google\Chrome\User Data\Default\Cache\Cache_Data"
            )
            edge_cache = os.path.join(
                local_app_data, r"Microsoft\Edge\User Data\Default\Cache\Cache_Data"
            )

            if os.path.exists(chrome_cache):
                paths["Chrome Cache"] = chrome_cache
            if os.path.exists(edge_cache):
                paths["Edge Cache"] = edge_cache

        return paths

    @staticmethod
    def _is_link_or_reparse_point(path):
        """Do not descend into symbolic links or Windows junction/reparse points."""
        try:
            if os.path.islink(path):
                return True
            attributes = getattr(os.lstat(path), "st_file_attributes", 0)
            return bool(attributes & 0x400)  # FILE_ATTRIBUTE_REPARSE_POINT
        except OSError:
            return True

    def preview_cleanup(self, folder_path):
        folder_path = self._validate_path(folder_path)
        stats = {"files": 0, "folders": 0, "size": 0}

        for root, dirs, files in os.walk(folder_path, topdown=True):
            dirs[:] = [
                directory
                for directory in dirs
                if not self._is_link_or_reparse_point(os.path.join(root, directory))
            ]
            stats["folders"] += len(dirs)

            for f in files:
                f_path = os.path.join(root, f)
                if not self._is_link_or_reparse_point(f_path):
                    stats["files"] += 1
                    try:
                        stats["size"] += os.path.getsize(f_path)
                    except OSError:
                        pass
        return stats

    def clean_folder(self, folder_path):
        folder_path = self._validate_path(folder_path)
        removed = 0
        errors = 0

        for root, dirs, files in os.walk(folder_path, topdown=False):
            for f in files:
                path = os.path.join(root, f)
                try:
                    if not self._is_link_or_reparse_point(path):
                        os.remove(path)
                        removed += 1
                except OSError as e:
                    errors += 1
                    logger.debug(f"Falha ao remover arquivo {path}: {e}")

            for d in dirs:
                path = os.path.join(root, d)
                try:
                    if not self._is_link_or_reparse_point(path):
                        shutil.rmtree(path)
                        removed += 1
                except OSError as e:
                    errors += 1
                    logger.debug(f"Falha ao remover pasta {path}: {e}")

        logger.info(
            f"Limpeza em {folder_path}: {removed} itens removidos, {errors} falhas."
        )
        return removed, errors

    def _validate_path(self, path):
        abs_path = os.path.abspath(path)
        norm_path = os.path.normcase(os.path.realpath(abs_path))

        if norm_path in self.protected_paths:
            raise ValueError(f"Caminho protegido: {path}")

        allowed = [
            os.path.normcase(os.path.realpath(os.path.abspath(p)))
            for p in self.get_standard_paths().values()
        ]
        if norm_path not in allowed:
            # Permite subpastas das permitidas
            is_subfolder = any(norm_path.startswith(p + os.sep) for p in allowed)
            if not is_subfolder:
                raise ValueError(f"Caminho não autorizado para limpeza: {path}")

        if not os.path.isdir(abs_path):
            raise FileNotFoundError(f"Pasta não encontrada: {path}")

        if self._is_link_or_reparse_point(abs_path):
            raise ValueError(f"Caminho de limpeza não pode ser um link: {path}")

        return abs_path
