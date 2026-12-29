"""The public names of __tool__. Other code imports from here only (ARC-31)."""

from __future__ import annotations

from .errors import __Tool__Error, __Tool__FolderError
from .models import ScanResult, SuffixCount
from .scan import scan_folder, scan_record

__all__ = [
    "ScanResult",
    "SuffixCount",
    "__Tool__Error",
    "__Tool__FolderError",
    "scan_folder",
    "scan_record",
]
