from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class HealthReport:
    score: int
    level: str
    recommendations: tuple[str, ...]


def evaluate_system_health(stats: dict[str, float]) -> HealthReport:
    """Create an explainable health score from read-only current metrics."""
    score = 100
    recommendations: list[str] = []
    disk = float(stats.get("disk", 0))
    ram = float(stats.get("ram", 0))
    cpu = float(stats.get("cpu", 0))

    if disk >= 95:
        score -= 30
        recommendations.append("disk_critical")
    elif disk >= 85:
        score -= 15
        recommendations.append("disk_high")
    if ram >= 90:
        score -= 25
        recommendations.append("ram_high")
    elif ram >= 80:
        score -= 10
        recommendations.append("ram_attention")
    if cpu >= 95:
        score -= 20
        recommendations.append("cpu_high")

    score = max(0, min(100, score))
    level = "good" if score >= 80 else "attention" if score >= 60 else "critical"
    return HealthReport(score, level, tuple(recommendations))
