from collections.abc import Iterable, Iterator
import json
import os
from pathlib import Path
import tempfile
from typing import Any

STORE_FILES: tuple[str, ...] = ('transactions', 'categories', 'budgets', 'recurring')


class Repository:
    def __init__(self, directory: Path) -> None:
        self.directory = directory
        directory.mkdir(parents=True, exist_ok=True)
        for name in STORE_FILES:
            self.path_for(name).touch(exist_ok=True)

    def path_for(self, name: str) -> Path:
        return self.directory / f'{name}.jsonl'

    def store_paths(self) -> list[Path]:
        return [self.path_for(name) for name in STORE_FILES]

    def read(self, name: str) -> Iterator[dict[str, Any]]:
        with self.path_for(name).open(encoding='utf-8') as stream:
            for number, line in enumerate(stream, 1):
                if not line.strip():
                    continue
                try:
                    value = json.loads(line)
                    if not isinstance(value, dict):
                        raise ValueError('객체가 아닙니다')
                    yield value
                except (ValueError, TypeError) as exc:
                    raise ValueError(f'{name}.jsonl {number}행이 손상되었습니다: {exc}') from exc

    def write(self, name: str, rows: Iterable[dict[str, Any]]) -> None:
        target = self.path_for(name)
        temporary: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode='w',
                encoding='utf-8',
                newline='\n',
                dir=self.directory,
                delete=False,
            ) as stream:
                temporary = Path(stream.name)
                for row in rows:
                    stream.write(json.dumps(row, ensure_ascii=False) + '\n')
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, target)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
