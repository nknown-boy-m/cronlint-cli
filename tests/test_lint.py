import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timezone
from pathlib import Path

from cronlint.cli import main
from cronlint.lint import CronSyntaxError, find_overlaps, parse_crontab, parse_spec


class ParseSpecTest(unittest.TestCase):
    def test_named_fields(self):
        spec, command = parse_spec('0 9 * jan mon echo hi')
        self.assertIn(9, spec.hours)
        self.assertIn(1, spec.months)
        self.assertEqual(command, 'echo hi')

    def test_bad_minute(self):
        with self.assertRaises(CronSyntaxError):
            parse_spec('61 * * * * echo bad')

    def test_daily_macro(self):
        spec, command = parse_spec('@daily echo ok')
        self.assertEqual(spec.hours, frozenset({0}))
        self.assertEqual(command, 'echo ok')


class CrontabTest(unittest.TestCase):
    def test_skips_comments_and_env(self):
        result = parse_crontab('# note\nFOO=bar\n*/5 * * * * echo ok\n')
        self.assertEqual(len(result.entries), 1)
        self.assertTrue(result.ok)

    def test_reports_invalid_line(self):
        result = parse_crontab('0 0 0 * * echo bad\n')
        self.assertEqual(result.issues[0].line_no, 1)
        self.assertFalse(result.ok)


class OverlapTest(unittest.TestCase):
    def test_finds_first_overlap(self):
        start = datetime(2024, 1, 1, tzinfo=timezone.utc)
        result = parse_crontab('*/10 * * * * a\n5,10 * * * * b\n')
        find_overlaps(result, start, 20)
        self.assertEqual(len(result.overlaps), 1)
        self.assertEqual(result.overlaps[0].when.minute, 10)


class CliTest(unittest.TestCase):
    def test_json_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'crontab.txt'
            path.write_text('61 * * * * echo bad\n', encoding='utf-8')
            out = io.StringIO()
            with redirect_stdout(out):
                code = main([str(path), '--json'])
            payload = json.loads(out.getvalue())
            self.assertEqual(code, 1)
            self.assertEqual(payload['issues'][0]['line'], 1)
