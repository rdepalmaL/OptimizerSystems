import subprocess
from core.gpu_optimizer import GPUOptimizer


def test_gpu_detection_nvidia(monkeypatch):
    # Simulate subprocess output
    monkeypatch.setattr(
        subprocess, "check_output", lambda *a, **k: "Name : NVIDIA GeForce\n"
    )
    g = GPUOptimizer()
    assert g.is_nvidia()


def test_gpu_detection_empty(monkeypatch):
    monkeypatch.setattr(subprocess, "check_output", lambda *a, **k: "")
    g = GPUOptimizer()
    assert not g.is_nvidia()


def test_gpu_names_are_normalized(monkeypatch):
    monkeypatch.setattr(
        subprocess,
        "check_output",
        lambda *a, **k: "Name : NVIDIA GeForce\nAMD Radeon\nAMD Radeon\n",
    )
    g = GPUOptimizer()
    assert g.get_gpu_names() == ["NVIDIA GeForce", "AMD Radeon"]
