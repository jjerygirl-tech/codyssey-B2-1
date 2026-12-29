# 나만의 용돈 기입장 프로그램 (AI 올인원 B2-1)

Python 3.10 이상과 표준 라이브러리만 사용하는 파일 기반 콘솔 가계부입니다.  
예외 상황에서도 기존 데이터를 안전하게 보존하고, 제너레이터 스트리밍·데코레이터 분리·타입 힌트·모듈화 구조를 적용했습니다.

## 실행 환경 및 방법

- 요구 환경: Python 3.10 이상 (외부 패키지 불필요)
- 이 저장소 루트에서 `python -m budget_app <command> [options]` 형식으로 실행합니다.
- 모든 명령은 `-help`(또는 `--help`)를 지원하며, 옵션 표기는 `-`를 기본으로 `--`도 함께 허용합니다.
- `-data-dir` 옵션은 명령 앞뒤 어디서나 지정할 수 있습니다(기본값: `./data`).

```sh
# 도움말
python -m budget_app -help
python -m budget_app summary -help

# 1. 카테고리 관리 (초기 실행 시 카테고리 먼저 등록)
python -m budget_app category add food
python -m budget_app category add salary
python -m budget_app category add rent
python -m budget_app category list
python -m budget_app category remove food

# 2. 거래 추가 (대화형) / 목록 / 검색
python -m budget_app add
python -m budget_app list -limit 10
python -m budget_app search -from 2024-01-01 -to 2024-01-31 -category food -type expense -q 점심 -tag meal

# 3. 거래 수정 (옵션 방식 고정) / 삭제
python -m budget_app update -id 거래ID -amount 15000 -memo 점심
python -m budget_app delete -id 거래ID

# 4. 예산 설정·조회 / 월별 요약
python -m budget_app budget set -month 2024-01 -amount 500000
python -m budget_app budget list
python -m budget_app budget get -month 2024-01
python -m budget_app summary -month 2024-01 -top 3

# 5. CSV 내보내기 / 가져오기
python -m budget_app export -out export.csv -month 2024-01
python -m budget_app export -out jan.csv -from 2024-01-01 -to 2024-01-31
python -m budget_app import -from export.csv

# 6. 보너스: 타임스탬프 백업 / 반복 내역
python -m budget_app backup
python -m budget_app backup -out-dir ./my-backups
python -m budget_app recurring add -day 25 -type income -category salary -amount 3000000 -memo 월급 -tags 정기
python -m budget_app recurring list
python -m budget_app recurring apply -month 2024-02
python -m budget_app recurring remove -id 반복ID

# 데이터 폴더 지정 및 실행 시간 측정(stderr)
python -m budget_app -data-dir ./other-data category list
BUDGET_TIMING=1 python -m budget_app list -limit 5
```

## 동작 정책

- **빈 카테고리 처리 (안 B)**: 초기 실행 시 카테고리가 비어 있으면 `add` 및 `recurring add`를 즉시 차단하고 `category add`를 먼저 실행하도록 안내합니다.
- **카테고리 삭제 보호**: 거래 내역이나 반복 내역에서 참조 중인 카테고리는 삭제할 수 없습니다.
- **거래 수정 방식 (안 A 고정)**: `update`는 `-id`와 수정할 필드를 옵션으로 지정하는 방식입니다.
- **정렬 기준**: `list`, `search`, `export`는 날짜 최신순으로 출력하며, 같은 날짜는 나중에 저장된 거래를 먼저 표시합니다.
- **오류 처리**: 스택트레이스 대신 `[오류]` 원인과 `[힌트]` 해결 방법을 `stderr`로 출력하고 `0`이 아닌 종료 코드를 반환합니다.

## 저장 파일 위치 및 형식

기본 저장 폴더 `./data`(또는 `-data-dir` 지정 경로)에 UTF-8 JSONL(한 줄당 JSON 객체 1건) 파일 4개를 자동 생성하여 영구 저장합니다.

| 파일 | 역할 |
| --- | --- |
| `transactions.jsonl` | 거래 내역 (`id`, `date`, `type`, `category`, `amount`, `memo`, `tags`) |
| `categories.jsonl` | 등록된 카테고리 목록 (`name`) |
| `budgets.jsonl` | 월별 예산 (`month`, `amount`) |
| `recurring.jsonl` | 반복 내역 규칙 및 적용 완료 월 (`id`, `day`, `type`, `category`, `amount`, `memo`, `tags`, `applied_months`) |

