import argparse
from collections.abc import Callable
import csv
from functools import wraps
import os
from pathlib import Path
import sys
import tempfile
import time
from typing import Any, NoReturn
from .formatter import (
    RECURRING_HEADERS,
    TRANSACTION_HEADERS,
    format_table,
    recurring_cells,
    stream_table,
    transaction_cells,
)
from .models import positive, valid_day, valid_month
from .service import Service


class ArgumentParser(argparse.ArgumentParser):
    def error(self, message: str) -> NoReturn:
        self.exit(2, f'[오류] {message}\n[힌트] -help로 사용법을 확인하세요.\n')


def errors(fn: Callable[..., int]) -> Callable[..., int]:
    @wraps(fn)
    def wrapped(*args: Any, **kwargs: Any) -> int:
        try:
            return fn(*args, **kwargs)
        except (ValueError, OSError, EOFError, KeyboardInterrupt, KeyError, TypeError, csv.Error) as exc:
            print(
                f'[오류] {exc or "입력이 중단되었습니다"}\n[힌트] 입력값, 파일 형식과 접근 권한을 확인하세요.',
                file=sys.stderr,
            )
            return 1

    return wrapped


def timed(fn: Callable[..., int]) -> Callable[..., int]:
    @wraps(fn)
    def wrapped(*args: Any, **kwargs: Any) -> int:
        started = time.perf_counter()
        result = fn(*args, **kwargs)
        if os.environ.get('BUDGET_TIMING') == '1':
            elapsed_ms = (time.perf_counter() - started) * 1000
            print(f'[시간] {elapsed_ms:.1f}ms', file=sys.stderr)
        return result

    return wrapped


def parser() -> argparse.ArgumentParser:
    def make_parser(*args: Any, **kwargs: Any) -> ArgumentParser:
        kwargs['add_help'] = False
        p = ArgumentParser(*args, **kwargs)
        p.add_argument('-help', '--help', action='help', help='도움말')
        return p

    p = make_parser(description='용돈 기입장', allow_abbrev=False)
    p.add_argument('-data-dir', '--data-dir', default='data')
    sub = p.add_subparsers(dest='command', required=True, parser_class=ArgumentParser)

    def option(q: argparse.ArgumentParser, name: str, **kwargs: Any) -> None:
        q.add_argument('-' + name, '--' + name, **kwargs)

    def command(name: str) -> argparse.ArgumentParser:
        q = sub.add_parser(name, add_help=False, allow_abbrev=False)
        q.add_argument('-help', '--help', action='help')
        option(q, 'data-dir', default=argparse.SUPPRESS)
        return q

    command('add')

    q = command('list')
    option(q, 'limit', type=positive, default=20)

    q = command('search')
    for name in ('from', 'to', 'category', 'type', 'q', 'tag'):
        option(q, name)

    q = command('summary')
    option(q, 'month', required=True)
    option(q, 'top', type=positive, default=3)

    q = command('update')
    option(q, 'id', required=True)
    for name in ('date', 'type', 'category', 'amount', 'memo', 'tags'):
        option(q, name)

    q = command('delete')
    option(q, 'id', required=True)

    q = command('category')
    q.add_argument('action', choices=['add', 'list', 'remove'])
    q.add_argument('name', nargs='?')

    q = command('budget')
    q.add_argument('action', choices=['set', 'list', 'get'])
    option(q, 'month')
    option(q, 'amount', type=positive)

    q = command('import')
    option(q, 'from', required=True)

    q = command('export')
    option(q, 'out', required=True)
    for name in ('month', 'from', 'to'):
        option(q, name)

    q = command('backup')
    option(q, 'out-dir')

    q = command('recurring')
    q.add_argument('action', choices=['add', 'list', 'remove', 'apply'])
    option(q, 'id')
    option(q, 'day', type=valid_day)
    option(q, 'type')
    option(q, 'category')
    option(q, 'amount', type=positive)
    option(q, 'memo')
    option(q, 'tags')
    option(q, 'month')

    return p


