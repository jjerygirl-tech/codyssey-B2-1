import calendar
from collections import Counter
from collections.abc import Iterator, Mapping
from contextlib import closing
import csv
from datetime import datetime
import heapq
import json
import os
from pathlib import Path
import sqlite3
import tempfile
from typing import Any
import zipfile
from .decorators import timed
from .formatter import TRANSACTION_HEADERS, display_width, format_table, transaction_cells
from .models import ImportResult, RecurringRule, Transaction, valid_date, valid_month
from .storage import Repository


class Service:
    def __init__(self, directory: Path) -> None:
        self.repo = Repository(directory)

    def categories(self) -> set[str]:
        return {str(row['name']) for row in self.repo.read('categories')}

    def transactions(self) -> Iterator[Transaction]:
        for row in self.repo.read('transactions'):
            yield Transaction(**row)

    def recurring_rules(self) -> Iterator[RecurringRule]:
        for row in self.repo.read('recurring'):
            yield RecurringRule(**row)

    def budgets(self) -> dict[str, int]:
        return {str(row['month']): int(row['amount']) for row in self.repo.read('budgets')}

    def set_budget(self, month: str, amount: int) -> str:
        normalized = valid_month(month)
        rows = [row for row in self.repo.read('budgets') if row['month'] != normalized]
        self.repo.write('budgets', iter(rows + [{'month': normalized, 'amount': amount}]))
        return normalized

    def save_transaction(self, fields: Mapping[str, Any]) -> str:
        tx = Transaction.create(fields, self.categories())
        self.repo.write(
            'transactions',
            (row for rows in (self.repo.read('transactions'), iter([tx.row()])) for row in rows),
        )
        return tx.id

    def change(self, id: str, changes: Mapping[str, Any] | None) -> None:
        found = False
        categories = self.categories()

        def rows() -> Iterator[dict[str, Any]]:
            nonlocal found
            for row in self.repo.read('transactions'):
                if row['id'] == id:
                    found = True
                    if changes is not None:
                        yield Transaction.create({**row, **changes}, categories, id=id).row()
                else:
                    yield row
            if not found:
                raise ValueError('없는 데이터입니다')

        self.repo.write('transactions', rows())

    def category(self, action: str, name: str) -> None:
        name = name.strip()
        if not name:
            raise ValueError('카테고리 이름을 입력하세요')
        categories = self.categories()
        if action == 'add':
            if name in categories:
                raise ValueError('이미 등록된 카테고리입니다')
            categories.add(name)
        else:
            if name not in categories:
                raise ValueError('없는 카테고리입니다')
            if any(tx.category == name for tx in self.transactions()):
                raise ValueError('거래에서 사용하는 카테고리입니다')
            if any(rule.category == name for rule in self.recurring_rules()):
                raise ValueError('반복 내역에서 사용하는 카테고리입니다')
            categories.remove(name)
        self.repo.write('categories', ({'name': item} for item in sorted(categories)))

    def filtered(
        self,
        start: str | None = None,
        end: str | None = None,
        category: str | None = None,
        kind: str | None = None,
        query: str | None = None,
        tag: str | None = None,
        month: str | None = None,
    ) -> Iterator[Transaction]:
        if start:
            start = valid_date(start)
        if end:
            end = valid_date(end)
        if start and end and start > end:
            raise ValueError('시작일이 종료일보다 늦습니다')
        if month:
            month = valid_month(month)
        if kind and kind not in ('income', 'expense'):
            raise ValueError('type은 income 또는 expense여야 합니다')
        for tx in self.transactions():
            if (
                (not start or tx.date >= start)
                and (not end or tx.date <= end)
                and (not month or tx.date.startswith(month + '-'))
                and (not category or tx.category == category)
                and (not kind or tx.type == kind)
                and (not query or query in tx.memo)
                and (not tag or tag in tx.tags)
            ):
                yield tx

    def latest(self, limit: int) -> list[Transaction]:
        return [
            item[2]
            for item in heapq.nlargest(limit, ((tx.date, index, tx) for index, tx in enumerate(self.transactions())))
        ]

    def sorted_filtered(self, **filters: str | None) -> Iterator[Transaction]:
        # SQLite sorts on disk, keeping Python memory bounded even for an unrestricted search.
        with tempfile.TemporaryDirectory() as tmp:
            with closing(sqlite3.connect(str(Path(tmp) / 'sort.db'))) as db:
                db.execute('CREATE TABLE result (day TEXT, seq INTEGER, payload TEXT)')
                db.executemany(
                    'INSERT INTO result VALUES (?, ?, ?)',
                    (
                        (tx.date, index, json.dumps(tx.row(), ensure_ascii=False))
                        for index, tx in enumerate(self.filtered(**filters))
                    ),
                )
                for (payload,) in db.execute('SELECT payload FROM result ORDER BY day DESC, seq DESC'):
                    yield Transaction(**json.loads(payload))

    def sorted_filtered_with_widths(self, **filters: str | None) -> tuple[list[int], int, Iterator[Transaction]]:
        widths = [display_width(header) for header in TRANSACTION_HEADERS]
        tmp = tempfile.TemporaryDirectory()
        db = sqlite3.connect(str(Path(tmp.name) / 'sort.db'))
        count = 0
        try:
            db.execute('CREATE TABLE result (day TEXT, seq INTEGER, payload TEXT)')

            def items() -> Iterator[tuple[str, int, str]]:
                nonlocal count
                for index, tx in enumerate(self.filtered(**filters)):
                    count += 1
                    for col, cell in enumerate(transaction_cells(tx)):
                        widths[col] = max(widths[col], display_width(cell))
                    yield (tx.date, index, json.dumps(tx.row(), ensure_ascii=False))

            db.executemany('INSERT INTO result VALUES (?, ?, ?)', items())
        except Exception:
            db.close()
            tmp.cleanup()
            raise

        def rows() -> Iterator[Transaction]:
            try:
                for (payload,) in db.execute('SELECT payload FROM result ORDER BY day DESC, seq DESC'):
                    yield Transaction(**json.loads(payload))
            finally:
                db.close()
                tmp.cleanup()

        return widths, count, rows()

    def summary(self, month: str, top: int) -> None:
        normalized = valid_month(month)
        income = expense = count = 0
        expenses: Counter[str] = Counter()
        for tx in self.filtered(month=normalized):
            count += 1
            if tx.type == 'income':
                income += tx.amount
            else:
                expense += tx.amount
                expenses[tx.category] += tx.amount
        if not count:
            print('데이터 없음')
        print(f'총 수입: {income}원\n총 지출: {expense}원\n잔액: {income - expense}원')
        budgets = self.budgets()
        if normalized in budgets:
            budget = budgets[normalized]
            print(f'예산: {budget}원 (사용률 {expense / budget * 100:.1f}%)')
            if expense > budget:
                print('경고: 예산 초과')
        else:
            print('예산: 미설정')
        print(f'지출 TOP {top}')
        top_rows = [[str(rank), name, f'{amount:,}원'] for rank, (name, amount) in enumerate(expenses.most_common(top), 1)]
        if top_rows:
            for line in format_table(('RANK', 'CATEGORY', 'AMOUNT'), top_rows, right_align={0, 2}):
                print(line)
        else:
            print('지출 내역 없음')

    @timed
    def import_csv(self, source: Path, strict: bool = False) -> ImportResult:
        categories = self.categories()
        imported = 0
        skipped = 0
        error_messages: list[str] = []

        def rows() -> Iterator[dict[str, Any]]:
            nonlocal imported, skipped
            yield from self.repo.read('transactions')
            with source.open(encoding='utf-8-sig', newline='') as stream:
                reader = csv.DictReader(stream)
                if not reader.fieldnames or not {'date', 'type', 'category', 'amount'}.issubset(reader.fieldnames):
                    raise ValueError('CSV 필수 헤더 date,type,category,amount를 확인하세요')
                for number, row in enumerate(reader, 2):
                    try:
                        if None in row or any(row.get(key) is None for key in ('date', 'type', 'category', 'amount')):
                            raise ValueError('열 수가 다릅니다')
                        yield Transaction.create(row, categories).row()
                        imported += 1
                    except (ValueError, KeyError, TypeError) as exc:
                        message = f'CSV {number}행: {exc}'
                        if strict:
                            raise ValueError(message) from exc
                        skipped += 1
                        error_messages.append(message)

        self.repo.write('transactions', rows())
        return ImportResult(imported=imported, skipped=skipped, errors=error_messages)

    def add_recurring(self, fields: Mapping[str, Any]) -> str:
        rule = RecurringRule.create(fields, self.categories())
        self.repo.write(
            'recurring',
            (row for rows in (self.repo.read('recurring'), iter([rule.row()])) for row in rows),
        )
        return rule.id

    def remove_recurring(self, id: str) -> None:
        found = False

        def rows() -> Iterator[dict[str, Any]]:
            nonlocal found
            for row in self.repo.read('recurring'):
                if row['id'] == id:
                    found = True
                else:
                    yield row
            if not found:
                raise ValueError('없는 반복 내역입니다')

        self.repo.write('recurring', rows())

    def apply_recurring(self, month: str) -> tuple[int, int]:
        normalized = valid_month(month)
        year_str, month_str = normalized.split('-')
        year, month_num = int(year_str), int(month_str)
        last_day = calendar.monthrange(year, month_num)[1]
        categories = self.categories()
        rules = list(self.recurring_rules())
        new_transactions: list[dict[str, Any]] = []
        updated_rules: list[dict[str, Any]] = []
        created = 0
        skipped = 0
        for rule in rules:
            if normalized in rule.applied_months:
                skipped += 1
                updated_rules.append(rule.row())
                continue
            target_day = min(rule.day, last_day)
            tx = Transaction.create(
                {
                    'date': f'{normalized}-{target_day:02d}',
                    'type': rule.type,
                    'category': rule.category,
                    'amount': rule.amount,
                    'memo': rule.memo,
                    'tags': rule.tags,
                },
                categories,
            )
            new_transactions.append(tx.row())
            rule.applied_months.append(normalized)
            updated_rules.append(rule.row())
            created += 1
        if new_transactions:
            self.repo.write(
                'transactions',
                (row for rows in (self.repo.read('transactions'), iter(new_transactions)) for row in rows),
            )
            self.repo.write('recurring', iter(updated_rules))
        return created, skipped

    @timed
    def backup(self, output_dir: Path | None = None) -> tuple[Path, int]:
        destination_dir = output_dir if output_dir is not None else (self.repo.directory / 'backups')
        destination_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime('%Y%m%d-%H%M%S')
        target = destination_dir / f'backup-{stamp}.zip'
        suffix = 1
        while target.exists():
            target = destination_dir / f'backup-{stamp}-{suffix}.zip'
            suffix += 1
        files = self.repo.store_paths()
        temporary: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(mode='wb', dir=destination_dir, suffix='.tmp', delete=False) as raw:
                temporary = Path(raw.name)
                with zipfile.ZipFile(raw, mode='w', compression=zipfile.ZIP_DEFLATED) as archive:
                    for path in files:
                        archive.write(path, arcname=path.name)
                raw.flush()
                os.fsync(raw.fileno())
            os.replace(temporary, target)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
        return target, len(files)
