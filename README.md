# LiveKlass Data Pipeline

온라인 교육 플랫폼(강의 판매 웹 서비스)을 가정하고, 유저 이벤트를 생성한 이후에 저장, 집계, 시각화하는 데이터 파이프라인입니다.

온라인 교육 플랫폼으로 가정한 이유는 LiveKlass의 실무 맥락과 자연스럽게 연결된다고 생각하여 결정했습니다.

## 실행 방법

필요한 도구는 `Docker`와 `Docker Compose`입니다.

**macOS**
```bash
brew install --cask docker
```

**Linux (Ubuntu/Debian)**
```bash
sudo apt-get update && sudo apt-get install -y docker.io docker-compose-plugin
```

**Windows**
```bash
winget install Docker.DockerDesktop
```

설치 후 아래 명령어로 실행합니다.

```bash
git clone https://github.com/swkim0911/liveklass-data-pipeline.git
cd liveklass-data-pipeline
docker compose up --build
```

실행하면 다음 순서로 자동 동작합니다.

1. MySQL 컨테이너 기동
2. 이벤트 생성 → JSONL 파일 저장 (`data/events.jsonl`)
3. MySQL 적재
4. 차트 이미지 생성 (`output/charts/`)

### 프로젝트 구조

```
liveklass-data-pipeline/
├── generate_events.py        # 이벤트 생성기
├── load_events_to_mysql.py   # MySQL 적재 스크립트
├── visualize_results.py      # 차트 생성 스크립트
├── schema.sql                # 테이블 스키마
├── run_pipeline.sh           # 파이프라인 실행 스크립트
├── Dockerfile                # app 컨테이너 빌드 설정
├── docker-compose.yml        # 컨테이너 구성 및 실행 설정
├── requirements.txt          # Python 의존성 목록 (빌드 시 설치)
├── queries/                  # 집계 분석 SQL
├── data/                     # 생성된 이벤트 JSONL 파일
└── output/charts/            # 생성된 차트 이미지
```

## Step 1 이벤트 생성기 작성

### 이벤트 타입 정의

이벤트 타입은 온라인 교육 플랫폼의 주요 이벤트인 `구매`를 중심으로 선정했습니다. 강의 탐색부터 결제 완료까지의 흐름을 설명할 수 있는 주요 사용자 행동을 포함했고, 실제 서비스에서 발생할 수 있는 오류 상황도 함께 포함했습니다.

### 이벤트 타입 종류
#### `course_detail_view`
사용자가 강의 상세 페이지를 조회한 이벤트입니다.  
구매 이전 단계에서 사용자의 관심이 처음 드러나는 지점이라고 생각해 포함했습니다.

#### `preview_play`
사용자가 강의 미리보기 영상을 재생한 이벤트입니다.  
단순 페이지 조회와 달리, 미리보기 재생은 사용자가 구매를 적극적으로 고려하는 단계라고 보았습니다. 이 이벤트를 별도로 두어 "미리보기 후 구매"와 "바로 구매"의 결제율 차이를 비교하고, 이를 서비스 개선에 활용할 수 있도록 포함했습니다.

#### `purchase`
사용자가 결제를 완료한 이벤트입니다.  
강의 판매 서비스에서 가장 중요한 행동이며 최종 이벤트로 두었습니다.

#### `system_error`
사용자 여정 중 발생한 운영 이슈 이벤트입니다.  
예를 들어 강의 상세 콘텐츠 로드 실패, 미리보기 재생 시 타임아웃, 내부 서버 오류 등을 표현합니다.

### 필드 구성

이벤트 생성기에서 생성되는 데이터는 JSON 형태로 구성했습니다.

모든 이벤트에 공통으로 포함되는 필드입니다.

| 필드 | 설명 |
|---|---|
| `event_id` | 이벤트 고유 식별자 |
| `event_type` | 이벤트 종류 (`course_detail_view`, `preview_play`, `purchase`, `system_error`) |
| `event_time` | 이벤트 발생 시각 |
| `session_id` | 한 사용자의 연속된 이용 흐름을 묶는 식별자 |
| `user_id` | 이벤트를 발생시킨 사용자 식별자 |
| `course_id` | 이벤트가 발생한 강의 식별자 |

이벤트 타입별로 추가되는 필드입니다. 해당하지 않는 이벤트에서는 `null`로 저장됩니다.

