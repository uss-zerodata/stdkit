"""Counts the files of a folder by suffix. Pure logic: it prints nothing and reads no setting."""

from __future__ import annotations

from collections import Counter
from dataclasses import asdict
from pathlib import Path

from . import texts
from .errors import __Tool__FolderError
from .models import ScanResult, SuffixCount


def scan_folder(folder: Path, *, include_hidden: bool = False) -> ScanResult:
    """The one place that computes this list (ARC-12). Every front end calls it."""
    if not folder.is_dir():
        message = texts.NOT_A_FOLDER.format(folder=folder)
        raise __Tool__FolderError(message, hint=texts.NOT_A_FOLDER_HINT)
    counts: Counter[str] = Counter()
    for path in folder.rglob("*"):
        hidden = any(part.startswith(".") for part in path.relative_to(folder).parts)
        if path.is_file() and (include_hidden or not hidden):
            counts[path.suffix or texts.NO_SUFFIX] += 1
    ordered = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    return ScanResult(str(folder), tuple(SuffixCount(s, n) for s, n in ordered))


def scan_record(result: ScanResult) -> dict[str, object]:
    """The one place that decides what a record contains (ARC-13). `--json` and an API read it."""
    return asdict(result)
