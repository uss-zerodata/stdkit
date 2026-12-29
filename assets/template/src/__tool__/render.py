"""Rich output of results. It reads result objects and decides nothing about them."""

from __future__ import annotations

import json

from rich.table import Table
from stdkit import console

from . import texts
from .models import ScanResult
from .scan import scan_record


def as_json(result: ScanResult) -> str:
    return json.dumps(scan_record(result), indent=2)


def show_scan(result: ScanResult) -> None:
    rows = Table("suffix", "files", box=None, pad_edge=False)
    for count in result.counts:
        rows.add_row(console.escape(count.suffix), str(count.files))
    console.table(rows)
    if not result.counts:  # UI-10: the headers stay, and the text says how to get data
        console.info(texts.NO_FILES.format(folder=result.folder))
