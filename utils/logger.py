import logging
import json
from pathlib import Path
from logging.handlers import RotatingFileHandler


class JsonFormatter(logging.Formatter):
    """Stable JSON-lines format for diagnostics and log ingestion."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": self.formatTime(record, "%Y-%m-%dT%H:%M:%S%z"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        for key in ("event", "pid", "process_path", "uwp", "package"):
            if key in record.__dict__:
                payload[key] = record.__dict__[key]
        return json.dumps(payload, ensure_ascii=False, default=str)


def setup_logging(app_name, log_dir_name):
    # Tenta obter a pasta de documentos para salvar os logs
    try:
        from .helpers import get_documents_path

        log_dir = get_documents_path() / log_dir_name
    except ImportError:
        # Fallback caso haja erro circular ou de importacao
        log_dir = Path.home() / "Documents" / log_dir_name

    try:
        log_dir.mkdir(parents=True, exist_ok=True)
    except OSError:
        # Fallback final para pasta local se nao puder criar nos documentos
        log_dir = Path("logs")
        try:
            log_dir.mkdir(exist_ok=True)
        except OSError:
            # Se mesmo assim falhar, continuar com Path('logs') sem criar
            pass

    log_file = log_dir / f"{app_name}.log"

    logger = logging.getLogger(app_name)
    logger.setLevel(logging.INFO)
    formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    json_formatter = JsonFormatter()

    # Adiciona handlers apenas uma vez
    if not any(isinstance(h, RotatingFileHandler) for h in logger.handlers):
        fh = RotatingFileHandler(
            log_file, maxBytes=5 * 1024 * 1024, backupCount=5, encoding="utf-8"
        )
        fh.setFormatter(json_formatter)
        sh = logging.StreamHandler()
        sh.setFormatter(formatter)
        logger.addHandler(fh)
        logger.addHandler(sh)

    return logger
