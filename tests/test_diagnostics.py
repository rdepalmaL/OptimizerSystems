from core.diagnostics import WindowsDiagnostics


def test_progress_runner_extracts_percentages(monkeypatch):
    lines = ["Beginning", "Deployment Image Servicing: 25.0%", "Done: 100%"]

    class FakeStdout:
        def __iter__(self):
            return iter(line + "\n" for line in lines)

    class FakeProcess:
        stdout = FakeStdout()

        def wait(self):
            return 0

    monkeypatch.setattr("core.diagnostics.os.name", "nt")
    monkeypatch.setattr("core.diagnostics.subprocess.Popen", lambda *a, **k: FakeProcess())
    observed = []

    code, output = WindowsDiagnostics().run_with_progress(["test"], lambda line, p: observed.append(p))

    assert code == 0
    assert "25.0%" in output
    assert [value for value in observed if value is not None] == [25, 100]
