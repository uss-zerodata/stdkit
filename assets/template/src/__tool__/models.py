"""The result types of __tool__. They are data: rendering reads them and nothing else."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SuffixCount:
    suffix: str
    files: int


@dataclass(frozen=True)
class ScanResult:
    folder: str
    counts: tuple[SuffixCount, ...]

    @property
    def total(self) -> int:
        return sum(count.files for count in self.counts)
