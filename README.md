# cronlint-cli

Crontab linter for invalid fields and schedules that collide inside a lookahead window.

## Quick start

python -m cronlint.cli crontab.txt --window 60

After `pip install .` the console command is:

cronlint crontab.txt --window 60

## Flags

| flag | default | notes |
| --- | --- | --- |
| `--window N` | `60` | lookahead minutes; `0` checks only the start minute |
| `--start ISO` | current UTC minute | fixed start for repeatable runs |
| `--json` | off | machine-readable issues and overlaps |

Exit codes: `0` clean, `1` findings, `2` usage or read error.

## What it checks

- five fields per active line, plus `@hourly`, `@daily`, `@weekly`, `@monthly`, `@yearly`
- numeric bounds, list items, ranges, and step values
- day-of-month and day-of-week OR semantics when both are restricted
- pairs of schedules that fire in the same minute inside the window

Comments and `NAME=value` environment lines are skipped.

## Sample input

```cron
# deploy checks
*/10 * * * * /opt/bin/ping
5,10 * * * * /opt/bin/report
61 * * * * /opt/bin/bad
```

## Sample output

```text
crontab.txt:3: value 61 outside 0-59
crontab.txt:1/2: overlap at 2026-01-01T00:10:00+00:00
```

## Limits

This is a static linter. It does not run commands, resolve `%` escapes, or read
system cron spool directories.

## Checks

python -m unittest discover -s tests -v
