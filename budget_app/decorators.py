from collections.abc import Callable
import csv
from functools import wraps
import os
import sys
import time
from typing import Any, ParamSpec, TypeVar

P = ParamSpec('P')
R = TypeVar('R')

HANDLED_ERRORS: tuple[type[BaseException], ...] = (
    ValueError,
    OSError,
    EOFError,
    KeyboardInterrupt,
    KeyError,
    TypeError,
    csv.Error,
)


def errors(fn: Callable[P, int]) -> Callable[P, int]:
    @wraps(fn)
    def wrapped(*args: P.args, **kwargs: P.kwargs) -> int:
        try:
            return fn(*args, **kwargs)
        except HANDLED_ERRORS as exc:
            print(
                f'[오류] {exc or "입력이 중단되었습니다"}\n[힌트] 입력값, 파일 형식과 접근 권한을 확인하세요.',
                file=sys.stderr,
            )
            return 1

    return wrapped


def timed(fn: Callable[P, R]) -> Callable[P, R]:
    @wraps(fn)
    def wrapped(*args: P.args, **kwargs: P.kwargs) -> R:
        started = time.perf_counter()
        result = fn(*args, **kwargs)
        if os.environ.get('BUDGET_TIMING') == '1':
            elapsed_ms = (time.perf_counter() - started) * 1000
            print(f'[시간] {fn.__qualname__}: {elapsed_ms:.1f}ms', file=sys.stderr)
        return result

    return wrapped
