from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from .lint import find_overlaps, parse_crontab


def _start(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
    except ValueError as exc:
        raise argparse.ArgumentTypeError(str(exc)) from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc).replace(second=0, microsecond=0)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog='cronlint', description='Lint crontab schedules.')
    parser.add_argument('path', help='crontab file')
    parser.add_argument('--window', type=int, default=60, help='lookahead minutes (default: 60)')
    parser.add_argument('--start', type=_start, help='UTC start time, ISO-8601')
    parser.add_argument('--json', action='store_true', help='emit JSON')
    return parser


def _payload(path: str, result) -> dict:
    return {
        'path': path,
        'issues': [{'line': issue.line_no, 'message': issue.message} for issue in result.issues],
        'overlaps': [
            {'lines': [item.first_line, item.second_line], 'at': item.when.isoformat()}
            for item in result.overlaps
        ],
    }


def _print_text(path: str, result) -> None:
    for issue in result.issues:
        print(f'{path}:{issue.line_no}: {issue.message}')
    for item in result.overlaps:
        print(f'{path}:{item.first_line}/{item.second_line}: overlap at {item.when.isoformat()}')


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        text = Path(args.path).read_text(encoding='utf-8')
    except OSError as exc:
        print(f'{args.path}: {exc}', file=sys.stderr)
        return 2
    start = args.start or datetime.now(timezone.utc).replace(second=0, microsecond=0)
    result = find_overlaps(parse_crontab(text), start, args.window)
    if args.json:
        print(json.dumps(_payload(args.path, result), indent=2))
    else:
        _print_text(args.path, result)
    return 0 if result.ok else 1
