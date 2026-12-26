import psutil
import logging
import time
from collections import deque
from utils.helpers import get_system_drive

logger = logging.getLogger("OptimizerSystems.Monitor")


class SystemMonitor:
    def __init__(self):
        self.net_io_prev = psutil.net_io_counters()
        self.net_time_prev = time.monotonic()
        self.history = deque(maxlen=60)

    def get_stats(self):
        stats = {
            "cpu": 0,
            "ram": 0,
            "disk": 0,
            "net_up": 0,
            "net_down": 0,
            "net_available": True,
        }
        try:
            stats["cpu"] = psutil.cpu_percent()
            stats["ram"] = psutil.virtual_memory().percent

            drive = get_system_drive()
            stats["disk"] = psutil.disk_usage(f"{drive}\\").percent
        except OSError as e:
            logger.exception(f"Erro no monitoramento de hardware: {e}")

        try:
            net_io = psutil.net_io_counters()
            now = time.monotonic()
            elapsed = max(now - self.net_time_prev, 0.001)
            stats["net_up"] = (
                (net_io.bytes_sent - self.net_io_prev.bytes_sent) / elapsed / 1024
            )
            stats["net_down"] = (
                (net_io.bytes_recv - self.net_io_prev.bytes_recv) / elapsed / 1024
            )
            self.net_io_prev = net_io
            self.net_time_prev = now
        except OSError as e:
            # Erro comum no Windows: GetAdaptersAddresses() syscall failed
            stats["net_available"] = False
            # Registrar apenas uma vez para não poluir o log
            if not hasattr(self, "_net_error_logged"):
                logger.warning(f"Monitoramento de rede indisponível: {e}")
                self._net_error_logged = True

        self.history.append(dict(stats))
        return stats

    def get_history_summary(self):
        if not self.history:
            return {"samples": 0, "cpu_avg": 0.0, "ram_avg": 0.0, "disk_avg": 0.0}
        samples = list(self.history)
        return {
            "samples": len(samples),
            "cpu_avg": sum(item["cpu"] for item in samples) / len(samples),
            "ram_avg": sum(item["ram"] for item in samples) / len(samples),
            "disk_avg": sum(item["disk"] for item in samples) / len(samples),
        }
