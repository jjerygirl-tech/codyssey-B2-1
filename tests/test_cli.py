import csv
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
BOOT = "import runpy,sys;sys.path.insert(0,sys.argv.pop(1));runpy.run_module('budget_app',run_name='__main__')"
sys.path.insert(0, str(ROOT))

from budget_app.formatter import display_width  # noqa: E402


class CliTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.data = Path(self.tmp.name) / 'data'

    def call(
        self,
        *args: str,
        input: str | None = None,
        ok: bool = True,
        expected_code: int | None = None,
        extra_env: dict[str, str] | None = None,
        include_data_dir: bool = True,
    ) -> subprocess.CompletedProcess[str]:
        env = {**os.environ, 'PYTHONIOENCODING': 'utf-8', **(extra_env or {})}
        prefix = ['-data-dir', str(self.data)] if include_data_dir else []
        result = subprocess.run(
            [sys.executable, '-c', BOOT, str(ROOT), *prefix, *args],
            input=input,
            capture_output=True,
            text=True,
            encoding='utf-8',
            env=env,
        )
        if expected_code is not None:
            self.assertEqual(result.returncode, expected_code, result.stdout + result.stderr)
        else:
            self.assertEqual(result.returncode == 0, ok, result.stdout + result.stderr)
        self.assertNotIn('Traceback', result.stderr)
        return result

    def test_persistence_across_restart(self) -> None:
        # Process 1..4 write data and exit.
        self.call('category', 'add', 'food')
        added = self.call('add', input='2024-03-10\nexpense\nfood\n12000\n저녁 식사\n외식\n')
        tx_id = added.stdout.split('id=')[1].strip()
        self.call('budget', 'set', '-month', '2024-03', '-amount', '300000')
        rec = self.call('recurring', 'add', '-day', '1', '-type', 'expense', '-category', 'food', '-amount', '50000', '-memo', '식비')
        rec_id = rec.stdout.split('recurring_id=')[1].strip()

        # Brand-new CLI processes read back the exact persisted state from JSONL files.
        listed = self.call('list').stdout
        self.assertIn(tx_id, listed)
        self.assertIn('저녁 식사', listed)
        self.assertIn('300,000원', self.call('budget', 'get', '-month', '2024-03').stdout)
        self.assertIn('- food', self.call('category', 'list').stdout)
        self.assertIn(rec_id, self.call('recurring', 'list').stdout)

    def test_lifecycle_and_report(self) -> None:
        self.call('add', expected_code=1)
        self.call('category', 'add', 'food')
        self.call('category', 'add', 'salary')
        a = self.call('add', input=' 2024-01-10 \n expense \n food \n 100 \n 점심 식사 \n meal, home \n')
        tx_id = a.stdout.split('id=')[1].strip()
        self.call('add', input='2024-01-11\nincome\nsalary\n300\njob\n\n')

        listed = self.call('list', '-limit', '1').stdout.splitlines()
        self.assertEqual(len(listed), 3)
        self.assertIn('job', listed[2])
        self.assertEqual(display_width(listed[0]), display_width(listed[1]))
        self.assertEqual(display_width(listed[1]), display_width(listed[2]))

        searched = self.call('search', '-tag', 'meal', '-q', '점심').stdout.splitlines()
        self.assertEqual(len(searched), 3)
        self.assertIn(tx_id, searched[2])
        self.assertEqual(display_width(searched[0]), display_width(searched[2]))

        # Summary before setting budget shows explicit unset message.
        before_budget = self.call('summary', '-month', '2024-01').stdout
        self.assertIn('예산: 미설정', before_budget)

        self.call('update', '-id', tx_id, '-amount', '150')
        self.call('budget', 'set', '-month', '2024-01', '-amount', '120')
        self.assertIn('120원', self.call('budget', 'get', '-month', '2024-01').stdout)
        self.assertIn('2024-01', self.call('budget', 'list').stdout)

        summary = self.call('summary', '-month', '2024-01').stdout
        self.assertIn('잔액: 150원', summary)
        self.assertIn('경고: 예산 초과', summary)
        self.assertIn('food', summary)

        blocked = self.call('category', 'remove', 'food', expected_code=1)
        self.assertIn('거래에서 사용하는 카테고리입니다', blocked.stderr)

        self.call('delete', '-id', tx_id)
        self.call('category', 'remove', 'food')
        self.call('delete', '-id', tx_id, expected_code=1)

        empty_summary = self.call('summary', '-month', '2023-01').stdout
        self.assertIn('데이터 없음', empty_summary)
        self.assertIn('예산: 미설정', empty_summary)

    def test_import_partial_success_strict_rollback_and_export(self) -> None:
        self.call('category', 'add', 'food')
        self.call('add', input='2024-01-01\nexpense\nfood\n10\nmemo\none,two\n')
        before = (self.data / 'transactions.jsonl').read_bytes()

        mixed = Path(self.tmp.name) / 'mixed.csv'
        mixed.write_text(
            'date,type,category,amount,memo,tags\n'
            '2024-01-02,expense,food,200,정상행1,a\n'
            '2024-01-03,expense,food,0,오류금액,a\n'
            '2024-01-04,expense,unknown,500,미등록카테고리,b\n'
            '2024-01-05,expense,food,300,정상행2,c\n',
            encoding='utf-8',
        )

        # Strict mode rolls back everything and preserves original bytes.
        strict_res = self.call('import', '-from', str(mixed), '-strict', expected_code=1)
        self.assertIn('CSV 3행:', strict_res.stderr)
        self.assertEqual(before, (self.data / 'transactions.jsonl').read_bytes())

        # Update missing ID and overwrite protection preserve original bytes.
        self.call('update', '-id', 'missing', '-amount', '5', expected_code=1)
        self.assertEqual(before, (self.data / 'transactions.jsonl').read_bytes())
        self.call('export', '-out', str(self.data / 'transactions.jsonl'), '-month', '2024-01', expected_code=1)
        self.assertEqual(before, (self.data / 'transactions.jsonl').read_bytes())

        # Default import commits valid rows atomically and reports skipped rows with line numbers.
        partial_res = self.call('import', '-from', str(mixed), expected_code=0)
        self.assertIn('[완료] imported=2, skipped=2', partial_res.stdout)
        self.assertIn('CSV 3행:', partial_res.stdout)
        self.assertIn('CSV 4행:', partial_res.stdout)
        listed_after_partial = self.call('list').stdout.splitlines()
        self.assertEqual(len(listed_after_partial), 5)  # header + separator + 3 valid rows

        nested_out = Path(self.tmp.name) / 'nested' / 'out.csv'
        self.call('export', '-out', str(nested_out), '-month', '2024-01')
        with nested_out.open(encoding='utf-8', newline='') as f:
            exported = list(csv.DictReader(f))
            self.assertEqual(len(exported), 3)
            self.assertEqual(exported[-1]['tags'], 'one,two')

        reimported = self.call('import', '-from', str(nested_out))
        self.assertIn('[완료] imported=3, skipped=0', reimported.stdout)

    def test_bonus_backup_recurring_and_table_alignment(self) -> None:
        self.call('category', 'add', 'rent')
        self.call('category', 'add', 'salary')

        r1 = self.call(
            'recurring', 'add',
            '-day', '31', '-type', 'expense', '-category', 'rent', '-amount', '500000', '-memo', '월세', '-tags', '고정,주거',
        )
        rule_id = r1.stdout.split('recurring_id=')[1].strip()
        self.call('recurring', 'add', input='25\nincome\nsalary\n3000000\n월급\n정기\n')

        rec_lines = self.call('recurring', 'list').stdout.splitlines()
        self.assertEqual(len(rec_lines), 4)
        self.assertEqual(len({display_width(line) for line in rec_lines}), 1)

        # Category used by recurring rule cannot be removed.
        blocked = self.call('category', 'remove', 'rent', expected_code=1)
        self.assertIn('반복 내역에서 사용하는 카테고리입니다', blocked.stderr)

        # Leap-year February clamps day=31 to 2024-02-29.
        first_apply = self.call('recurring', 'apply', '-month', '2024-02').stdout
        self.assertIn('created=2, skipped=0', first_apply)
        second_apply = self.call('recurring', 'apply', '-month', '2024-02').stdout
        self.assertIn('created=0, skipped=2', second_apply)

        listed = self.call('list').stdout.splitlines()
        self.assertEqual(len(listed), 4)
        self.assertEqual(len({display_width(line) for line in listed}), 1)
        self.assertIn('2024-02-29', '\n'.join(listed))

        # Backup creates timestamped zip with all 4 JSONL store files, and @timed logs Service.backup.
        backup_dir = Path(self.tmp.name) / 'custom_backups'
        b1 = self.call('backup', '-out-dir', str(backup_dir), extra_env={'BUDGET_TIMING': '1'})
        b2 = self.call('backup', '-out-dir', str(backup_dir))
        self.assertIn('[백업 완료]', b1.stdout)
        self.assertIn('Service.backup:', b1.stderr)
        self.assertIn('main:', b1.stderr)
        self.assertIn('[백업 완료]', b2.stdout)
        archives = sorted(backup_dir.glob('backup-*.zip'))
        self.assertEqual(len(archives), 2)
        with zipfile.ZipFile(archives[0]) as zf:
            self.assertEqual(
                set(zf.namelist()),
                {'transactions.jsonl', 'categories.jsonl', 'budgets.jsonl', 'recurring.jsonl'},
            )

        self.call('recurring', 'remove', '-id', rule_id)
        self.call('recurring', 'remove', '-id', rule_id, expected_code=1)

    def test_invalid_input_exit_codes_options_and_help(self) -> None:
        self.call('category', 'add', 'food')
        # Exit code 1: domain/validation errors
        self.call('add', input='2024-02-30\nexpense\nfood\n10\n\n\n', expected_code=1)
        self.call('search', '-from', '2024-02-01', '-to', '2024-01-01', expected_code=1)
        self.call('export', '-out', 'unused.csv', expected_code=1)
        self.call('budget', 'get', '-month', '2024-99', expected_code=1)

        # Exit code 2: CLI syntax/argument parsing errors
        self.call('summary', expected_code=2)
        self.call('list', '-limit', 'abc', expected_code=2)

        # -data-dir after subcommand works identically.
        after_sub = self.call('category', 'list', '-data-dir', str(self.data), include_data_dir=False)
        self.assertIn('- food', after_sub.stdout)

        for command in (
            'add', 'list', 'search', 'summary', 'update', 'delete',
            'category', 'budget', 'import', 'export', 'backup', 'recurring',
        ):
            self.assertIn('usage:', self.call(command, '-help').stdout)


if __name__ == '__main__':
    unittest.main()
