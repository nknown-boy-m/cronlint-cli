from __future__ import annotations

import re
from datetime import datetime, timedelta

from .model import CronEntry, CronSpec, Issue, LintResult, Overlap


class CronSyntaxError(ValueError):
    pass


MONTHS = {name: i for i, name in enumerate('jan feb mar apr may jun jul aug sep oct nov dec'.split(), 1)}
WEEKDAYS = {name: i for i, name in enumerate('sun mon tue wed thu fri sat'.split(), 0)}
MACROS = {
    '@hourly': '0 * * * *',
    '@daily': '0 0 * * *',
    '@weekly': '0 0 * * 0',
    '@monthly': '0 0 1 * *',
    '@yearly': '0 0 1 1 *',
}
ENV_RE = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*\s*=')


def _atom(token: str, lo: int, hi: int, names: dict[str, int]) -> int:
    if token in names:
        value = names[token]
    elif token.isdigit():
        value = int(token)
    else:
        raise CronSyntaxError(f'bad value {token!r}')
    if not lo <= value <= hi:
        raise CronSyntaxError(f'value {value} outside {lo}-{hi}')
    return value


def parse_field(text: str, lo: int, hi: int, names: dict[str, int] | None = None, weekday: bool = False) -> tuple[frozenset[int], bool]:
    names = names or {}
    if not text:
        raise CronSyntaxError('empty field')
    values = set()
    for part in text.split(','):
        if not part:
            raise CronSyntaxError('empty list item')
        base, _, step_text = part.partition('/')
        step = 1
        if step_text:
            if not step_text.isdigit() or int(step_text) < 1:
                raise CronSyntaxError(f'bad step {step_text!r}')
            step = int(step_text)
        if base == '*':
            start, end = lo, hi
        elif '-' in base:
            left, right = base.split('-', 1)
            start = _atom(left, lo, hi, names)
            end = _atom(right, lo, hi, names)
            if start > end:
                raise CronSyntaxError('range start after end')
        else:
            start = _atom(base, lo, hi, names)
            end = hi if step > 1 else start
        values.update(range(start, end + 1, step))
    if weekday and 7 in values:
        values.discard(7)
        values.add(0)
    if not values:
        raise CronSyntaxError('empty field')
    return frozenset(values), text != '*'


def parse_spec(line: str) -> tuple[CronSpec, str]:
    if line.startswith('@'):
        macro, _, command = line.partition(' ')
        if macro not in MACROS or not command.strip():
            raise CronSyntaxError(f'bad macro {macro!r}')
        fields = MACROS[macro].split()
    else:
        parts = line.split(None, 5)
        if len(parts) != 6:
            raise CronSyntaxError('expected five fields and a command')
        fields = parts[:5]
        command = parts[5]
    minutes, _ = parse_field(fields[0], 0, 59)
    hours, _ = parse_field(fields[1], 0, 23)
    days, dom_restricted = parse_field(fields[2], 1, 31)
    months, _ = parse_field(fields[3], 1, 12, MONTHS)
    weekdays, dow_restricted = parse_field(fields[4], 0, 7, WEEKDAYS, weekday=True)
    spec = CronSpec(minutes, hours, days, months, weekdays, dom_restricted, dow_restricted)
    return spec, command


def parse_crontab(text: str) -> LintResult:
    result = LintResult()
    for line_no, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith('#') or ENV_RE.match(line):
            continue
        try:
            spec, command = parse_spec(line)
        except CronSyntaxError as exc:
            result.entries.append(CronEntry(line_no, '', None, str(exc)))
            result.issues.append(Issue(line_no, str(exc)))
            continue
        result.entries.append(CronEntry(line_no, command, spec, None))
    return result


def find_overlaps(result: LintResult, start: datetime, window: int) -> LintResult:
    entries = [entry for entry in result.entries if entry.spec is not None]
    seen = set()
    for offset in range(max(0, window)):
        moment = start + timedelta(minutes=offset)
        hits = [entry for entry in entries if entry.spec.matches(moment)]
        for i, first in enumerate(hits):
            for second in hits[i + 1:]:
                key = (first.line_no, second.line_no)
                if key in seen:
                    continue
                seen.add(key)
                result.overlaps.append(Overlap(first.line_no, second.line_no, moment))
    return result