| 필드 | 이벤트 타입 | 설명 |
|---|---|---|
| `page_stay_seconds` | `course_detail_view` | 강의 상세 페이지 체류 시간 (초) |
| `preview_watch_seconds` | `preview_play` | 미리보기 시청 시간 (초) |
| `price` | `purchase` | 결제 금액 |
| `error_code` | `system_error` | 오류 코드 |
| `error_stage` | `system_error` | 오류 발생 단계 |

### 구현 방식

한 사용자가 강의를 탐색하고 구매로 이어지는 흐름을 따라 이벤트를 순서 있게 생성합니다. 일부 흐름은 중간에 종료되거나 오류로 끝날 수 있습니다.

기본 흐름은 아래와 같습니다.

- `course_detail_view`
- `course_detail_view -> preview_play`
- `course_detail_view -> purchase`
- `course_detail_view -> preview_play -> purchase`
- `course_detail_view -> system_error`
- `course_detail_view -> preview_play -> system_error`

#### 전환 확률

단순히 이벤트 타입을 무작위로 선택하면 조회, 미리보기, 구매, 오류가 비슷한 비율로 생성됩니다. 실제 서비스에서는 상세 페이지 조회가 대부분을 차지하고 구매로 이어지는 비율은 매우 낮습니다. 이 차이를 반영해야 집계 결과가 의미를 가지기 때문에, 아래 벤치마크를 참고해 교육 서비스의 전환율 수준에 맞게 수치를 임의로 설정했습니다.

- `detail -> preview` : 40%
- `detail -> purchase` : 2%
- `preview -> purchase` : 7.5%
- `system_error` : 2.0%

