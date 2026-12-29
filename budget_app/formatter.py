from collections.abc import Iterable, Iterator, Sequence
import unicodedata
from .models import RecurringRule, Transaction

TRANSACTION_HEADERS: tuple[str, ...] = ('ID', 'DATE', 'TYPE', 'CATEGORY', 'AMOUNT', 'MEMO', 'TAGS')
RECURRING_HEADERS: tuple[str, ...] = ('ID', 'DAY', 'TYPE', 'CATEGORY', 'AMOUNT', 'MEMO', 'TAGS')


def display_width(text: str) -> int:
    width = 0
    for ch in text:
        width += 2 if unicodedata.east_asian_width(ch) in ('F', 'W') else 1
    return width


def pad_cell(text: str, width: int, right: bool = False) -> str:
    padding = max(0, width - display_width(text))
    return (' ' * padding + text) if right else (text + ' ' * padding)


def format_row(cells: Sequence[str], widths: Sequence[int], right_align: set[int] | None = None) -> str:
    aligned = right_align or set()
    return ' | '.join(
        pad_cell(cell, width, right=(index in aligned))
        for index, (cell, width) in enumerate(zip(cells, widths))
    )


def format_separator(widths: Sequence[int]) -> str:
    return '-+-'.join('-' * width for width in widths)


def transaction_cells(tx: Transaction) -> list[str]:
    return [tx.id, tx.date, tx.type, tx.category, f'{tx.amount:,}', tx.memo, ', '.join(tx.tags)]


def recurring_cells(rule: RecurringRule) -> list[str]:
    return [rule.id, f'{rule.day:02d}일', rule.type, rule.category, f'{rule.amount:,}', rule.memo, ', '.join(rule.tags)]


def format_table(
    headers: Sequence[str],
    rows: Sequence[Sequence[str]],
    right_align: set[int] | None = None,
) -> list[str]:
    widths = [display_width(header) for header in headers]
    for row in rows:
        for index, cell in enumerate(row):
            widths[index] = max(widths[index], display_width(cell))
    lines = [format_row(headers, widths, right_align), format_separator(widths)]
    lines.extend(format_row(row, widths, right_align) for row in rows)
    return lines


def stream_table(
    headers: Sequence[str],
    rows: Iterable[Sequence[str]],
    widths: Sequence[int],
    right_align: set[int] | None = None,
) -> Iterator[str]:
    yield format_row(headers, widths, right_align)
    yield format_separator(widths)
    for row in rows:
        yield format_row(row, widths, right_align)
