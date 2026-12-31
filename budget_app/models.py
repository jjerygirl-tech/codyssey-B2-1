from collections.abc import Mapping
from dataclasses import asdict, dataclass, field
from datetime import date
import re
from typing import Any
from uuid import uuid4


def valid_date(value: str) -> str:
    cleaned = str(value).strip()
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', cleaned):
        raise ValueError('날짜는 YYYY-MM-DD 형식이어야 합니다')
    date.fromisoformat(cleaned)
    return cleaned


def valid_month(value: str) -> str:
    cleaned = str(value).strip()
    if not re.fullmatch(r'\d{4}-\d{2}', cleaned):
        raise ValueError('월은 YYYY-MM 형식이어야 합니다')
    date.fromisoformat(cleaned + '-01')
    return cleaned


def positive(value: str | int) -> int:
    cleaned = str(value).strip()
    if not re.fullmatch(r'[0-9]+', cleaned) or int(cleaned) <= 0:
        raise ValueError('금액은 양수 정수여야 합니다')
    return int(cleaned)


def valid_day(value: str | int) -> int:
    cleaned = str(value).strip()
    if not re.fullmatch(r'[0-9]+', cleaned) or not (1 <= int(cleaned) <= 31):
        raise ValueError('반복 일자는 1에서 31 사이의 정수여야 합니다')
    return int(cleaned)


def parse_tags(raw: Any) -> list[str]:
    if raw is None:
        return []
    if isinstance(raw, str):
        return [part.strip() for part in raw.split(',') if part.strip()]
    if not isinstance(raw, list) or any(not isinstance(tag, str) or not tag.strip() or ',' in tag for tag in raw):
        raise ValueError('태그 형식이 잘못되었습니다')
    return [tag.strip() for tag in raw]


def valid_kind(value: Any) -> str:
    kind = str(value).strip()
    if kind not in ('income', 'expense'):
        raise ValueError('type은 income 또는 expense여야 합니다')
    return kind


@dataclass
class Transaction:
    id: str
    date: str
    type: str
    category: str
    amount: int
    memo: str
    tags: list[str]

    @classmethod
    def create(cls, fields: Mapping[str, Any], categories: set[str], id: str | None = None) -> 'Transaction':
        category = str(fields['category']).strip()
        if category not in categories:
            raise ValueError('등록되지 않은 카테고리입니다. category add로 먼저 등록하세요')
        return cls(
            id=id or uuid4().hex,
            date=valid_date(str(fields['date'])),
            type=valid_kind(fields['type']),
            category=category,
            amount=positive(fields['amount']),
            memo=str(fields.get('memo', '')).strip(),
            tags=parse_tags(fields.get('tags', '')),
        )

    def row(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class RecurringRule:
    id: str
    day: int
    type: str
    category: str
    amount: int
    memo: str
    tags: list[str]
    applied_months: list[str] = field(default_factory=list)

    @classmethod
    def create(cls, fields: Mapping[str, Any], categories: set[str], id: str | None = None) -> 'RecurringRule':
        category = str(fields['category']).strip()
        if category not in categories:
            raise ValueError('등록되지 않은 카테고리입니다. category add로 먼저 등록하세요')
        raw_months = fields.get('applied_months', [])
        if not isinstance(raw_months, list):
            raise ValueError('applied_months 형식이 잘못되었습니다')
        months = [valid_month(str(month)) for month in raw_months]
        return cls(
            id=id or uuid4().hex,
            day=valid_day(fields['day']),
            type=valid_kind(fields['type']),
            category=category,
            amount=positive(fields['amount']),
            memo=str(fields.get('memo', '')).strip(),
            tags=parse_tags(fields.get('tags', '')),
            applied_months=months,
        )

    def row(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ImportResult:
    imported: int
    skipped: int
    errors: list[str] = field(default_factory=list)
