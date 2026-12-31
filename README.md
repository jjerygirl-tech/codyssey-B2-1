# 나만의 용돈 기입장 프로그램 (AI 올인원 B2-1)

Python 3.10 이상과 표준 라이브러리만으로 구현한 파일 기반 콘솔 가계부 프로그램입니다. 거래 내역의 영구 저장, 스트리밍 처리, 원자적 파일 교체, 예외 처리 데코레이터, 타입 힌트, 모듈 분리, 그리고 보너스 기능 4종을 포함합니다.

---

## 1. 프로그램 실행 및 확인 방법

이 과제는 터미널 기반 콘솔 프로그램입니다. 웹 배포 주소는 없으며, 로컬 터미널에서 직접 실행하여 결과를 확인합니다.

- GitHub 저장소: [jjerygirl-tech/codyssey-B2-1](https://github.com/jjerygirl-tech/codyssey-B2-1)
- 필수 과제: **10/10 구현 완료**
- 보너스 과제: **4/4 전체 구현 완료** (백업 기능, 반복 내역 기능, 출력 포맷 테이블 정렬, 저장 원자성 강화 — 상세 내역은 [6-2. 보너스 과제 구현 여부](#6-2-보너스-과제-구현-여부-44-전체-완료) 참고)

### 1-1. 사전 준비 및 환경 설정

- 필수 환경: **Python 3.10 이상**
- 외부 라이브러리: **없음** (`pip install` 불필요, Python 표준 라이브러리만 사용)

```bash
git clone https://github.com/jjerygirl-tech/codyssey-B2-1.git
cd codyssey-B2-1
python --version
```

### 1-2. 프로그램이 시작되는 위치

터미널에서 `python -m budget_app <명령> [옵션]`을 실행하면 Python은 패키지 안의 `budget_app/__main__.py`를 시작 파일로 실행합니다.

```python
# budget_app/__main__.py
if __name__ == '__main__':
    sys.exit(main())
```

### 1-3. 실행 순서 및 주요 명령어

모든 명령은 `-help`(또는 `--help`)로 사용법을 출력합니다. 옵션 표기는 `-`를 기본으로 하며 `--`도 함께 허용합니다. `-data-dir` 옵션은 명령 앞뒤 어디서나 지정할 수 있습니다(기본 저장 경로: `./data`).

```bash
# 1. 전체 도움말 및 개별 명령 도움말 확인
python -m budget_app -help
python -m budget_app summary -help

# 2. 카테고리 등록 (초기 실행 시 카테고리가 비어 있으면 먼저 등록)
python -m budget_app category add food
python -m budget_app category add salary
python -m budget_app category add rent
python -m budget_app category list

# 3. 거래 추가 (대화형 입력)
python -m budget_app add

# 4. 거래 목록 조회 및 조건 검색
python -m budget_app list -limit 10
python -m budget_app search -from 2024-01-01 -to 2024-01-31 -category food -type expense -q 점심 -tag meal

# 5. 거래 수정 (옵션 방식) 및 삭제
python -m budget_app update -id <거래ID> -amount 18000 -memo "점심 특선"
python -m budget_app delete -id <거래ID>

# 6. 월별 예산 설정·조회 및 월별 요약
python -m budget_app budget set -month 2024-01 -amount 500000
python -m budget_app budget list
python -m budget_app budget get -month 2024-01
python -m budget_app summary -month 2024-01 -top 3

# 7. CSV 내보내기 및 가져오기 (기본: 오류 행만 건너뛰기 / -strict: 오류 시 전체 취소)
python -m budget_app export -out export.csv -month 2024-01
python -m budget_app export -out jan.csv -from 2024-01-01 -to 2024-01-31
python -m budget_app import -from export.csv
python -m budget_app import -from mixed.csv -strict

# 8. 보너스 기능: 반복 내역 관리 및 월별 자동 생성
python -m budget_app recurring add -day 31 -type expense -category rent -amount 500000 -memo 월세 -tags 고정,주거
python -m budget_app recurring list
python -m budget_app recurring apply -month 2024-02
python -m budget_app recurring remove -id <반복ID>

# 9. 보너스 기능: 타임스탬프 ZIP 백업
python -m budget_app backup
python -m budget_app backup -out-dir ./my-backups

# 10. 저장 폴더 변경 및 실행 시간 측정(stderr)
python -m budget_app -data-dir ./other-data category list
BUDGET_TIMING=1 python -m budget_app list -limit 5
```

### 1-4. 종료 방법 및 실행 결과 코드 (종료 코드)

- 각 서브커맨드는 요청된 작업을 마친 뒤 자동으로 종료합니다.
- `add`, `category add`, `recurring add`의 대화형 입력 도중 중단하려면 `Ctrl+C`(또는 입력 종료 `Ctrl+D`/`Ctrl+Z`)를 입력합니다. `@errors` 데코레이터가 `HANDLED_ERRORS`(`ValueError`, `OSError`, `EOFError`, `KeyboardInterrupt`, `KeyError`, `TypeError`, `csv.Error`)를 잡아 스택트레이스 없이 `[오류] ...`와 `[힌트] ...`를 `stderr`로 출력하고 종료 코드 `1`로 종료합니다.

| 종료 코드 | 발생 상황 | 대표 예시 명령 | 테스트 검증 (`tests/test_cli.py`) |
| ---: | --- | --- | --- |
| `0` | 정상 완료 (CSV 부분 성공 포함) | `list -limit 5`, `import -from mixed.csv` | `expected_code=0` |
| `1` | 입력 검증·도메인 규칙·파일 I/O·입력 중단 오류 | `delete -id not-found`, `category remove food`(사용 중), `add`(잘못된 날짜 `2024-02-30`), `import -from mixed.csv -strict` | `expected_code=1` |
| `2` | 명령행 인자 문법·필수 옵션 누락·형식 오류(`argparse`) | `summary`(`-month` 누락), `list -limit abc` | `expected_code=2` |

### 1-5. 자동 통합 테스트 실행

```bash
python -m unittest discover -s tests -v
```

---

## 2. 프로젝트 소개 및 과제 의도

### 2-1. 과제가 주어진 목적

단순히 수입과 지출을 저장하는 스크립트가 아니라, 예외 상황에서도 기존 데이터를 손상시키지 않고 장기적으로 유지보수할 수 있는 콘솔 애플리케이션 구조를 설계하고 구현하는 것이 목적입니다.

### 2-2. 해결해야 하는 문제

1. **데이터 유지와 안전성**: 프로그램 종료 후에도 거래·카테고리·예산·반복 내역이 그대로 남아야 하며, 잘못된 입력이나 쓰기 도중 오류가 발생했을 때 기존 저장 파일이 깨지지 않아야 합니다.
2. **메모리 절약**: 거래 데이터가 크게 늘어나도 파일 전체를 한 번에 메모리에 올리지 않고 한 줄씩 읽고 처리해야 합니다.
3. **코드 관리 편의성**: 입력 처리, 계산 규칙, 파일 저장, 표 출력, 공통 예외 처리가 한 파일에 뒤섞이지 않도록 역할별로 나누어야 합니다.
4. **외부 의존성 없는 구현**: 별도 패키지 설치 없이 Python 표준 라이브러리만으로 입력 파싱, CSV 처리, 정렬, 한글 표 정렬, ZIP 백업까지 구현해야 합니다.

### 2-3. 구현한 핵심 기능

- **필수 기능 10종**: 거래 추가(`add`), 목록 조회(`list`), 다중 조건 검색(`search`), 월별 요약(`summary`), 예산 설정·조회(`budget`), 카테고리 관리(`category`), 거래 수정(`update`), 거래 삭제(`delete`), CSV 가져오기/내보내기(`import`/`export`), 3개 이상 파일 영구 저장 및 문서화
- **보너스 기능 4종**: 타임스탬프 백업(`backup`), 반복 내역 등록 및 월별 자동 생성(`recurring`), 외부 라이브러리 없는 한글·영문 폭 보정 테이블 정렬(`formatter.py`), 임시 파일 기반 저장 원자성 강화(`storage.py`)

### 2-4. 전체 학습 과정에서 이번 과제가 갖는 의미

기초 문법과 단일 JSON 파일 저장 단계에서 벗어나, 다중 파일 영구 저장, 스트리밍 데이터 처리, 원자적 파일 쓰기, 데코레이터, 타입 힌트, 패키지 단위 모듈 설계를 실전 콘솔 서비스에 통합 적용하는 첫 심화 Python 과제입니다.

---

## 3. 학습 목표 및 핵심 학습 내용

아래 7개 핵심 개념은 설계 순서와 중요도에 따라 정리했습니다.

### 개념 1. 역할별로 파일 나누기 (모듈 분리)

1. **개념 이름**: 계층형 모듈 분리
2. **정확한 정의**: 프로그램의 기능을 역할별로 서로 다른 Python 파일(모듈)에 나누어 배치하고, 각 모듈이 정해진 책임만 수행하도록 구성하는 설계 방식입니다.
3. **학습해야 하는 이유**: 하나의 파일에 CLI 입력, 계산, 파일 저장, 출력 서식을 모두 작성하면 작은 수정이 다른 기능에 예상치 못한 오류를 일으키고 테스트하기 어려워집니다.
4. **실제 과제에서 적용된 부분**:
   - `models.py`: 데이터 구조 정의(`Transaction`, `RecurringRule`, `ImportResult`)와 입력값 검증
   - `storage.py`: JSONL 파일 스트리밍 읽기와 원자적 쓰기(`Repository`)
   - `service.py`: CRUD, 필터링, 정렬, 요약, CSV 입출력, 백업, 반복 내역 처리(`Service`)
   - `formatter.py`: 표 너비 계산과 문자열 정렬
   - `decorators.py`: 예외 처리(`@errors`)와 실행 시간 측정(`@timed`) 공통 훅
   - `__main__.py`: 명령행 인자 파싱(`ArgumentParser`), 명령 라우팅
   - **모듈 의존 방향**: `__main__.py` → `decorators.py` / `service.py` / `formatter.py` → `models.py` / `storage.py` (하위 모듈 `models.py`와 `storage.py`는 상위 `service.py`나 `__main__.py`를 import하지 않는 단방향 구조)
5. **반드시 기억해야 할 핵심 내용**: `storage.py`는 CLI 출력 형식(`print`)을 모르고, `formatter.py`는 파일 저장 방식을 모릅니다. 각 모듈의 책임을 겹치지 않게 유지해야 기능 추가 시 변경 범위를 최소화할 수 있습니다.

#### 클래스마다 맡은 일과 하지 않는 일 비교

| 클래스 | 위치 | 핵심 책임 | 다루는 데이터 / 사용하는 모듈 | 하지 않는 일 (책임 경계 기준) |
| --- | --- | --- | --- | --- |
| `Transaction` | `models.py` | 거래 1건의 필드 구조와 값 규칙 검사(`create`)·딕셔너리 변환(`row`) | 거래 필드 7종 / 표준 라이브러리만 의존 | 파일 읽기·쓰기, 목록 정렬, 터미널 출력 |
| `RecurringRule` | `models.py` | 반복 규칙 1건의 값 검사(`day` 1~31, `applied_months`)·딕셔너리 변환 | 반복 규칙 필드 8종 / 표준 라이브러리만 의존 | 특정 월 거래 생성 실행, 파일 저장 |
| `ImportResult` | `models.py` | CSV 가져오기 결과(`imported`, `skipped`, `errors`) 전달 | 성공·건너뛴 건수 및 오류 메시지 목록 | CSV 읽기, 화면 출력 |
| `Repository` | `storage.py` | JSONL 4개 파일 생성, 줄 단위 `yield` 읽기, 임시 파일 교체 쓰기 | 데이터 폴더 `Path` / `json`, `tempfile`, `os` | 날짜·예산·카테고리 검사, 정렬, 터미널 입출력 |
| `Service` | `service.py` | CRUD, 카테고리 삭제 차단, 필터·정렬, 요약, CSV 부분 성공 가져오기, 반복 적용, ZIP 백업 | `Repository` 인스턴스 / `models`, `storage`, `formatter`, `decorators` | `argparse` 옵션 읽기, `input()` 입력 받기, 종료 코드 결정 |
| `ArgumentParser` | `__main__.py` | 터미널 옵션 해석 및 문법 오류 시 종료 코드 `2`와 힌트 출력 | `argparse.ArgumentParser` 상속 | 데이터 검증 로직, 파일 읽기·쓰기 |

### 개념 2. 데이터 묶음(`dataclass`)과 자료형 표시(타입 힌트)

1. **개념 이름**: 데이터클래스(`dataclass`)와 타입 힌트
2. **정확한 정의**: `@dataclass`는 데이터를 보관하는 클래스에서 `__init__`, `__repr__`, 비교 메서드를 자동으로 생성하는 표준 라이브러리 기능입니다. 타입 힌트는 변수, 함수 매개변수, 반환값의 자료형을 코드에 명시하는 문법입니다.
3. **학습해야 하는 이유**: 딕셔너리(`dict`)만 주고받으면 필드 이름 오타나 잘못된 자료형을 실행 전까지 발견하기 어렵습니다. 데이터클래스와 타입 힌트를 함께 사용하면 계층 간 입출력 계약이 명확해집니다.
4. **실제 과제에서 적용된 부분**: `models.py`에서 `Transaction`, `RecurringRule`, `ImportResult`를 `@dataclass`로 정의하고 `create()` 클래스 메서드로 검증된 인스턴스만 생성하도록 제한했습니다. 모든 모듈의 함수와 메서드에 `Path`, `Iterator[Transaction]`, `Mapping[str, Any]`, `ParamSpec`, `TypeVar`, `tuple[int, int]` 등의 타입 힌트를 적용했습니다.
5. **반드시 기억해야 할 핵심 내용**: Python의 타입 힌트는 실행 시점에 강제로 타입을 검사하지 않습니다. 따라서 외부 입력(터미널, CSV, JSONL)은 `valid_date()`, `positive()` 같은 런타임 검증 함수로 반드시 다시 검증해야 합니다.
   - **정적 타입 검사 도구 연계 흐름**: 개발 환경에 `mypy` 또는 `pyright`를 설치한 경우 `mypy budget_app` 또는 `pyright budget_app` 명령으로 함수 입력·반환 자료형 불일치나 `None` 처리 누락 오류를 실행 전에 검사할 수 있습니다. (이 프로젝트는 표준 라이브러리 전용 제약으로 런타임 의존성에 정적 검사기를 포함하지 않았습니다.)

### 개념 3. 한 줄씩 저장하는 JSONL과 안전한 파일 교체 (원자적 교체)

1. **개념 이름**: JSONL 형식과 원자적 파일 교체
2. **정확한 정의**: JSONL(JSON Lines)은 한 줄에 하나의 완성된 JSON 객체를 기록하고 줄바꿈(`\n`)으로 레코드를 구분하는 텍스트 형식입니다. 원자적 파일 교체는 원본 파일을 직접 덮어쓰지 않고, 같은 디렉터리의 임시 파일에 전체 내용을 완성해 디스크에 동기화(`os.fsync`)한 뒤 `os.replace()`로 파일 이름을 한 번에 바꾸는 기법입니다.
3. **학습해야 하는 이유**: 일반 JSON 배열 파일은 끝에 항목 1건을 추가하거나 중간을 읽을 때도 파일 전체를 파싱해야 합니다. 또한 원본 파일을 직접 열어 쓰다가 중간에 예외가 발생하면 기존 파일이 반쯤 잘린 상태로 손상됩니다.
4. **실제 과제에서 적용된 부분**: `storage.py`의 `Repository`가 `transactions.jsonl`, `categories.jsonl`, `budgets.jsonl`, `recurring.jsonl` 4개 파일을 관리합니다. `Repository.write()`, `__main__.py`의 `export`, `service.py`의 `backup()` 모두 `tempfile.NamedTemporaryFile(dir=..., delete=False)` → `flush()` → `os.fsync()` → `os.replace()` → `finally` 임시 파일 정리 절차를 사용합니다.
5. **반드시 기억해야 할 핵심 내용**: 임시 파일은 반드시 대상 파일과 **같은 디렉터리**에 생성해야 같은 파일 시스템 안에서 `os.replace()`가 원자적으로 동작합니다. 실패 시 `finally` 블록에서 `unlink(missing_ok=True)`로 잔여 임시 파일을 정리합니다.

#### 저장 형식 비교: 프로그램 내부 저장용 JSONL vs 외부 공유용 CSV

| 비교 기준 | 내부 영구 저장용 JSONL (`.jsonl`) | 외부 교환용 CSV (`.csv`) |
| --- | --- | --- |
| 자료형 보존 | 정수(`amount: 15000`), 배열(`tags: ["meal", "직장"]`, `applied_months: ["2024-02"]`)을 원본 타입 그대로 저장 | 모든 셀이 문자열로 저장되어 읽기 시 정수·배열 재파싱 필요 |
| 중첩·다중 값 표현 | JSON 배열로 `tags`, `applied_months`를 모호함 없이 표현 | 하나의 셀에 쉼표로 합치고 따옴표(`"meal,직장"`)로 이스케이프 필요 |
| 줄 단위 스트리밍 | 한 줄 = 완결된 JSON 객체 1건, 손상 줄 번호 탐지 용이 | 메모·태그 안 줄바꿈이 포함되면 단순 줄 단위 분리가 깨질 수 있음 |
| 스키마 확장성 | 새 필드 추가 시 키 이름으로 호환 유지 용이 | 열 순서가 고정되어 필드 추가 시 헤더·열 수 일치 검증 필요 |
| 외부 도구 호환성 | 프로그램 내부 저장에 적합(스프레드시트 직접 열기 불가) | Excel, Google Sheets 등 외부 프로그램과 데이터 교환에 적합 |
| **본 프로젝트 역할** | **`transactions`·`categories`·`budgets`·`recurring` 영구 저장** | **`import` / `export` 외부 데이터 일괄 반입·반출** |

### 개념 4. 파일을 한 줄씩 읽는 제너레이터(`yield`)와 메모리 절약 정렬

1. **개념 이름**: 제너레이터 스트리밍 및 외부(디스크) 정렬
2. **정확한 정의**: 제너레이터(Generator)는 함수 안에서 `return` 대신 `yield`를 사용해 값을 한 번에 하나씩 지연 생성하는 이터레이터입니다. 제한 메모리 정렬은 전체 데이터를 메모리에 올려 정렬하지 않고, 상위 `N`개만 유지하는 힙(`heapq.nlargest`)이나 임시 디스크 저장소(SQLite)를 이용해 정렬하는 방식입니다.
3. **학습해야 하는 이유**: 거래 파일이 수십만 건 이상으로 커졌을 때 `readlines()`나 `list()`로 전체를 메모리에 올리면 메모리 사용량이 데이터 크기에 비례해 급증합니다.
4. **실제 과제에서 적용된 부분**:
   - `storage.py`의 `Repository.read()`: 파일을 한 줄씩 읽어 `yield`로 딕셔너리를 하나씩 반환합니다.
   - `service.py`의 `Service.transactions()`, `Service.filtered()`: 제너레이터를 이어받아 조건에 맞는 `Transaction`만 `yield`합니다.
   - `service.py`의 `Service.latest(limit)`: `heapq.nlargest`로 상위 `limit`건만 메모리에 유지합니다.
   - `service.py`의 `Service.sorted_filtered()`, `Service.sorted_filtered_with_widths()`: 조건 검색과 내보내기 결과를 임시 SQLite 데이터베이스 파일에 스트리밍 삽입한 뒤 `ORDER BY day DESC, seq DESC`로 정렬하여 다시 한 건씩 `yield`합니다.
5. **반드시 기억해야 할 핵심 내용**: `list`처럼 개수가 제한된 조회는 `heapq.nlargest`가 `O(limit)` 메모리로 효율적이며, `search`·`export`처럼 결과 건수 상한이 없는 정렬은 임시 SQLite 파일 정렬로 Python 힙 메모리 증가를 억제합니다.
   - **정량 비교 요약 (10만 건, 13.29 MB 실측)**: `list` 전체 로드+정렬은 피크 메모리 `53.44 MB`를 사용하지만, `yield` + `heapq.nlargest(20)`은 `40.0 KB`(99.93% 절감), 임시 SQLite 전체 정렬 스트리밍은 `217.9 KB`(99.60% 절감)로 Python 메모리 사용량을 제한합니다.

#### 거래 10만 건일 때 느려지는 지점과 메모리·시간 실측 비교

`transactions.jsonl` 100,000건(파일 크기 `13.29 MB`)을 생성해 Python `tracemalloc`과 `time.perf_counter()`로 직접 측정한 결과입니다.

| 처리 방식 | 병목 위치 | 피크 Python 메모리 (`tracemalloc`) | 소요 시간 | 메모리 절감률 (대비 `list` 전체 정렬) |
| --- | --- | ---: | ---: | ---: |
| 전체 `list` 로드 후 정렬 (`list(svc.transactions())` + `sort`) | 10만 개 `Transaction` 객체를 Python 힙에 동시 적재 | `53.44 MB` (`56,031,421 B`) | `4,058.4 ms` | 기준 |
| `yield` + `heapq.nlargest(20)` (`Service.latest(20)`) | JSONL 순차 파싱 CPU (메모리는 상위 20건 힙만 유지) | `40.0 KB` (`40,937 B`) | `3,715.7 ms` | **99.93% 절감** |
| `yield` + 임시 SQLite 정렬 (`Service.sorted_filtered_with_widths()`, 10만 건 전량 순회) | 임시 SQLite 디스크 쓰기·정렬 I/O | `217.9 KB` (`223,174 B`) | `28,219.0 ms` | **99.60% 절감** |

제한된 상위 목록(`list -limit N`)에서는 `heapq.nlargest`가 메모리와 속도 모두 유리하며, 무제한 전체 검색(`search`)·내보내기(`export`)에서는 디스크에 쓰고 정렬하는 시간이 더 걸리는 대신 Python 메모리가 데이터 크기에 비례해 폭증하지 않도록 막아줍니다.

### 개념 5. 반복되는 공통 기능을 따로 빼는 데코레이터(Decorator)

1. **개념 이름**: 데코레이터(Decorator)
2. **정확한 정의**: 기존 함수를 인자로 받아 기능을 덧붙인 새 함수를 반환하는 고차 함수 문법(`@decorator`)입니다. `functools.wraps`를 함께 사용해 원본 함수의 이름과 메타데이터를 유지합니다.
3. **학습해야 하는 이유**: 예외 처리나 실행 시간 측정 코드를 모든 명령 분기마다 중복 작성하면 코드가 길어지고 누락이 생깁니다. 데코레이터로 분리하면 핵심 비즈니스 로직과 공통 부가 기능을 독립적으로 관리할 수 있습니다.
4. **실제 과제에서 적용된 부분**: 공통 데코레이터를 별도 모듈 `budget_app/decorators.py`로 분리했습니다.
   - `@errors`: `__main__.py`의 `main()`에 적용해 `HANDLED_ERRORS`(`ValueError, OSError, EOFError, KeyboardInterrupt, KeyError, TypeError, csv.Error`)를 잡아 `[오류] <원인>\n[힌트] <해결 방법>` 형식으로 `stderr`에 출력하고 종료 코드 `1`을 반환합니다.
   - `@timed`: CLI 진입점 `main()`뿐 아니라 파일 I/O 비중이 큰 서비스 메서드 `Service.import_csv()`와 `Service.backup()`에도 함께 재사용 적용했습니다. `BUDGET_TIMING=1` 설정 시 `[시간] <함수명>: <ms>` 형식으로 `stderr`에 구간별 소요 시간을 기록합니다.
5. **반드시 기억해야 할 핵심 내용**: 여러 데코레이터를 겹쳐 적용할 때 바깥쪽 데코레이터(`@errors`)가 안쪽 데코레이터(`@timed`)와 `main()` 실행 전체를 감싸므로, 예외가 발생해도 일관된 오류 출력과 종료 코드가 보장됩니다. 또한 데코레이터를 독립 모듈(`decorators.py`)로 분리해 CLI 계층과 서비스 계층 모두에서 재사용할 수 있습니다.

### 개념 6. 터미널 명령 옵션 읽기(`argparse`)와 종료 코드

1. **개념 이름**: 서브커맨드 기반 CLI 파싱 및 종료 코드
2. **정확한 정의**: `argparse`는 터미널에서 전달된 명령어와 옵션(`-month`, `-limit` 등)을 해석해 자료형 변환과 필수값 검증을 수행하는 표준 라이브러리입니다. 종료 코드(Exit Code)는 프로그램이 운영체제에 반환하는 정수 상태값으로, `0`은 성공, `0`이 아닌 값은 오류를 의미합니다.
3. **학습해야 하는 이유**: 사용자가 옵션을 빠뜨리거나 잘못된 값을 입력했을 때 명확한 안내를 제공하고, 다른 스크립트나 자동 테스트가 실행 성공 여부를 안정적으로 판별할 수 있어야 합니다.
4. **실제 과제에서 적용된 부분**: `__main__.py`에서 `argparse.ArgumentParser`를 상속한 `ArgumentParser` 클래스를 정의해 `error()` 메서드를 재정의했습니다. 인자 오류 시 종료 코드 `2`와 함께 `[오류] ... / [힌트] -help로 사용법을 확인하세요.`를 출력합니다. `allow_abbrev=False`로 옵션 축약 오인식을 방지했고, `-data-dir`를 상위 파서와 각 서브커맨드에 모두 등록해 옵션 위치 제약을 없앴습니다.
5. **반드시 기억해야 할 핵심 내용**: 표준 출력(`stdout`)에는 정상 결과 데이터를 출력하고, 오류 메시지나 시간 로그는 표준 오류(`stderr`)로 분리해야 파이프라인이나 테스트에서 결과를 정확히 파싱할 수 있습니다.

### 개념 7. 한글과 영문 너비를 맞춰 표 정렬하기 (`east_asian_width`)

1. **개념 이름**: 표시 폭(Display Width) 계산을 이용한 콘솔 표 정렬
2. **정확한 정의**: 터미널 고정폭 글꼴에서 한글·한자 등 전각 문자(`F`, `W`)는 2칸, 영문·숫자·기호는 1칸을 차지합니다. `unicodedata.east_asian_width()`는 각 문자의 동아시아 폭 분류를 반환하는 표준 라이브러리 함수입니다.
3. **학습해야 하는 이유**: Python 기본 문자열 정렬 메서드(`str.ljust`, `str.rjust`)는 글자 수(`len()`)만 세기 때문에 한글과 영문이 섞이면 열 구분선(`|`)이 어긋납니다.
4. **실제 과제에서 적용된 부분**: `formatter.py`의 `display_width()`가 `F`/`W` 문자를 2칸, 나머지를 1칸으로 합산하고 `pad_cell()`이 부족한 칸 수만큼 공백을 채웁니다. `list`, `search`, `summary`, `budget list`, `recurring list` 출력에 모두 적용했습니다.
5. **반드시 기억해야 할 핵심 내용**: `search`에서는 임시 SQLite에 행을 스트리밍 삽입하는 과정에서 각 열의 최대 표시 폭을 동시에 계산한 뒤 `stream_table()`로 한 줄씩 출력하므로, 표 정렬과 스트리밍 처리를 동시에 만족합니다.

---

## 4. 이전 미션과의 연결 및 학습 성장 과정

### 4-1. 이전 미션에서 배운 내용

실제 완료한 이전 과제 저장소에서 확인된 학습 내용과 이번 과제에서 재사용한 기술은 다음과 같습니다.

| 이전 미션 | 저장소 | 주요 학습 내용 | B2-1에서 재사용·연결한 요소 |
| --- | --- | --- | --- |
| E1-1 | [codyssey-E1-1](https://github.com/jjerygirl-tech/codyssey-E1-1) | Windows 터미널 파일 관리, Linux 권한, Docker, Git/GitHub 기본 연동 | 터미널 명령 실행, 경로·파일 권한 이해, Git 저장소 관리 및 GitHub 업로드 |
| E1-2 | [codyssey-E1-2](https://github.com/jjerygirl-tech/codyssey-E1-2) | Python 기본 문법, 3개 클래스 분리(`Quiz`, `QuizGame`, `Storage`), `Ctrl+C`/`EOFError` 예외 처리, 단일 `state.json` 저장 및 `.bak` 백업·복구, 단위 테스트 | 클래스 기반 역할 분리, 대화형 입력 검증 및 중단 예외 처리, 파일 기반 영구 저장과 백업 개념, `unittest` 검증 |
| E1-3 | [codyssey-E1-3](https://github.com/jjerygirl-tech/codyssey-E1-3) | 표준 라이브러리 전용 Python 구현, 입력 데이터 정규화·검증, `time.perf_counter()` 성능 측정 | 외부 라이브러리 없는 구현, 입력 정규화 함수 분리, `time.perf_counter()` 기반 `@timed` 데코레이터 |
| B1-1 (M1) | [codyssey-M1](https://github.com/jjerygirl-tech/codyssey-M1) | HTML/CSS/JS 파일 분리, 입력 검증, `localStorage` 영속 저장 | 구조·로직·표현 역할 분리 사고 |
| B1-2 (M1-2) | [codyssey-M1-2](https://github.com/jjerygirl-tech/codyssey-M1-2) | React + Supabase CRUD 웹 앱, 역할별 폴더 분리(`pages`, `components`, `hooks`, `lib`), `repository` 계층 분리 | 저장소 계층(`Repository`)과 서비스 계층(`Service`)을 분리해 CRUD를 구성하는 아키텍처 |

### 4-2. 이번 미션에서의 발전

| 비교 항목 | 이전 Python 미션 (E1-2, E1-3) | 이번 미션 (B2-1) | 발전 내용 |
| --- | --- | --- | --- |
| 실행 인터페이스 | 메뉴 번호 선택형 (`python main.py`) | 서브커맨드 + 옵션 기반 CLI (`python -m budget_app <cmd>`) | `argparse`로 12개 명령과 `-help`, 종료 코드 체계 구성 |
| 저장 구조 | 단일 `state.json` 파일 전체 읽기/쓰기 | 4개 JSONL 파일 분리 (`transactions`, `categories`, `budgets`, `recurring`) | E1-2 문서에서 한계로 남겼던 대용량 JSON 전체 로드 문제를 스트리밍 구조로 해결 |
| 파일 안전성 | 저장 전 `.bak` 복사 | 임시 파일 + `os.fsync()` + `os.replace()` 원자적 교체 + 타임스탬프 ZIP 백업 | 쓰기 도중 실패해도 기존 파일 바이트 단위 보존 보장 |
| 메모리 처리 | 파일 전체 리스트 적재 | `yield` 제너레이터 + `heapq.nlargest` + 임시 SQLite 디스크 정렬 | 대용량 파일에서도 Python 메모리 사용량을 제한 |
| 공통 기능 관리 | 메서드 내부 `try/except`, 함수 내부 `perf_counter()` | `@errors`, `@timed` 데코레이터로 분리 | 예외 처리·힌트 출력·시간 측정을 본문 로직과 분리 |
| 타입과 모델 | 일반 클래스 및 딕셔너리 | `@dataclass` + 전 모듈 타입 힌트 | 계층 간 데이터 계약 명시 |
| 출력 서식 | 단순 문자열 출력 | `formatter.py` 분리 + `east_asian_width` 한글 폭 보정 표 | 외부 라이브러리 없이 정렬된 콘솔 표 출력 |

이번 과제에서 새롭게 해결한 대표 문제는 두 가지입니다.

1. **Windows 환경의 임시 파일 및 `fsync` 제약 해결**: 임시 SQLite 정렬 시 연결을 명시적으로 닫지 않으면 Windows에서 임시 디렉터리 정리가 실패하는 문제와, `os.fsync()`를 읽기 전용 파일 핸들(`rb`)에 호출할 때 `[Errno 9] Bad file descriptor`가 발생하는 문제를 쓰기 스트림(`wb`) 내부 `flush()`/`fsync()`와 `finally` 정리로 해결했습니다.
2. **스트리밍과 표 정렬의 동시 충족**: `search` 결과를 전부 메모리에 모으지 않고도 열 너비를 맞추기 위해, 임시 SQLite에 스트리밍 삽입하는 패스에서 각 열의 최대 표시 폭을 함께 누적한 뒤 `stream_table()`로 한 줄씩 출력하도록 설계했습니다.

### 4-3. 다음 미션과의 연결

커리큘럼 스냅샷(`2026-12-10` 기준)에서 확인된 후속 미션과의 연결점은 다음과 같습니다. (후속 미션의 세부 요구사항 본문은 아직 동기화되지 않았으므로 실제 착수 시 원문 확인이 필요합니다.)

- **B2-2 (친구 3~5명과 함께 프로그램 만드는 법 연습하기)**: B2-1에서 정립한 모듈 분리(`models`/`storage`/`service`/`formatter`/`__main__`)와 CLI 자동 통합 테스트(`tests/test_cli.py`)는 여러 개발자가 브랜치를 나누어 충돌 없이 협업하고 회귀 오류를 검증하는 기반이 됩니다.
- **B5-1 ~ B5-3 (데이터 저장소 구축, 오래된 데이터 정리, 파일 변경 기록 프로그램)**: B2-1에서 다룬 JSONL 영구 저장, 스트리밍 조회, 원자적 파일 교체(`fsync` + `os.replace`), 타임스탬프 백업 개념이 저장소 엔진 및 파일 시스템 심화 과제로 직접 확장됩니다.
- **B6-1 ~ B6-3 (디지털 서랍장, 게시판형 웹 서비스, 회원 연결 웹 서비스)**: B2-1의 `Service`–`Repository` 계층 분리, 입력 검증, 요약·검색 로직이 웹 백엔드 API와 관계형 데이터베이스(SQLite/PostgreSQL) 설계로 이어집니다.

---

## 5. 프로젝트 구조

실제 저장소에 포함된 파일과 폴더 구조입니다.

```text
codyssey-B2-1/
├── .gitignore                 # 캐시(__pycache__), 실행 데이터(data/), 백업(.zip), CSV 제외 규칙
├── README.md                  # 실행 방법, 설계, 핵심 코드, 실행 결과, 평가 예상 Q&A 문서
├── budget_app/
│   ├── __init__.py            # 패키지 설명 메타데이터
│   ├── __main__.py            # CLI 진입점, argparse 파서, 명령 라우팅
│   ├── decorators.py          # 공통 예외 처리(@errors) 및 실행 시간 측정(@timed) 데코레이터
│   ├── models.py              # Transaction/RecurringRule/ImportResult 데이터클래스 및 입력 검증 함수
│   ├── storage.py             # JSONL 스트리밍 읽기(yield) 및 원자적 쓰기(Repository)
│   ├── service.py             # 거래 CRUD, 스트리밍 검색/정렬, 요약, CSV 부분 성공 입출력, 반복 내역, ZIP 백업
│   └── formatter.py           # unicodedata.east_asian_width 기반 한글/영문 폭 보정 테이블 포맷터
└── tests/
    └── test_cli.py            # 실제 CLI 서브프로세스 기반 통합 테스트 5종
```

프로그램을 실행하면 기본 저장 폴더 `./data`(또는 `-data-dir`로 지정한 경로)에 다음 4개 UTF-8 JSONL 파일이 자동 생성됩니다.

| 파일 경로 | 저장 내용 | 주요 필드 |
| --- | --- | --- |
| `data/transactions.jsonl` | 거래 내역 | `id`, `date`, `type`, `category`, `amount`, `memo`, `tags` |
| `data/categories.jsonl` | 등록된 카테고리 | `name` |
| `data/budgets.jsonl` | 월별 예산 | `month`, `amount` |
| `data/recurring.jsonl` | 반복 내역 규칙 및 적용 완료 월 | `id`, `day`, `type`, `category`, `amount`, `memo`, `tags`, `applied_months` |

---

## 6. 주요 기능 및 구현 내용

### 6-1. 전체 명령어 요약 및 핵심 실행 예시

| 구분 | 명령어 | 핵심 실행 예시 | 주요 동작 |
| --- | --- | --- | --- |
| 필수 | `add` | `python -m budget_app add` | 대화형(`input()`)으로 날짜·타입·카테고리·금액·메모·태그 입력 후 UUID 발급 및 저장 |
| 필수 | `list` | `python -m budget_app list -limit 10` | `heapq.nlargest`로 최신순 상위 `N`건 표 출력 (기본 20건) |
| 필수 | `search` | `python -m budget_app search -category food -q 점심 -tag meal` | 다중 조건 필터링 후 임시 SQLite 디스크 정렬 및 스트리밍 표 출력 |
| 필수 | `summary` | `python -m budget_app summary -month 2024-01 -top 3` | 월 총수입·총지출·잔액, 예산 사용률/초과 경고(미설정 시 `예산: 미설정`), 지출 TOP N 표 출력 |
| 필수 | `budget` | `python -m budget_app budget set -month 2024-01 -amount 500000` | 월 예산 설정(`set`) 및 전체/단건 조회(`list`/`get`) |
| 필수 | `category` | `python -m budget_app category add food` / `remove food` | 카테고리 등록·조회·삭제 (거래/반복 내역에서 사용 중이면 삭제 차단) |
| 필수 | `update` | `python -m budget_app update -id <ID> -amount 18000` | 옵션 고정 방식으로 지정 필드만 갱신 후 원자적 저장 (없는 ID 오류 처리) |
| 필수 | `delete` | `python -m budget_app delete -id <ID>` | 지정 거래 삭제 후 원자적 저장 (없는 ID 오류 처리) |
| 필수 | `import` | `python -m budget_app import -from mixed.csv` (`-strict` 지원) | 기본: 유효 행 원자적 반영 + `imported`/`skipped`/오류 목록 보고 (`-strict`: 오류 시 전체 롤백) |
| 필수 | `export` | `python -m budget_app export -out jan.csv -month 2024-01` | 조건 일치 거래를 최신순 CSV로 원자적 내보내기 |
| 보너스 1 | `backup` | `python -m budget_app backup -out-dir ./backups` | 4개 JSONL 파일을 `backup-YYYYMMDD-HHMMSS.zip`으로 원자적 백업 |
| 보너스 2 | `recurring` | `python -m budget_app recurring apply -month 2024-02` | 반복 규칙 관리 및 특정 월 거래 자동 생성 (말일 보정·중복 방지) |
| 보너스 3 | 테이블 정렬 | `list`, `search`, `summary`, `budget list`, `recurring list` | 외부 라이브러리 없이 한글(2칸)·영문(1칸) 폭 보정 표 정렬 |
| 보너스 4 | 저장 원자성 | 모든 쓰기 명령 전반 | 임시 파일 + `os.fsync()` + `os.replace()` 적용 |

### 6-2. 보너스 과제 구현 여부 (4/4 전체 완료)

보너스 과제 4개 항목을 **모두 구현하고 통합 테스트로 검증**했습니다.

| 번호 | 보너스 항목 | 구현 여부 | 구현 위치 | 구현 내용 및 확인 방법 |
| --- | --- | --- | --- | --- |
| 1 | 백업 기능 (`backup`) | 완료 (`[x]`) | `budget_app/service.py`, `budget_app/__main__.py` | `python -m budget_app backup [-out-dir DIR]` 실행 시 `backup-YYYYMMDD-HHMMSS.zip` 타임스탬프 아카이브로 4개 JSONL 파일을 원자적 백업 (같은 1초 안에 연속 실행해도 파일명 뒤에 `-1`, `-2` 같은 번호를 붙여 기존 백업을 덮어쓰지 않음) |
| 2 | 반복 내역 기능 (`recurring`) | 완료 (`[x]`) | `budget_app/models.py`, `budget_app/service.py`, `budget_app/__main__.py` | `recurring add/list/remove/apply`로 반복 규칙을 `recurring.jsonl`에 저장하고 특정 월 거래 자동 생성 (2월 등 짧은 달 말일 보정 및 동일 월 중복 생성 방지 포함) |
| 3 | 출력 포맷 테이블 정렬 | 완료 (`[x]`) | `budget_app/formatter.py` | 외부 라이브러리 없이 `unicodedata.east_asian_width()`로 한글(2칸)·영문/숫자(1칸) 폭을 계산해 `list`, `search`, `summary`, `budget list`, `recurring list` 표 열 정렬 |
| 4 | 저장 원자성 강화 | 완료 (`[x]`) | `budget_app/storage.py`, `budget_app/service.py`, `budget_app/__main__.py` | `update`/`delete`를 포함한 모든 JSONL 쓰기·CSV 내보내기·ZIP 백업에 같은 디렉터리 임시 파일 생성 → `flush()` → `os.fsync()` → `os.replace()` 적용 (실패 시 원본 바이트 단위 보존) |

### 6-3. 프로그램 동작 규칙

- **빈 카테고리 정책 (안 B)**: 초기 실행 시 카테고리가 비어 있으면 `add`와 `recurring add`를 프롬프트 입력 전에 즉시 차단하고 `category add`를 먼저 실행하도록 안내합니다.
- **거래 수정 방식 (안 A 고정)**: `update`는 `-id`와 수정할 필드 옵션을 받는 옵션 방식으로 고정했습니다.
- **정렬 기준**: `list`, `search`, `export`는 날짜(`YYYY-MM-DD`) 내림차순으로 정렬하며, 같은 날짜는 나중에 저장된 거래를 먼저 출력합니다.
- **동시성 범위**: 단일 사용자 콘솔 실행을 기준으로 하며, 다중 프로세스 동시 쓰기 잠금(`flock`)과 전원 장애 시 디렉터리 메타데이터 동기화는 범위에서 제외했습니다.

#### 카테고리를 삭제할 수 없는 경우

| 차단 조건 | 출력 오류 메시지 (`stderr`) | 종료 코드 |
| --- | --- | ---: |
| 존재하지 않는 카테고리 | `[오류] 없는 카테고리입니다` | `1` |
| `transactions.jsonl` 거래에서 참조 중 | `[오류] 거래에서 사용하는 카테고리입니다` | `1` |
| `recurring.jsonl` 반복 내역에서 참조 중 | `[오류] 반복 내역에서 사용하는 카테고리입니다` | `1` |

#### 거래 수정(`update`)·삭제(`delete`) 시 기존 데이터를 지키는 순서

1. `Service.change(id, changes)`가 `Repository.read('transactions')`로 기존 거래를 한 줄씩 스트리밍 읽기 시작합니다.
2. 각 행을 임시 파일에 기록하면서 대상 `id`를 만나면 `update`는 `{**row, **changes}`를 `Transaction.create()`로 재검증해 기록하고, `delete`는 해당 행을 건너뜁니다.
3. 끝까지 순회했는데 대상 `id`가 없거나 수정 값이 유효하지 않으면 즉시 `ValueError`를 발생시켜 `finally` 블록에서 임시 파일만 삭제하고 기존 `transactions.jsonl`을 1바이트도 변경하지 않습니다.
4. 모든 행 처리가 성공하면 임시 파일에 `flush()`와 `os.fsync()`를 수행한 뒤 `os.replace(temporary, target)`로 교체합니다.

### 6-4. CSV 가져오기·내보내기 파일 형식 (스키마)

- 인코딩: UTF-8 (`import` 시 UTF-8 BOM 허용), 헤더 포함
- 열 순서: `date,type,category,amount,memo,tags`

| column | required | 형식 및 제약 |
| --- | --- | --- |
| `date` | Y | `YYYY-MM-DD` 형식의 유효한 달력 날짜 |
| `type` | Y | `income` 또는 `expense` |
| `category` | Y | `categories.jsonl`에 사전에 등록된 카테고리 이름 |
| `amount` | Y | `0`보다 큰 양수 정수 |
| `memo` | N | 문자열 (비어 있으면 빈 문자열) |
| `tags` | N | 쉼표(`,`)로 구분한 태그 문자열 (쉼표 포함 시 CSV 규칙으로 인용) |

- **정상 CSV 예시 (`jan.csv`)**:

```csv
date,type,category,amount,memo,tags
2024-01-25,income,salary,3000000,1월 급여,정기
2024-01-15,expense,food,18000,점심 특선,"meal,직장"
```

- **오류 행 포함 CSV 예시 (`mixed.csv` — 3행 금액 `0`, 4행 미등록 카테고리 `unknown`)**:

```csv
date,type,category,amount,memo,tags
2024-03-11,expense,food,8000,김밥,간식
2024-03-12,expense,food,0,오류금액,오류
2024-03-13,expense,unknown,5000,미등록카테고리,오류
2024-03-14,expense,food,15000,커피,카페
```

  - 기본 `import -from mixed.csv`: 정상 2건만 원자적으로 반영하고 `[완료] imported=2, skipped=2`와 `[건너뛴 행 목록]`(3행·4행 원인)을 함께 출력합니다.
  - 엄격 모드 `import -from mixed.csv -strict`: 첫 오류(3행)에서 즉시 전체 취소(롤백)하고 기존 `transactions.jsonl`을 1바이트도 바꾸지 않은 채 종료 코드 `1`을 반환합니다.

---

## 7. 핵심 코드와 작동 원리

### 7-1. 명령 입력부터 결과 출력까지의 실행 흐름

터미널에 명령을 입력했을 때 어떤 파일들이 어떤 순서로 동작하여 화면에 결과를 출력하는지 보여줍니다.

```mermaid
flowchart LR
    CLI["CLI 입력 (__main__.py)"] --> DEC["@errors / @timed 데코레이터"]
    DEC --> PARSE["ArgumentParser 파싱"]
    PARSE --> SVC["Service 비즈니스 로직 (service.py)"]
    SVC --> MODEL["Transaction / RecurringRule 검증 (models.py)"]
    SVC --> REPO["Repository 스트리밍 읽기 / 원자적 쓰기 (storage.py)"]
    REPO --> FILES["JSONL 파일 4종 (./data)"]
    SVC --> FMT["표 폭 계산 및 정렬 (formatter.py)"]
    FMT --> OUT["표준 출력 (stdout)"]
```

### 7-2. 파일이 깨지지 않게 저장하는 절차 (임시 파일 교체 방식)

원본 파일을 바로 덮어쓰지 않고 임시 파일에 먼저 완성한 뒤 한 번에 교체하여, 중간에 오류가 나더라도 기존 데이터를 그대로 지키는 과정입니다.

```mermaid
flowchart TD
    START["저장 요청 (write)"] --> TMP["같은 폴더에 임시 파일 생성 (NamedTemporaryFile)"]
    TMP --> LOOP["제너레이터에서 검증된 행을 한 줄씩 기록"]
    LOOP --> CHECK{"중간에 검증 또는 I/O 오류 발생?"}
    CHECK -- "예" --> DEL["finally: 임시 파일 삭제 (unlink)"]
    DEL --> KEEP["기존 JSONL 파일 바이트 단위 보존 + 종료 코드 1"]
    CHECK -- "아니오" --> SYNC["flush() 및 os.fsync()로 디스크 반영"]
    SYNC --> REPLACE["os.replace(임시파일, 원본파일)"]
    REPLACE --> DONE["저장 완료 + 종료 코드 0"]
```

### 7-3. 핵심 코드별 역할과 작동 원리

#### (1) 거래 데이터 구조와 입력값 검사 — `budget_app/models.py`

- **역할**: 외부에서 들어온 원시 문자열을 정규화(`strip`)하고 날짜·월·양수 금액·반복 일자·카테고리 존재 여부를 검증한 뒤 `Transaction` 또는 `RecurringRule` 객체를 생성합니다.
- **입력 / 출력**: `fields: Mapping[str, Any]`, `categories: set[str]` → 검증된 `Transaction` 인스턴스 (오류 시 `ValueError`).

```python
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
```

#### (2) 파일을 한 줄씩 읽고 안전하게 덮어쓰기 (`yield` · 임시 파일 교체) — `budget_app/storage.py`

- **역할**: `read()`는 JSONL 파일을 한 줄씩 읽어 `yield`하고, 손상된 줄이 있으면 파일명과 줄 번호를 포함한 `ValueError`를 발생시킵니다. `write()`는 임시 파일에 전체 행을 기록하고 `fsync()` 후 `os.replace()`로 교체합니다.
- **핵심 동작**: `save_transaction`, `change`, `import_csv`는 `rows()` 제너레이터를 `write()`에 전달하므로, 검증 중 예외가 발생하면 `os.replace()`에 도달하지 못하고 `finally` 블록에서 임시 파일만 제거되어 기존 파일이 그대로 남습니다.

```python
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
```

#### (3) 메모리를 아끼며 최신순 목록·검색 정렬하기 (`heapq` · 임시 SQLite) — `budget_app/service.py`

- **`latest(limit)`**: `self.transactions()` 제너레이터를 순회하면서 `heapq.nlargest(limit, ...)`로 `(tx.date, index, tx)` 기준 상위 `limit`건만 유지합니다. `index`가 유일하므로 같은 날짜에서 나중에 저장된 거래가 먼저 선택됩니다.
- **`sorted_filtered_with_widths(**filters)`**: 필터를 통과한 거래를 임시 SQLite DB에 한 건씩 삽입하면서 각 열의 최대 표시 폭(`widths`)을 계산하고, `ORDER BY day DESC, seq DESC` 결과를 제너레이터로 한 건씩 `yield`합니다. 순회가 끝나거나 예외가 나면 `finally`에서 DB 연결을 닫고 임시 폴더를 정리합니다.

```python
def latest(self, limit: int) -> list[Transaction]:
    return [
        item[2]
        for item in heapq.nlargest(limit, ((tx.date, index, tx) for index, tx in enumerate(self.transactions())))
    ]
```

#### (4) 반복 내역의 짧은 달 날짜 맞추기와 중복 생성 막기 — `budget_app/service.py`

- **역할**: `apply_recurring(month)`는 `calendar.monthrange(year, month_num)[1]`로 해당 월의 마지막 날짜를 구해 `min(rule.day, last_day)`로 날짜를 보정합니다. 예컨대 `day=31` 규칙을 윤년 `2024-02`에 적용하면 `2024-02-29`로 생성됩니다.
- **중복 방지**: 이미 적용된 월은 `rule.applied_months`에 기록하여 같은 월에 `recurring apply`를 다시 실행해도 중복 거래를 만들지 않고 `skipped`로 집계합니다.

#### (5) 한글·영문 글자 너비를 맞춰 표 그리기 — `budget_app/formatter.py`

- **역할**: `display_width()`가 전각 문자(`F`, `W`)는 2칸, 반각 문자는 1칸으로 폭을 계산하고, `pad_cell()`이 좌측 또는 우측(금액·순위·일자) 정렬 공백을 채웁니다.

```python
def display_width(text: str) -> int:
    width = 0
    for ch in text:
        width += 2 if unicodedata.east_asian_width(ch) in ('F', 'W') else 1
    return width
```

#### (6) 오류 처리와 시간 측정을 공통으로 적용하는 데코레이터 — `budget_app/decorators.py`

- **`@errors`**: `HANDLED_ERRORS`(`ValueError, OSError, EOFError, KeyboardInterrupt, KeyError, TypeError, csv.Error`)를 한 곳에서 잡아 스택트레이스를 억제하고 `[오류] <원인>\n[힌트] <안내>` 형식으로 `stderr` 출력 후 종료 코드 `1`을 반환합니다.
- **`@timed`**: `main()`뿐 아니라 `Service.import_csv()`, `Service.backup()`에도 공통 훅으로 재사용 적용했습니다. `BUDGET_TIMING=1`일 때만 `time.perf_counter()`로 구간별 소요 시간(`[시간] <함수명>: <ms>`)을 `stderr`에 출력합니다.

#### (7) CSV 오류 행 건너뛰기(부분 성공)와 전체 취소(`-strict`) — `budget_app/service.py`

- **`import_csv(source, strict=False) -> ImportResult`**: 필수 헤더가 없으면 즉시 `ValueError`로 중단합니다. 데이터 행은 순차 검증하여 기본 모드에서는 유효 행을 원자적 저장하고 오류 행은 `skipped` 집계와 `errors` 목록에 행 번호별로 누적해 `ImportResult(imported, skipped, errors)`로 반환합니다. `strict=True`(`-strict`)면 첫 오류 행에서 예외를 발생시켜 전체 롤백합니다.

---

## 8. 실행 과정 및 결과

아래 출력은 임시 저장 폴더에서 `budget_app`을 순서대로 실행하여 확인한 실제 결과입니다(실행 경로 중 임시 디렉터리 경로만 `<data-dir>`로 표시했습니다).

### 8-1. 프로그램을 껐다 다시 켜도 데이터가 남아 있는지 확인

서로 다른 CLI 프로세스로 실행해 프로세스 종료 후에도 JSONL 파일에서 데이터가 그대로 복원되는지 확인한 실제 출력입니다. (`tests/test_cli.py`의 `test_persistence_across_restart`에서도 자동 검증합니다.)

```text
# [프로세스 #1~2] 카테고리·거래 저장 후 프로세스 종료
$ python -m budget_app category add food
[완료] food
(종료 코드: 0)

$ python -m budget_app add
날짜(YYYY-MM-DD): 2024-03-10
타입(income/expense): expense
카테고리: food
금액(양수): 12000
메모(선택): 저녁 식사
태그(쉼표 구분): 외식
[저장 완료] id=ba1fe24a9ce14d999bb2370c96eb910b
(종료 코드: 0)

# [프로세스 #3] 새 프로세스로 재실행 후 목록 비교 — 동일 ID·내용 유지 확인
$ python -m budget_app list -limit 5
ID                               | DATE       | TYPE    | CATEGORY | AMOUNT | MEMO      | TAGS
---------------------------------+------------+---------+----------+--------+-----------+-----
ba1fe24a9ce14d999bb2370c96eb910b | 2024-03-10 | expense | food     | 12,000 | 저녁 식사 | 외식
(종료 코드: 0)

# 예산 미설정 상태의 summary 출력 및 사용 중 카테고리 삭제 차단 확인
$ python -m budget_app summary -month 2024-03 -top 3
총 수입: 0원
총 지출: 12000원
잔액: -12000원
예산: 미설정
지출 TOP 3
RANK | CATEGORY |   AMOUNT
-----+----------+---------
   1 | food     | 12,000원
(종료 코드: 0)

$ python -m budget_app category remove food
[오류] 거래에서 사용하는 카테고리입니다
[힌트] 입력값, 파일 형식과 접근 권한을 확인하세요.
(종료 코드: 1)
```

### 8-2. 카테고리가 없을 때 입력 막기 및 카테고리·거래 등록

```text
$ python -m budget_app add
[오류] 등록된 카테고리가 없습니다. category add로 먼저 등록하세요
[힌트] 입력값, 파일 형식과 접근 권한을 확인하세요.
(종료 코드: 1)

$ python -m budget_app category add food
[완료] food
$ python -m budget_app category add salary
[완료] salary
$ python -m budget_app category add rent
[완료] rent
$ python -m budget_app category list
- food
- rent
- salary

$ python -m budget_app add
날짜(YYYY-MM-DD): 2024-01-15
타입(income/expense): expense
카테고리: food
금액(양수): 15000
메모(선택): 점심 식사
태그(쉼표 구분): meal,직장
[저장 완료] id=c093d2f2c6ac4c0991158aedb8adc959
```

### 8-3. 목록 조회, 조건 검색, 수정, 예산 및 월별 요약

```text
$ python -m budget_app list -limit 5
ID                               | DATE       | TYPE    | CATEGORY |    AMOUNT | MEMO      | TAGS      
---------------------------------+------------+---------+----------+-----------+-----------+-----------
902724509bad46448fcd8390d0057ab4 | 2024-01-25 | income  | salary   | 3,000,000 | 1월 급여  | 정기      
c093d2f2c6ac4c0991158aedb8adc959 | 2024-01-15 | expense | food     |    15,000 | 점심 식사 | meal, 직장

$ python -m budget_app search -from 2024-01-01 -to 2024-01-31 -category food -q 점심 -tag meal
ID                               | DATE       | TYPE    | CATEGORY | AMOUNT | MEMO      | TAGS      
---------------------------------+------------+---------+----------+--------+-----------+-----------
c093d2f2c6ac4c0991158aedb8adc959 | 2024-01-15 | expense | food     | 15,000 | 점심 식사 | meal, 직장

$ python -m budget_app update -id c093d2f2c6ac4c0991158aedb8adc959 -amount 18000 -memo "점심 특선"
[완료] c093d2f2c6ac4c0991158aedb8adc959

$ python -m budget_app budget set -month 2024-01 -amount 15000
[저장 완료] 2024-01 예산 15000원

$ python -m budget_app budget list
MONTH   |   BUDGET
--------+---------
2024-01 | 15,000원

$ python -m budget_app summary -month 2024-01 -top 3
총 수입: 3000000원
총 지출: 18000원
잔액: 2982000원
예산: 15000원 (사용률 120.0%)
경고: 예산 초과
지출 TOP 3
RANK | CATEGORY |   AMOUNT
-----+----------+---------
   1 | food     | 18,000원
```

### 8-4. CSV 가져오기(부분 성공·전체 취소), 반복 내역, 백업, 시간 측정 및 종료 코드

```text
# 1) 정상 CSV 내보내기 및 가져오기
$ python -m budget_app export -out <data-dir>/jan.csv -month 2024-01
[완료] <data-dir>/jan.csv (2 records)

$ python -m budget_app import -from <data-dir>/jan.csv
[완료] imported=2, skipped=0

# 2) 오류 행이 섞인 mixed.csv: -strict 전체 롤백 vs 기본 부분 성공 + 오류 목록 출력
$ python -m budget_app import -from <data-dir>/mixed.csv -strict
[오류] CSV 3행: 금액은 양수 정수여야 합니다
[힌트] 입력값, 파일 형식과 접근 권한을 확인하세요.
(종료 코드: 1 — 기존 transactions.jsonl 바이트 단위 보존)

$ python -m budget_app import -from <data-dir>/mixed.csv
[완료] imported=2, skipped=2
[건너뛴 행 목록]
- CSV 3행: 금액은 양수 정수여야 합니다
- CSV 4행: 등록되지 않은 카테고리입니다. category add로 먼저 등록하세요
(종료 코드: 0)

# 3) 반복 내역 등록·조회·말일 보정 적용·중복 방지
$ python -m budget_app recurring add -day 31 -type expense -category rent -amount 500000 -memo 월세 -tags 고정,주거
[저장 완료] recurring_id=b278b763d72f44beb6f13acc3399a1c6

$ python -m budget_app recurring list
ID                               |  DAY | TYPE    | CATEGORY |  AMOUNT | MEMO | TAGS      
---------------------------------+------+---------+----------+---------+------+-----------
b278b763d72f44beb6f13acc3399a1c6 | 31일 | expense | rent     | 500,000 | 월세 | 고정, 주거

$ python -m budget_app recurring apply -month 2024-02
[완료] 2024-02 반복 내역 적용: created=1, skipped=0

$ python -m budget_app recurring apply -month 2024-02
[완료] 2024-02 반복 내역 적용: created=0, skipped=1

$ python -m budget_app list -limit 5
ID                               | DATE       | TYPE    | CATEGORY |    AMOUNT | MEMO      | TAGS      
---------------------------------+------------+---------+----------+-----------+-----------+-----------
2ef96e964b8b48f4bd025cdb7a72fdfa | 2024-02-29 | expense | rent     |   500,000 | 월세      | 고정, 주거
22db6dc2c1e3493cae0ac56e42dec7a4 | 2024-01-25 | income  | salary   | 3,000,000 | 1월 급여  | 정기      
902724509bad46448fcd8390d0057ab4 | 2024-01-25 | income  | salary   | 3,000,000 | 1월 급여  | 정기      
834d8e2523014e589d1d54c87bc9f029 | 2024-01-15 | expense | food     |    18,000 | 점심 특선 | meal, 직장
c093d2f2c6ac4c0991158aedb8adc959 | 2024-01-15 | expense | food     |    18,000 | 점심 특선 | meal, 직장

# 4) 타임스탬프 백업 + @timed 공통 데코레이터 구간별 출력 (BUDGET_TIMING=1)
$ BUDGET_TIMING=1 python -m budget_app backup
[백업 완료] <data-dir>/backups/backup-20261231-160114.zip (4 files)
[시간] Service.backup: 21.4ms
[시간] main: 29.5ms
(종료 코드: 0)

# 5) 오류별 종료 코드 확인 (도메인 오류: 1 / 인자 문법 오류: 2)
$ python -m budget_app delete -id not-found
[오류] 없는 데이터입니다
[힌트] 입력값, 파일 형식과 접근 권한을 확인하세요.
(종료 코드: 1)

$ python -m budget_app summary
[오류] the following arguments are required: -month/--month
[힌트] -help로 사용법을 확인하세요.
(종료 코드: 2)
```

### 8-5. 자동 통합 테스트 실행 결과

```text
test_bonus_backup_recurring_and_table_alignment (test_cli.CliTests.test_bonus_backup_recurring_and_table_alignment) ... ok
test_import_partial_success_strict_rollback_and_export (test_cli.CliTests.test_import_partial_success_strict_rollback_and_export) ... ok
test_invalid_input_exit_codes_options_and_help (test_cli.CliTests.test_invalid_input_exit_codes_options_and_help) ... ok
test_lifecycle_and_report (test_cli.CliTests.test_lifecycle_and_report) ... ok
test_persistence_across_restart (test_cli.CliTests.test_persistence_across_restart) ... ok

----------------------------------------------------------------------
Ran 5 tests in 18.033s

OK
```

---

## 9. 예상 평가 질문과 답변

### Q1. JSON 대신 JSONL 형식을 선택한 이유는 무엇인가요?
- **정답**: 한 줄이 하나의 독립된 레코드이기 때문에 파일 전체를 메모리에 올리지 않고 줄 단위로 스트리밍(`yield`) 처리할 수 있기 때문입니다.
- **핵심 설명**: 일반 JSON 배열은 파일 끝의 `]`까지 전체를 파싱해야 레코드를 읽을 수 있습니다. JSONL은 `for line in stream:`으로 한 줄씩 `json.loads()`를 호출할 수 있어 대용량 데이터에서 메모리 사용량을 크게 줄일 수 있으며, 손상된 줄의 행 번호도 정확히 보고할 수 있습니다.

### Q2. `Repository.read()`에서 리스트를 반환하지 않고 `yield` 제너레이터를 사용한 이유는 무엇이며, 리스트 반환으로 바꾸면 어떤 변화가 생기나요?
- **정답**: 호출 시점에 필요한 레코드만 하나씩 읽어 메모리를 절약하기 위해서입니다. 리스트 반환으로 바꾸면 `list`, `search`, `summary`를 실행할 때마다 전체 거래가 메모리에 한꺼번에 적재됩니다.
- **핵심 설명**: 현재 `Service.latest(limit)`는 `yield` 스트림을 `heapq.nlargest`에 바로 연결해 상위 `limit`건만 메모리에 유지합니다. 만약 `read()`가 `list[dict]`를 반환하면 `limit=5`를 조회해도 거래가 20만 건일 때 20만 건 전체를 메모리에 올린 뒤 5건을 뽑게 됩니다.

### Q3. `list`는 `heapq.nlargest`를 쓰고, `search`는 임시 SQLite 파일을 사용한 차이는 무엇인가요?
- **정답**: `list`는 출력 건수가 `limit`으로 제한되지만, `search`는 조건에 일치하는 전체 건수를 최신순으로 출력해야 하기 때문입니다.
- **핵심 설명**: `list`는 최대 `limit`개만 힙에 보관하면 되므로 `O(limit)` 메모리로 충분합니다. 반면 `search`는 결과 건수 상한이 없으므로 Python 리스트로 정렬하면 메모리가 무제한 증가할 수 있습니다. 임시 SQLite 파일에 삽입하고 `ORDER BY day DESC, seq DESC`로 디스크 정렬한 뒤 다시 스트리밍 출력하면 Python 힙 메모리를 일정하게 유지할 수 있습니다.

### Q4. `Repository.write()`에서 `os.replace()` 대신 원본 파일을 `open(target, 'w')`로 바로 덮어쓰면 어떤 문제가 발생하나요?
- **정답**: 쓰기 도중 입력 검증 오류나 입출력 오류가 발생하면 기존 파일 내용이 비워지거나 일부만 기록된 상태로 손상됩니다.
- **핵심 설명**: 예를 들어 `import` 시 2번째 행은 정상이고 3번째 행의 금액이 `0`일 때, 원본 파일을 직접 열어 쓰면 이미 기존 데이터가 지워진 뒤 실패합니다. 임시 파일에 모든 행을 기록·검증·`fsync()`한 뒤 마지막에 `os.replace()`로 교체하면 3번째 행에서 예외가 발생해도 원본 `transactions.jsonl`은 1바이트도 변하지 않습니다.

### Q5. 데코레이터(`@errors`, `@timed`)를 적용한 이유와 `functools.wraps`의 역할은 무엇인가요?
- **정답**: 예외 처리·종료 코드 반환과 실행 시간 측정을 각 명령 로직에서 분리해 중복을 없애고 일관성을 유지하기 위해서입니다. `functools.wraps`는 래핑된 함수가 원본 함수의 `__name__`, `__doc__` 등 메타데이터를 유지하게 합니다.
- **핵심 설명**: `@errors`가 `main()` 바깥을 감싸기 때문에 어떤 명령에서 `ValueError`나 `OSError`가 발생해도 스택트레이스가 노출되지 않고 `[오류]`와 `[힌트]` 형식, 종료 코드 `1`로 통일됩니다.

### Q6. `models.py`에서 타입 힌트를 작성했는데도 `valid_date()`, `positive()` 같은 검증 함수를 따로 둔 이유는 무엇인가요?
- **정답**: Python의 타입 힌트는 정적 분석과 문서화를 위한 표기이며 실행 시점에 값을 자동으로 검사하거나 거부하지 않기 때문입니다.
- **핵심 설명**: 터미널 `input()`과 CSV 파일의 값은 모두 문자열로 들어옵니다. `2024-02-30`처럼 형식은 비슷하지만 존재하지 않는 날짜나 `0`, 음수 금액은 런타임 검증 함수에서 명시적으로 검사해 `ValueError`를 발생시켜야 저장소 오염을 막을 수 있습니다.

### Q7. `formatter.py`에서 `str.ljust()` 대신 `unicodedata.east_asian_width()`를 사용한 이유는 무엇인가요?
- **정답**: 터미널에서 한글은 2칸을 차지하지만 `len()`과 `str.ljust()`는 글자 수 1개로 계산해 한글과 영문이 섞인 표의 열이 어긋나기 때문입니다.
- **핵심 설명**: `display_width()`가 동아시아 전각 문자(`F`, `W`)를 2칸으로 계산해 필요한 공백 수만 정확히 채우므로, 외부 라이브러리 없이도 헤더·구분선·데이터 행의 시각적 폭이 일치합니다.

### Q8. 반복 내역에서 `day=31`인 규칙을 2월에 적용하면 오류가 나지 않고 어떻게 처리되나요? 또 같은 월에 두 번 적용하면 어떻게 되나요?
- **정답**: `calendar.monthrange(year, month)`로 해당 월의 마지막 날짜를 구해 `min(31, last_day)`로 보정하므로 윤년 `2024-02`에는 `2024-02-29`로 생성됩니다. 같은 월에 두 번 적용하면 `applied_months`에 기록된 월을 확인해 중복 생성하지 않고 건너뜁니다(`skipped`).
- **핵심 설명**: 달력에 없는 날짜(`2024-02-31`)로 인한 `ValueError`와 실수로 명령을 두 번 실행했을 때 발생하는 중복 거래 등록을 모두 방지합니다.

### Q9. 구현 및 테스트 중 Windows 환경에서 발생한 오류와 해결 방법은 무엇인가요?
- **정답**: `backup()`에서 `os.fsync()`를 읽기 전용(`rb`) 파일에 호출했을 때 `[Errno 9] Bad file descriptor`가 발생했고, 임시 SQLite 연결이 닫히지 않은 상태에서 임시 폴더 정리가 실패하는 문제가 있었습니다.
- **핵심 설명**: 백업 ZIP 작성 시 `NamedTemporaryFile(mode='wb', delete=False)`의 쓰기 스트림을 `ZipFile`에 직접 전달해 같은 쓰기 핸들에서 `flush()`와 `os.fsync()`를 수행하도록 수정했고, SQLite 연결은 `closing()` 또는 제너레이터의 `finally` 블록에서 반드시 `db.close()` 후 임시 디렉터리를 정리하도록 수정했습니다.

### Q10. 이전 미션(E1-2 파이썬 기초 퀴즈 게임)의 저장 방식과 이번 B2-1의 저장 방식은 어떻게 발전했나요?
- **정답**: E1-2는 단일 `state.json` 파일을 통째로 읽고 쓰며 `.bak` 복사본으로 복구하는 구조였지만, B2-1은 4개 JSONL 파일로 분리하고 `yield` 스트리밍 읽기, 제한 메모리 정렬, 임시 파일 `fsync` + `os.replace` 원자적 교체, 타임스탬프 ZIP 백업으로 발전했습니다.
- **핵심 설명**: E1-2 README에서도 단일 JSON 전체 재작성 방식이 데이터 증가 시 메모리·성능 한계가 있음을 기록했는데, B2-1에서 제너레이터 스트리밍과 디스크 정렬, 원자적 교체를 직접 구현해 그 한계를 해결했습니다.

---

## 10. 학습 내용 요약 및 다음 미션과의 연결

### 핵심 요약

- **구조**: `models` / `storage` / `service` / `formatter` / `decorators` / `__main__` 6개 모듈로 책임을 분리하고 전 모듈에 타입 힌트를 적용했습니다.
- **안전성**: 4개 JSONL 파일 분리, 입력 사전 검증, 임시 파일 + `fsync` + `os.replace` 원자적 교체, CSV 부분 성공 집계·`-strict` 전체 롤백, 타임스탬프 ZIP 백업으로 예외 상황에서도 기존 데이터를 보존합니다.
- **효율성과 확장성**: `yield` 제너레이터 스트리밍, `heapq.nlargest`(10만 건 기준 피크 메모리 99.93% 절감), 임시 SQLite 디스크 정렬(99.60% 절감), `@errors`/`@timed` 공통 데코레이터, 한글 폭 보정 표 포맷터를 표준 라이브러리만으로 구현하고 5개 CLI 통합 테스트로 검증했습니다.

### 다음 미션으로 이어지는 학습 포인트

1. **팀 협업(B2-2)**: 계층별로 분리된 모듈과 자동 CLI 테스트를 기준으로 역할 분담, 브랜치 병합, 회귀 검증을 수행합니다.
2. **저장소·파일 시스템 심화(B5-1 ~ B5-3)**: 이번 미션의 JSONL, 스트리밍, 원자적 교체, 백업 개념을 인덱싱·데이터 정리·파일 변경 이력 관리로 확장합니다.
3. **웹 백엔드 서비스(B6-1 ~ B6-3)**: 콘솔 `Service`–`Repository` 구조를 HTTP API 라우터와 관계형 데이터베이스(SQLite/PostgreSQL) 기반 서비스로 발전시킵니다.
