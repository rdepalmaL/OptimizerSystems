from preflight import CheckResult, format_report, has_required_failure


def test_required_failure_is_detected():
    results = [CheckResult("PowerShell", False, True, "ausente")]
    assert has_required_failure(results)


def test_optional_failure_does_not_block_startup():
    results = [CheckResult("dotnet", False, False, "ausente")]
    assert not has_required_failure(results)
    assert "[AVISO] dotnet" in format_report(results)
