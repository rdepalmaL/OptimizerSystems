from core.health import evaluate_system_health


def test_health_is_good_for_normal_metrics():
    report = evaluate_system_health({"cpu": 20, "ram": 40, "disk": 50})
    assert report.score == 100
    assert report.level == "good"
    assert report.recommendations == ()


def test_health_explains_critical_disk_usage():
    report = evaluate_system_health({"cpu": 20, "ram": 40, "disk": 96})
    assert report.score == 70
    assert report.level == "attention"
    assert "disk_critical" in report.recommendations
