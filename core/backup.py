import json
import hashlib
import winreg
import datetime as dt
import logging
import threading
from pathlib import Path
from utils.helpers import is_admin

logger = logging.getLogger("OptimizerSystems.Backup")

BACKUP_SCHEMA_VERSION = 2
MANUAL_BACKUP_ITEMS = (
    (winreg.HKEY_CURRENT_USER, r"Control Panel\Desktop", "MenuShowDelay"),
    (
        winreg.HKEY_LOCAL_MACHINE,
        r"SYSTEM\CurrentControlSet\Control\Session Manager\Memory Management",
        "PagingFiles",
    ),
    (
        winreg.HKEY_LOCAL_MACHINE,
        r"SYSTEM\CurrentControlSet\Control\Session Manager\Memory Management",
        "ExistingPageFiles",
    ),
)


class RegistryBackup:
    def __init__(self, backup_file):
        self.backup_file = Path(backup_file)
        self.backup_file.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()

    def load_backups(self):
        if not self.backup_file.exists():
            return {"registry_history": []}
        try:
            data = json.loads(self.backup_file.read_text(encoding="utf-8"))
            if not isinstance(data, dict) or not isinstance(
                data.get("registry_history", []), list
            ):
                raise ValueError("Formato de backup inválido")
            self._validate_history(data["registry_history"])
            checksum = data.get("checksum")
            if checksum and checksum != self._checksum(data):
                raise ValueError("Checksum do backup inválido")
            return data
        except (OSError, ValueError, json.JSONDecodeError):
            logger.warning("Histórico de backup indisponível ou inválido; iniciando novo histórico.")
            return {"registry_history": []}

    def save_backups(self, data):
        with self._lock:
            data = dict(data)
            data["schema_version"] = BACKUP_SCHEMA_VERSION
            data["checksum"] = self._checksum(data)
            temporary = self.backup_file.with_suffix(".tmp")
            temporary.write_text(
                json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8"
            )
            temporary.replace(self.backup_file)

    def create_backup(self, items, description="Backup Automático"):
        with self._lock:
            return self._create_backup(items, description)

    def _create_backup(self, items, description):
        """
        items: lista de tuplas (hive, path, name)
        """
        data = self.load_backups()
        batch_id = dt.datetime.now().isoformat(timespec="microseconds")
        timestamp = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        batch_entry = {
            "id": batch_id,
            "timestamp": timestamp,
            "description": description,
            "entries": [],
        }

        for hive_handle, path, name in items:
            entry = self._get_registry_value(hive_handle, path, name)
            batch_entry["entries"].append(entry)
            logger.info(
                f"Backup de valor: {self._hive_name(hive_handle)}\\{path}\\{name}"
            )

        data["registry_history"].append(batch_entry)
        # Keep the history useful without letting it grow without bound.
        data["registry_history"] = data["registry_history"][-100:]
        self.save_backups(data)
        return batch_id

    @staticmethod
    def _validate_history(history):
        required_batch = {"id", "timestamp", "description", "entries"}
        required_entry = {"hive", "path", "name", "exists", "type", "value"}
        for batch in history:
            if not isinstance(batch, dict) or not required_batch.issubset(batch):
                raise ValueError("Lote de backup inválido")
            if not isinstance(batch["entries"], list):
                raise ValueError("Entradas de backup inválidas")
            for entry in batch["entries"]:
                if not isinstance(entry, dict) or not required_entry.issubset(entry):
                    raise ValueError("Entrada de backup inválida")
                if entry["exists"] and not isinstance(entry["value"], dict):
                    raise ValueError("Valor de Registro inválido")

    @staticmethod
    def _checksum(data):
        payload = {
            "schema_version": data.get("schema_version", 1),
            "registry_history": data.get("registry_history", []),
        }
        encoded = json.dumps(
            payload, sort_keys=True, ensure_ascii=False, separators=(",", ":")
        ).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()

    def restore_backup(self, batch_id=None):
        if not is_admin():
            raise PermissionError(
                "Privilégios de administrador necessários para restaurar o Registro."
            )

        data = self.load_backups()
        history = data.get("registry_history", [])

        if not history:
            raise FileNotFoundError("Nenhum backup encontrado.")

        # Se não informar ID, pega o último
        if batch_id:
            target_batch = next((b for b in history if b.get("id") == batch_id), None)
            if target_batch is None:
                raise FileNotFoundError(f"Backup não encontrado: {batch_id}")
        else:
            target_batch = history[-1]

        restored = 0
        errors = []

        for entry in reversed(target_batch["entries"]):
            try:
                self._set_registry_value(entry)
                restored += 1
            except (OSError, ValueError, TypeError, KeyError) as e:
                errors.append(
                    f"Erro ao restaurar {entry.get('path', '?')}\\{entry.get('name', '?')}: {e}"
                )
                logger.exception(f"Falha na restauração: {e}")

        if errors:
            raise RuntimeError(
                f"Restauração parcial: {restored} itens. Erros: {len(errors)}"
            )

        logger.info(f"Backup {target_batch['id']} restaurado com sucesso.")
        return restored

    def _get_registry_value(self, hive, path, name):
        hive_name = self._hive_name(hive)
        entry = {
            "hive": hive_name,
            "path": path,
            "name": name,
            "exists": False,
            "type": None,
            "value": None,
        }
        try:
            with winreg.OpenKey(hive, path, 0, winreg.KEY_READ) as key:
                value, reg_type = winreg.QueryValueEx(key, name)
                entry.update(
                    {"exists": True, "type": reg_type, "value": self._serialize(value)}
                )
        except FileNotFoundError:
            pass
        return entry

    def _set_registry_value(self, entry):
        hive = self._hive_handle(entry["hive"])
        if hive is None:
            raise ValueError(f"Hive de Registro desconhecida: {entry['hive']}")
        try:
            if entry["exists"]:
                # Tenta abrir ou criar a chave correspondente
                try:
                    key = winreg.OpenKey(hive, entry["path"], 0, winreg.KEY_SET_VALUE)
                except FileNotFoundError:
                    # Se a chave inteira não existir, nós a criamos
                    key = winreg.CreateKey(hive, entry["path"])

                with key:
                    winreg.SetValueEx(
                        key,
                        entry["name"],
                        0,
                        entry["type"],
                        self._deserialize(entry["value"]),
                    )
            else:
                # Se o valor não deve existir, tentamos deletá-lo se a chave existir
                try:
                    with winreg.OpenKey(
                        hive, entry["path"], 0, winreg.KEY_SET_VALUE
                    ) as key:
                        winreg.DeleteValue(key, entry["name"])
                except FileNotFoundError:
                    # Se a chave ou valor já não existirem, o resultado pretendido já está obtido
                    pass
        except OSError as e:
            logger.exception(
                f"Erro ao restaurar o valor de registro para {entry.get('hive')}\\{entry.get('path')}\\{entry.get('name')}: {e}"
            )
            raise e

    def _serialize(self, value):
        if isinstance(value, bytes):
            return {"kind": "bytes", "data": value.hex()}
        return {"kind": "plain", "data": value}

    def _deserialize(self, value_obj):
        if value_obj["kind"] == "bytes":
            return bytes.fromhex(value_obj["data"])
        return value_obj["data"]

    def _hive_name(self, handle):
        names = {
            winreg.HKEY_LOCAL_MACHINE: "HKLM",
            winreg.HKEY_CURRENT_USER: "HKCU",
            winreg.HKEY_USERS: "HKU",
        }
        return names.get(handle, str(handle))

    def _hive_handle(self, name):
        handles = {
            "HKLM": winreg.HKEY_LOCAL_MACHINE,
            "HKCU": winreg.HKEY_CURRENT_USER,
            "HKU": winreg.HKEY_USERS,
        }
        return handles.get(name)