@errors
@timed
def main() -> int:
    args: dict[str, Any] = vars(parser().parse_args())
    service = Service(Path(args['data_dir']))
    cmd: str = args['command']

    if cmd == 'add':
        if not service.categories():
            raise ValueError('등록된 카테고리가 없습니다. category add로 먼저 등록하세요')
        fields = {
            key: input(prompt)
            for key, prompt in [
                ('date', '날짜(YYYY-MM-DD): '),
                ('type', '타입(income/expense): '),
                ('category', '카테고리: '),
                ('amount', '금액(양수): '),
                ('memo', '메모(선택): '),
                ('tags', '태그(쉼표 구분): '),
            ]
        }
        print(f'[저장 완료] id={service.save_transaction(fields)}')

    elif cmd == 'list':
        rows = [transaction_cells(tx) for tx in service.latest(args['limit'])]
        if not rows:
            print('데이터 없음')
        else:
            for line in format_table(TRANSACTION_HEADERS, rows, right_align={4}):
                print(line)

    elif cmd == 'search':
        widths, count, stream = service.sorted_filtered_with_widths(
            start=args['from'],
            end=args['to'],
            category=args['category'],
            kind=args['type'],
            query=args['q'],
            tag=args['tag'],
        )
        if count == 0:
            # Consume/close the empty stream cleanly.
            for _ in stream:
                pass
            print('검색 결과 없음')
        else:
            for line in stream_table(TRANSACTION_HEADERS, (transaction_cells(tx) for tx in stream), widths, right_align={4}):
                print(line)

    elif cmd == 'summary':
        service.summary(args['month'], args['top'])

    elif cmd == 'category':
        if args['action'] == 'list':
            categories = sorted(service.categories())
            if not categories:
                print('등록된 카테고리 없음')
            else:
                for name in categories:
                    print('- ' + name)
        else:
            name = args['name'] if args['name'] is not None else input('카테고리명: ')
            service.category(args['action'], name)
            print('[완료] ' + name.strip())

    elif cmd == 'budget':
        action = args['action']
        if action == 'set':
            if not args['month'] or args['amount'] is None:
                raise ValueError('budget set에는 -month와 -amount가 필요합니다')
            month = service.set_budget(args['month'], args['amount'])
            print(f'[저장 완료] {month} 예산 {args["amount"]}원')
        elif action == 'list':
            budgets = service.budgets()
            if not budgets:
                print('등록된 예산 없음')
            else:
                rows = [[month, f'{amount:,}원'] for month, amount in sorted(budgets.items())]
                for line in format_table(('MONTH', 'BUDGET'), rows, right_align={1}):
                    print(line)
        else:
            if not args['month']:
                raise ValueError('budget get에는 -month가 필요합니다')
            budgets = service.budgets()
            month = valid_month(args['month'])
            if month not in budgets:
                print('해당 월 예산 없음')
            else:
                print(f'{month} 예산: {budgets[month]:,}원')

    elif cmd in ('update', 'delete'):
        changes = (
            {k: args[k] for k in ('date', 'type', 'category', 'amount', 'memo', 'tags') if args.get(k) is not None}
            if cmd == 'update'
            else None
        )
        if changes == {}:
            raise ValueError('수정할 필드를 지정하세요')
        service.change(args['id'], changes)
        print('[완료] ' + args['id'])

    elif cmd == 'import':
        print(f'[완료] imported={service.import_csv(Path(args["from"]))}')

    elif cmd == 'export':
        if not args['month'] and not (args['from'] and args['to']):
            raise ValueError('month 또는 from과 to를 지정하세요')
        target = Path(args['out'])
        protected = {path.resolve() for path in service.repo.store_paths()}
        if target.resolve() in protected:
            raise ValueError('저장 파일을 내보내기 대상으로 사용할 수 없습니다')
        target.parent.mkdir(parents=True, exist_ok=True)
        temp: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode='w',
                encoding='utf-8',
                newline='',
                dir=target.parent,
                delete=False,
            ) as stream:
                temp = Path(stream.name)
                writer = csv.DictWriter(stream, fieldnames=['date', 'type', 'category', 'amount', 'memo', 'tags'])
                writer.writeheader()
                count = 0
                for tx in service.sorted_filtered(month=args['month'], start=args['from'], end=args['to']):
                    row = tx.row()
                    del row['id']
                    row['tags'] = ','.join(row['tags'])
                    writer.writerow(row)
                    count += 1
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temp, target)
        finally:
            if temp is not None:
                temp.unlink(missing_ok=True)
        print(f'[완료] {target} ({count} records)')

    elif cmd == 'backup':
        out_dir = Path(args['out_dir']) if args['out_dir'] else None
        archive_path, file_count = service.backup(out_dir)
        print(f'[백업 완료] {archive_path} ({file_count} files)')

    elif cmd == 'recurring':
        action = args['action']
        if action == 'add':
            if not service.categories():
                raise ValueError('등록된 카테고리가 없습니다. category add로 먼저 등록하세요')
            if all(args.get(k) is not None for k in ('day', 'type', 'category', 'amount')):
                fields = {
                    'day': args['day'],
                    'type': args['type'],
                    'category': args['category'],
                    'amount': args['amount'],
                    'memo': args.get('memo') or '',
                    'tags': args.get('tags') or '',
                }
            else:
                fields = {
                    key: input(prompt)
                    for key, prompt in [
                        ('day', '반복 일자(1~31): '),
                        ('type', '타입(income/expense): '),
                        ('category', '카테고리: '),
                        ('amount', '금액(양수): '),
                        ('memo', '메모(선택): '),
                        ('tags', '태그(쉼표 구분): '),
                    ]
                }
            print(f'[저장 완료] recurring_id={service.add_recurring(fields)}')
        elif action == 'list':
            rows = [recurring_cells(rule) for rule in service.recurring_rules()]
            if not rows:
                print('등록된 반복 내역 없음')
            else:
                for line in format_table(RECURRING_HEADERS, rows, right_align={1, 4}):
                    print(line)
        elif action == 'remove':
            if not args['id']:
                raise ValueError('recurring remove에는 -id가 필요합니다')
            service.remove_recurring(args['id'])
            print('[완료] ' + args['id'])
        else:
            if not args['month']:
                raise ValueError('recurring apply에는 -month가 필요합니다')
            created, skipped = service.apply_recurring(args['month'])
            print(f'[완료] {args["month"].strip()} 반복 내역 적용: created={created}, skipped={skipped}')

    return 0


if __name__ == '__main__':
    sys.exit(main())
