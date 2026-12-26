import os
from core.cleaner import SystemCleaner


def test_preview_and_clean(tmp_path):
    # create temp folder structure
    base = tmp_path / "tempdir"
    base.mkdir()
    f1 = base / "a.txt"
    f1.write_text("hello")
    sub = base / "sub"
    sub.mkdir()
    f2 = sub / "b.txt"
    f2.write_text("world")

    cleaner = SystemCleaner()

    # override allowed paths to include our tempdir
    cleaner.get_standard_paths = lambda: {"Temp": str(base)}

    stats = cleaner.preview_cleanup(str(base))
    assert stats["files"] >= 2

    removed, errors = cleaner.clean_folder(str(base))
    assert removed >= 2
    assert errors == 0
