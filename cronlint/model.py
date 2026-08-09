from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass(frozen=True)
class CronSpec:
    minutes: frozenset[int]
    hours: frozenset[int]
    days: frozenset[int]
    months: frozenset[int]
    weekdays: frozenset[int]
    dom_restricted: bool
    dow_restricted: bool

    def matches(self, moment: datetime) -> bool:
        if moment.minute not in self.minutes:
            return False
        if moment.hour not in self.hours:
            return False
        if moment.month not in self.months:
            return False
        dom = moment.day in self.days
        dow = ((moment.weekday() + 1) % 7) in self.weekdays
        if self.dom_restricted and self.dow_restricted:
            return dom or dow
        return dom and dow


@dataclass(frozen=True)
class CronEntry:
    line_no: int
    command: str
    spec: CronSpec | None = None
    error: str | None = None


@dataclass(frozen=True)
class Issue:
    line_no: int
    message: str


@dataclass(frozen=True)
class Overlap:
    first_line: int
    second_line: int
    when: datetime


@dataclass
class LintResult:
    entries: list[CronEntry] = field(default_factory=list)
    issues: list[Issue] = field(default_factory=list)
    overlaps: list[Overlap] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.issues and not self.overlaps
