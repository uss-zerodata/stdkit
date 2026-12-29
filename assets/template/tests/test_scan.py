from __future__ import annotations

from pathlib import Path

import pytest

from __tool__ import __Tool__FolderError, scan_folder


def test_counts_by_suffix_most_first(tmp_path: Path):
    for name in ("a.py", "b.py", "c.txt", "README"):
        (tmp_path / name).touch()
    result = scan_folder(tmp_path)
    assert [(c.suffix, c.files) for c in result.counts] == [
        (".py", 2),
        ("(none)", 1),
        (".txt", 1),
    ]
    assert result.total == 4


def test_hidden_files_count_only_when_asked(tmp_path: Path):
    (tmp_path / ".hidden").mkdir()
    (tmp_path / ".hidden" / "x.py").touch()
    assert scan_folder(tmp_path).total == 0
    assert scan_folder(tmp_path, include_hidden=True).total == 1


def test_missing_folder_is_an_error_that_names_it(tmp_path: Path):
    with pytest.raises(__Tool__FolderError, match="nope"):
        scan_folder(tmp_path / "nope")
