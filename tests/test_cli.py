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
        self.assertEqual(result.returncode == 0, ok, result.stdout + result.stderr)
        self.assertNotIn('Traceback', result.stderr)
        return result

    def test_lifecycle_and_report(self) -> None:
        self.call('add', ok=False)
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

        self.call('update', '-id', tx_id, '-amount', '150')
        self.call('budget', 'set', '-month', '2024-01', '-amount', '120')
        self.assertIn('120원', self.call('budget', 'get', '-month', '2024-01').stdout)
        self.assertIn('2024-01', self.call('budget', 'list').stdout)

        summary = self.call('summary', '-month', '2024-01').stdout
        self.assertIn('잔액: 150원', summary)
        self.assertIn('경고: 예산 초과', summary)
        self.assertIn('food', summary)

        self.call('category', 'remove', 'food', ok=False)
        self.call('delete', '-id', tx_id)
        self.call('category', 'remove', 'food')
        self.call('delete', '-id', tx_id, ok=False)
        self.assertIn('데이터 없음', self.call('summary', '-month', '2023-01').stdout)

    def test_import_atomic_and_export(self) -> None:
        self.call('category', 'add', 'food')
        self.call('add', input='2024-01-01\nexpense\nfood\n10\nmemo\none,two\n')
        before = (self.data / 'transactions.jsonl').read_bytes()

        source = Path(self.tmp.name) / 'input.csv'
        source.write_text(
            'date,type,category,amount,memo,tags\n'
            '2024-01-02,expense,food,2,x,a\n'
            '2024-01-03,expense,food,0,x,a\n',
            encoding='utf-8',
        )
        self.call('import', '-from', str(source), ok=False)
        self.assertEqual(before, (self.data / 'transactions.jsonl').read_bytes())

        self.call('update', '-id', 'missing', '-amount', '5', ok=False)
        self.assertEqual(before, (self.data / 'transactions.jsonl').read_bytes())

        self.call('export', '-out', str(self.data / 'transactions.jsonl'), '-month', '2024-01', ok=False)
        self.assertEqual(before, (self.data / 'transactions.jsonl').read_bytes())

        nested_out = Path(self.tmp.name) / 'nested' / 'out.csv'
        self.call('export', '-out', str(nested_out), '-month', '2024-01')
        with nested_out.open(encoding='utf-8', newline='') as f:
            self.assertEqual(next(csv.DictReader(f))['tags'], 'one,two')

        self.call('import', '-from', str(nested_out))
        listed = self.call('list').stdout.splitlines()
        self.assertEqual(len(listed), 4)  # header + separator + 2 rows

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
        self.call('category', 'remove', 'rent', ok=False)

        # Leap-year February clamps day=31 to 2024-02-29.
        first_apply = self.call('recurring', 'apply', '-month', '2024-02').stdout
        self.assertIn('created=2, skipped=0', first_apply)
        second_apply = self.call('recurring', 'apply', '-month', '2024-02').stdout
        self.assertIn('created=0, skipped=2', second_apply)

        listed = self.call('list').stdout.splitlines()
        self.assertEqual(len(listed), 4)
        self.assertEqual(len({display_width(line) for line in listed}), 1)
        self.assertIn('2024-02-29', '\n'.join(listed))

        # Backup creates timestamped zip with all 4 JSONL store files.
        backup_dir = Path(self.tmp.name) / 'custom_backups'
        b1 = self.call('backup', '-out-dir', str(backup_dir)).stdout
        b2 = self.call('backup', '-out-dir', str(backup_dir)).stdout
        self.assertIn('[백업 완료]', b1)
        self.assertIn('[백업 완료]', b2)
        archives = sorted(backup_dir.glob('backup-*.zip'))
        self.assertEqual(len(archives), 2)
        with zipfile.ZipFile(archives[0]) as zf:
            self.assertEqual(
                set(zf.namelist()),
                {'transactions.jsonl', 'categories.jsonl', 'budgets.jsonl', 'recurring.jsonl'},
            )

        self.call('recurring', 'remove', '-id', rule_id)
        self.call('recurring', 'remove', '-id', rule_id, ok=False)

    def test_invalid_input_options_and_help(self) -> None:
        self.call('category', 'add', 'food')
        self.call('add', input='2024-02-30\nexpense\nfood\n10\n\n\n', ok=False)
        self.call('search', '-from', '2024-02-01', '-to', '2024-01-01', ok=False)
        self.call('export', '-out', 'unused.csv', ok=False)
        self.call('budget', 'get', '-month', '2024-99', ok=False)

        # -data-dir after subcommand works identically.
        after_sub = self.call('category', 'list', '-data-dir', str(self.data), include_data_dir=False)
        self.assertIn('- food', after_sub.stdout)

        # Timing decorator logs only to stderr when BUDGET_TIMING=1.
        timed_res = self.call('category', 'list', extra_env={'BUDGET_TIMING': '1'})
        self.assertIn('- food', timed_res.stdout)
        self.assertNotIn('[시간]', timed_res.stdout)
        self.assertIn('[시간]', timed_res.stderr)

        for command in (
            'add', 'list', 'search', 'summary', 'update', 'delete',
            'category', 'budget', 'import', 'export', 'backup', 'recurring',
        ):
            self.assertIn('usage:', self.call(command, '-help').stdout)


if __name__ == '__main__':
    unittest.main()
