import sys
from utils import helpers


def test_format_bytes():
    out = helpers.format_bytes(512)
    assert isinstance(out, str)
    assert out.startswith("512")


def test_get_system_drive():
    drive = helpers.get_system_drive()
    assert isinstance(drive, str)
    assert len(drive) >= 1