##### 참고
- [Conversion Rate Benchmarks 2026: Industry and Channel Data](https://www.digitalapplied.com/blog/conversion-rate-benchmarks-2026-industry-channel)

#### 생성 규모

기본 생성량은 다음과 같습니다.

- `5,000`개의 사용자 흐름

하나의 사용자 흐름은 "한 사용자가 하나의 강의에 대해 상세 페이지를 확인하고, 미리보기 또는 구매로 이어질 수 있는 과정"으로 정의합니다.

현재 설정한 전환 확률을 기준으로 하면, 상세 페이지 조회 이벤트는 `5,000`건 생성되며 이 중 약 `2,000`건은 미리보기 재생으로 이어집니다. 구매 이벤트는 미리보기 후 구매 약 `150`건, 상세 페이지에서 바로 구매하는 경우 약 `100`건으로, 전체 흐름 대비 구매 전환율은 약 5% 수준이 되도록 설계했습니다.

### 설계 의도

강의 판매 서비스에서 분석 관점에 의미 있는 이벤트 구성을 우선했습니다. 단순 조회로 끝나는 흐름, 미리보기를 거치는 흐름, 바로 구매로 이어지는 흐름을 모두 표현할 수 있도록 이벤트 타입을 구성했고, 미리보기 여부가 구매에 영향을 주는지 비교할 수 있는 구조로 설계했습니다. 오류 이벤트는 실제 서비스에서 반드시 발생하는 상황을 반영하기 위해 포함했습니다.

## Step 2 로그 저장

### 스키마 설명

이벤트 생성 단계의 JSON 필드를 그대로 컬럼으로 매핑해, 하나의 `events` 테이블에 저장합니다.

#### ERD

```text
events
+----------------------------+
| event_id (PK)              |
| event_type                 |
| event_time                 |
| session_id                 |
| user_id                    |
| course_id                  |
| page_stay_seconds          |
| preview_watch_seconds      |
| price                      |
| error_code                 |
| error_stage                |
+----------------------------+
```

공통 컬럼은 모든 이벤트에 대해 동일하게 저장하고, 이벤트별 상세 값은 필요한 경우에만 채우는 방식으로 구성합니다.

- `course_detail_view` 이벤트
  - `page_stay_seconds`
- `preview_play` 이벤트
  - `preview_watch_seconds`
- `purchase` 이벤트
  - `price`
- `system_error` 이벤트
  - `error_code`, `error_stage`

이 구조를 선택한 이유는 다음과 같습니다.

- 이벤트 로그는 한 번 기록되면 수정하지 않는 append-only 특성을 가집니다. 데이터 수정이 발생하지 않기 때문에 정규화가 주로 해결하고자 하는 갱신 이상 문제가 생길 여지가 없습니다. 또한 각 이벤트는 다른 비즈니스 엔티티와 독립적으로 삽입할 수 있습니다. 특정 도메인 데이터(예: 아직 이벤트가 발생하지 않은 신규 강의)가 별도로 존재하지 않아도 이벤트 로그는 언제든 기록할 수 있어, 삽입 이상 문제가 발생하지 않습니다.
- 모든 이벤트를 단일 테이블에 두면 여러 이벤트 타입을 함께 다루는 분석(예: 미리보기를 본 사용자 중 구매 비율)을 단일 쿼리로 처리할 수 있습니다.

`event_type`, `(session_id, event_type)` 컬럼에 인덱스를 추가하는 것도 고려했지만, 현재 데이터 규모에서는 효과가 미비해 추가하지 않았습니다.

### DB 선택

이벤트 저장소는 관계형 DB를 선택했습니다. 조사해보니 행동 이벤트 로그는 실제 서비스에서 BigQuery, Redshift 같은 데이터 웨어하우스나 S3 + Parquet 파일 기반으로 저장하는 경우가 많다는 걸 알게 됐습니다. 다만 이번 과제는 SQL 집계와 Docker 앱+DB 구성이 요구사항에 포함되어 있고 데이터 규모도 작아 관계형 DB가 적합하다고 판단했습니다.

관계형 DB 중에서는 `MySQL`을 선택했습니다. 어떤 RDBMS가 이 시나리오에 특히 유리한지 기술적 기준을 찾아봤습니다. PostgreSQL은 윈도우 함수 등 복잡한 분석 쿼리에 강하고, MariaDB는 MySQL 호환을 유지하면서 일부 쿼리 최적화가 더 적극적으로 이루어진다는 걸 알게 됐습니다. 다만 이 과제의 규모와 GROUP BY, COUNT 수준의 쿼리에서는 세 DB 사이에 실질적인 차이를 찾기 어려웠습니다. 기술적 차별점을 찾기 어려웠기 때문에, 운영 관점에서 국내 웹 서비스에서 널리 사용되어 레퍼런스가 풍부한 MySQL을 선택했습니다. 데이터 규모가 커지고 복잡한 분석이 필요해지면 PostgreSQL이나 DuckDB 같은 분석에 특화된 엔진으로의 전환을 고려할 수 있습니다.

## Step 3 데이터 집계 분석

이번 과제에서는 설계한 이벤트와 필드를 바탕으로 서비스 개선에 활용할 수 있는 분석 쿼리를 선택했습니다.

선택한 분석은 다음과 같습니다.

- `이벤트 타입별 발생 횟수`
  - 생성된 데이터가 의도한 분포대로 만들어졌는지 확인하기 위한 기본 집계입니다.
- `상세 조회 대비 미리보기 재생 및 구매 전환`
  - 강의 상세 페이지 조회 이후 미리보기와 구매가 얼마나 발생하는지 확인하기 위한 분석입니다.
- `직접 구매와 미리보기 후 구매 비교`
  - 미리보기를 거친 구매와 바로 구매한 흐름을 비교해 현재 서비스 가설이 데이터에 어떻게 반영되는지 확인하기 위한 분석입니다.
- `에러 이벤트 비율 및 오류 단계별 발생 횟수`
  - 전체 이벤트 중 오류가 차지하는 비율과, 어떤 단계에서 오류가 주로 발생하는지 확인하기 위한 분석입니다.

분석 SQL은 `queries/` 폴더에 정리했습니다.

- `queries/event_type_counts.sql`
- `queries/funnel_conversion.sql`
- `queries/purchase_path_comparison.sql`
- `queries/error_analysis.sql`

## Step 4 Docker로 실행 가능하게 만들기

`docker compose up --build` 한 번으로 전체 파이프라인이 자동으로 동작하도록 두 개의 컨테이너로 구성했습니다.

- `mysql`
  - 이벤트를 저장하는 MySQL 데이터베이스 컨테이너입니다.
- `app`
  - `run_pipeline.sh`를 통해 이벤트 생성(`generate_events.py`) → MySQL 적재(`load_events_to_mysql.py`) → 차트 생성(`visualize_results.py`) 순서로 실행되는 애플리케이션 컨테이너입니다.

app 컨테이너가 MySQL보다 먼저 실행되면 DB 연결에 실패하기 때문에, `healthcheck`와 `depends_on: condition: service_healthy`를 사용해 MySQL이 완전히 준비된 뒤에 app이 시작되도록 했습니다.

이벤트 데이터(`data/`)와 차트 이미지(`output/charts/`)는 `volumes`로 호스트 디렉토리에 마운트해, 컨테이너가 종료된 후에도 결과를 확인할 수 있도록 했습니다.

## Step 5 결과 시각화

집계 결과는 Python 기반 차트 생성 방식으로 시각화했습니다. 차트 안의 라벨은 이미지 가독성을 위해 짧은 영어 표현으로 두고, 각 차트가 의미하는 내용은 README에서 한국어로 설명하는 방식으로 정리했습니다.

생성되는 차트 이미지는 `output/charts/` 경로에 저장됩니다.

- `event_type_counts.png`
  - 어떤 이벤트가 가장 많이 발생했는지 확인합니다.
- `funnel_conversion.png`
  - 상세 페이지 조회 이후 미리보기 재생과 구매로 얼마나 이어졌는지 확인합니다.
- `purchase_path_comparison.png`
  - 구매 완료 건 중 미리보기를 본 뒤 구매한 경우와 바로 구매한 경우를 비교합니다.
- `error_stage_counts.png`
  - 전체 이벤트 중 오류 비율과 단계별 발생 건수를 함께 확인합니다.

## 선택 과제 B. AWS 아키텍처
<div align="center">
  <img src="docs/aws-architecture.png" width="400">
</div>

### 사용 서비스 및 선택 이유

**ECS Fargate**:
파이프라인을 컨테이너 단위로 패키징해 실행하는 서비스입니다. 컨테이너가 실행되는 동안만 비용이 발생하고, 서버를 직접 프로비저닝하거나 관리할 필요가 없기 때문에 선택했습니다.

**RDS MySQL**:
MySQL을 관리형으로 제공하는 서비스입니다. 백업, 장애 복구, 버전 업그레이드를 자동으로 처리해주기 때문에 선택했습니다.

**S3**:
이벤트 생성기가 만든 JSONL 파일을 저장하는 오브젝트 스토리지입니다. 파이프라인 실행이 끝난 뒤에도 원본 데이터를 영구적으로 보관할 수 있고, 별도 서버 없이 대용량 파일을 저장할 수 있기 때문에 선택했습니다.

**CloudWatch**:
ECS 태스크의 실행 로그를 자동으로 수집하는 모니터링 서비스입니다. ECS와 기본적으로 통합되어 있어 별도 설정 없이 파이프라인의 실행 결과와 오류를 확인할 수 있기 때문에 선택했습니다.

**QuickSight**:
RDS에 직접 연결해 집계 결과를 인터랙티브 대시보드로 시각화하는 BI 서비스입니다. 별도의 시각화 코드를 작성하지 않아도 RDS 데이터를 바로 조회하고 차트로 표현할 수 있기 때문에 선택했습니다.

### 서비스 역할 차이

**ECS Fargate**는 파이프라인을 실제로 실행하는 주체입니다. 나머지 서비스들이 데이터를 저장하거나 관찰하는 역할이라면, ECS Fargate만 이벤트 생성부터 적재까지 처리합니다.

**RDS**와 **S3**는 둘 다 저장소지만 대상이 다릅니다. RDS는 구조화된 이벤트 데이터를 테이블로 저장해 SQL로 집계하고 조회하기 위한 저장소이고, S3는 JSONL 파일처럼 파일 형태 그대로 보관하는 저장소입니다.

**CloudWatch**는 실행하거나 저장하는 역할이 아니라, 다른 서비스들이 어떻게 동작했는지 기록하고 모니터링하는 역할입니다.

**QuickSight**는 RDS에 저장된 데이터를 읽어 시각화하는 마지막 단계입니다. ECS Fargate가 생성하고 RDS가 저장한 데이터를 관리자가 보기 좋은 형태로 표현합니다.

### 설계에서 가장 고민한 부분

파이프라인 실행 방법으로는 EC2, Lambda, ECS Fargate를 검토했습니다. EC2는 파이프라인이 실행되지 않는 시간에도 서버가 계속 켜져 있어야 해서 제외했습니다. Lambda는 처리 자체가 불가능한 건 아니지만, 짧고 빈번한 이벤트 처리를 전제로 설계된 서비스입니다. 이 파이프라인처럼 데이터를 생성하고 적재하는 일괄 처리 작업과는 설계 의도가 맞지 않아 제외했습니다. ECS Fargate는 컨테이너 단위로 실행할 수 있고, 실행 시간 제한이 없으며, 서버 관리도 필요 없어 최종 선택했습니다.