모든 쓰기(`add`, `update`, `delete`, `import`, `export`, `category`, `budget`, `recurring`, `backup`)는 대상 폴더의 임시 파일에 완성한 뒤 `fsync()`와 `os.replace()`로 원자적으로 교체합니다. 중간에 검증 오류나 I/O 실패가 발생하면 임시 파일을 정리하고 기존 파일을 그대로 보존합니다. (동시 프로세스 잠금은 제공하지 않으므로 한 번에 한 프로세스만 쓰기를 권장합니다.)

## import / export CSV 스키마

- 인코딩 및 형식: UTF-8 (`import` 시 UTF-8 BOM 허용), 헤더 포함
- 열 순서: `date,type,category,amount,memo,tags`

| column | required | 설명 |
| --- | --- | --- |
| `date` | Y | `YYYY-MM-DD` 형식의 유효한 날짜 |
| `type` | Y | `income` 또는 `expense` |
| `category` | Y | 사전에 등록된 카테고리 이름 |
| `amount` | Y | 양수 정수 |
| `memo` | N | 메모 문자열 |
| `tags` | N | 쉼표(`,`)로 구분한 문자열 (CSV 규칙에 따라 인용) |

- `export`는 `-month YYYY-MM` 또는 `-from YYYY-MM-DD -to YYYY-MM-DD` 조건 중 하나 이상이 필수입니다.
- `import`는 전체 행을 검증한 뒤 한 번에 원자적으로 반영하며, 유효하지 않은 행이 하나라도 있으면 기존 데이터를 변경하지 않습니다. 가져온 거래에는 새 UUID가 부여됩니다.

## 프로젝트 구조 및 설계

```text
budget_app/
├── __init__.py    # 패키지 메타데이터
├── __main__.py    # CLI 파서, 명령 라우팅, 데코레이터(@errors, @timed)
├── models.py      # 데이터 모델(Transaction, RecurringRule) 및 입력 검증
├── storage.py     # JSONL 파일 스트리밍 읽기(yield) 및 원자적 쓰기(Repository)
├── service.py     # 비즈니스 로직, 스트리밍 검색/요약, CSV 입출력, 백업/반복 내역
└── formatter.py   # 외부 라이브러리 없는 한글·영문 폭 보정 테이블 포맷터
tests/
└── test_cli.py    # 실제 CLI 프로세스 기반 통합 테스트
```

- **제너레이터 스트리밍**: `Repository.read()`와 `Service.transactions()`, `Service.filtered()`가 `yield`로 한 줄씩 처리합니다. `list`는 `heapq.nlargest`로 상위 `limit`건만 메모리에 유지하고, `search`와 `export`는 임시 SQLite 파일로 디스크 정렬하면서 열 폭을 계산한 뒤 스트리밍 출력합니다.
- **데코레이터 분리**: `@errors`가 공통 예외 처리·힌트 출력·종료 코드 매핑을, `@timed`가 `BUDGET_TIMING=1` 환경에서 실행 시간 측정을 담당합니다.
- **타입 힌트**: 전 모듈의 함수·메서드·데이터클래스에 타입 힌트를 적용해 계층 간 입출력 계약을 명확히 했습니다.

## 보너스 과제 구현 현황

1. **백업 기능 (`backup`)**: `backup-YYYYMMDD-HHMMSS.zip` 타임스탬프 아카이브를 생성해 4개 JSONL 파일을 원자적으로 백업합니다.
2. **반복 내역 기능 (`recurring`)**: `recurring add/list/remove/apply`로 반복 규칙을 관리하고, 특정 월에 거래를 자동 생성합니다(2월 등 짧은 달의 말일 자동 보정 및 동일 월 중복 생성 방지 포함).
3. **출력 포맷 테이블 정렬 (`formatter.py`)**: `unicodedata.east_asian_width`로 한글(2칸)과 영문/숫자(1칸) 폭을 계산해 외부 라이브러리 없이 열 정렬된 표를 출력합니다.
4. **저장 원자성 강화 (`storage.py`)**: `update`/`delete`를 포함한 모든 저장 작업에 임시 파일 + `fsync` + `os.replace` 원자적 교체를 적용했습니다.

## 테스트 실행

```sh
python -m unittest discover -s tests -v
```
