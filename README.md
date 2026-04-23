# README 필수 항목
아래 3가지를 README에 반드시 포함하세요. 분량은 짧아도 됩니다.
1. 실행 방법
   - 필요한 도구, 설치 명령어, 실행 명령어를 순서대로 작성
2. 스키마 설명
   - 테이블을 이렇게 설계한 이유를 2~3줄로 설명
3. 구현하면서 고민한 점
   - 이떤 결정을 했는지, 왜 그렇게 했는지 자유롭게 작성 (잘 모르는 부분이 있었다면 어떻게 해결했는지도 좋습니다.) 
# LiveKlass Data Pipeline

온라인 교육 플랫폼(강의 판매 웹 서비스)을 가정하고, 유저 이벤트를 생성한 이후에 저장, 집계, 시각화하는 데이터 파이프라인입니다.

온라인 교육 플랫폼으로 가정한 이유는 LiveKlass의 실무 맥락과 자연스럽게 연결된다고 생각하여 결정했습니다.

## Step 1 이벤트 생성기 작성

### 이벤트 타입 정의

이벤트 타입은 온라인 교육 플랫폼의 주요 이벤트인 `구매`를 중심으로 선정했습니다. 이를 기준으로 강의 탐색부터 결제 완료까지의 흐름을 설명할 수 있는 주요 사용자 행동을 포함했고, 실제 서비스에서 발생할 수 있는 오류 상황도 함께 포함했습니다.

### 이벤트 타입 종류
#### `course_detail_view`
사용자가 강의 상세 페이지를 조회한 이벤트입니다.  
구매 이전 단계에서 사용자의 관심이 처음 드러나는 지점이라고 판단해 포함했습니다.

#### `preview_play`
사용자가 강의 미리보기 영상을 재생한 이벤트입니다.  
단순 조회보다 더 높은 관심을 보여주는 행동이며, 구매 가능성을 판단하는 데 의미가 있다고 생각해 포함했습니다.

#### `purchase`
사용자가 결제를 완료한 이벤트입니다.  
강의 판매 서비스에서 가장 중요한 결과 행동이므로 기준 이벤트로 두었습니다.

#### `system_error`
사용자 여정 중 발생한 운영 이슈 이벤트입니다.  
예를 들어 미리보기 재생 실패, 결제 요청 중 타임아웃, 내부 오류 등을 표현합니다.

`system_error`는 사용자 흐름 자체의 단계라기보다, 이용 과정에 영향을 줄 수 있는 예외 상황을 함께 확인하기 위해 포함했습니다.

### 필드 구성

이벤트 생성기에서 생성되는 데이터는 JSON 형태로 구성했습니다. 공통적으로 관리해야 하는 정보와 이벤트별로 달라지는 정보를 구분해, 각 필드의 의미가 드러나도록 구성했습니다.

모든 이벤트는 공통적으로 아래 정보를 가집니다.

- `event_id`
- `event_type`
- `event_time`
- `session_id`
- `user_id`
- `course_id`

생성 단계에서는 이 값을 `metadata`로 묶어, 이벤트 자체에 대한 기본 정보를 구분할 수 있도록 했습니다.

- `event_id`: 각 이벤트를 구분하기 위한 고유 식별자입니다.
- `event_type`: 이벤트의 종류를 나타내는 값입니다. 어떤 행동이 발생했는지 구분하기 위해 사용합니다.
- `event_time`: 이벤트가 발생한 시점을 나타내는 값입니다. 이벤트 순서와 시간 흐름을 확인하기 위해 포함했습니다.
- `session_id`: 한 사용자의 한 번의 이용 흐름을 묶기 위한 식별자입니다. 같은 사용자라도 이용 흐름이 달라지면 다른 값이 부여됩니다.
- `user_id`: 이벤트를 발생시킨 사용자를 식별하기 위한 값입니다. 사용자 단위의 행동 흐름을 추적하기 위해 포함했습니다.
- `course_id`: 어떤 강의에서 이벤트가 발생했는지 나타내는 값입니다. 강의별 조회, 미리보기, 구매를 구분하기 위해 포함했습니다.

이벤트별 상세 정보는 `event_data`에 따로 구성했습니다.

### `course_detail_view`

```json
{
  "metadata": {
    "event_id": "evt_0001",
    "event_type": "course_detail_view",
    "event_time": "2026-04-22T10:00:00Z",
    "session_id": "sess_001",
    "user_id": "user_101",
    "course_id": "course_python_basic"
  },
  "event_data": {
    "page_stay_seconds": 95
  }
}
```

- `page_stay_seconds`
강의 상세 페이지에 머문 시간을 확인합니다.

### `preview_play`

```json
{
  "metadata": {
    "event_id": "evt_0002",
    "event_type": "preview_play",
    "event_time": "2026-04-22T10:02:10Z",
    "session_id": "sess_001",
    "user_id": "user_101",
    "course_id": "course_python_basic"
  },
  "event_data": {
    "preview_watch_seconds": 42
  }
}
```

- `preview_watch_seconds`
미리보기 콘텐츠를 얼마나 시청했는지 확인합니다.

### `purchase`

```json
{
  "metadata": {
    "event_id": "evt_0003",
    "event_type": "purchase",
    "event_time": "2026-04-22T10:05:30Z",
    "session_id": "sess_001",
    "user_id": "user_101",
    "course_id": "course_python_basic"
  },
  "event_data": {
    "price": 49000
  }
}
```

- `price`
구매가 완료된 이벤트에서 실제 결제 금액을 확인합니다.

### `system_error`

```json
{
  "metadata": {
    "event_id": "evt_0004",
    "event_type": "system_error",
    "event_time": "2026-04-22T10:03:40Z",
    "session_id": "sess_001",
    "user_id": "user_101",
    "course_id": "course_python_basic"
  },
  "event_data": {
    "error_code": "PAYMENT_TIMEOUT",
    "error_stage": "payment_request"
  }
}
```

- `error_code`
어떤 오류가 발생했는지 구분합니다.
- `error_stage`
오류가 어느 단계에서 발생했는지 확인합니다.

### 구현 방식

이벤트는 서로 독립적으로 생성하지 않고, 한 사용자가 강의를 탐색하고 구매를 시도하는 흐름을 따라 순서 있게 생성합니다. 즉, 강의 상세 페이지 조회를 시작으로 미리보기 재생이나 바로 구매로 이어질 수 있으며, 일부 흐름에서는 중간에 종료되거나 오류 이벤트가 발생할 수 있도록 구성했습니다.

기본 흐름은 아래와 같습니다.

- `course_detail_view`
- `course_detail_view -> preview_play`
- `course_detail_view -> purchase`
- `course_detail_view -> preview_play -> purchase`
- `course_detail_view -> system_error`
- `course_detail_view -> preview_play -> system_error`

####  전환 확률

이벤트 생성 시 아래 확률을 기준으로 사용자 흐름을 구성합니다.

- `detail -> preview` : 40%
- `detail -> purchase` : 2%
- `preview -> purchase` : 7.5%
- `system_error` : 2.0%

이 값들은 실제 서비스 데이터를 반영한 값은 아니며, 과제 목적상 **현실적인 차이를 표현하기 위한 단순 모델**입니다.

모든 사용자는 `course_detail_view`에서 시작하며, 일부는 `preview_play`로 이동하고 일부는 바로 구매로 이어지도록 구성했습니다. 구매로 이어지지 않은 경우에는 상세 페이지 단계 또는 미리보기 단계에서 흐름이 종료되며, 일부 세션은 예외적으로 `system_error`로 종료되도록 설정했습니다.

##### 참고 사이트
- [Conversion Rate Benchmarks 2026: Industry and Channel Data](https://www.digitalapplied.com/blog/conversion-rate-benchmarks-2026-industry-channel)

#### 생성 규모

기본 생성량은 다음과 같습니다.

- `5,000`개의 사용자 흐름

하나의 사용자 흐름은 “한 사용자가 하나의 강의에 대해 상세 페이지를 확인하고, 미리보기 또는 구매로 이어질 수 있는 과정”으로 정의합니다.

현재 설정한 전환 확률을 기준으로 하면, 상세 페이지 조회 이벤트는 `5,000`건 생성되며 이 중 약 `2,000`건은 미리보기 재생으로 이어집니다. 구매 이벤트는 미리보기 후 구매 약 `150`건, 상세 페이지에서 바로 구매하는 경우 약 `100`건으로 예상할 수 있으며, 오류 이벤트는 전체 흐름 중 약 `100`건 수준으로 생성될 수 있습니다.

이벤트 흐름과 분포를 확인하고, 이후 저장과 집계, 시각화 단계로 확장할 수 있도록 이 정도 규모로 설정했습니다.

### 설계 의도

이번 Step 1에서는 다음 기준을 우선했습니다.

- 현실성: 강의 판매 서비스에서 일어날 법한 행동 흐름을 단순화
- 분석 가치: 조회, 미리보기, 구매, 오류 간 관계를 분석할 수 있도록 설계
- 구현 난이도: 과도한 기술 도입 없이 Python으로 명확하게 구현 가능
- 확장성: 이후 저장, 집계, 시각화 단계로 자연스럽게 이어질 수 있는 구조 유지

즉, 이벤트 종류를 많이 늘리기보다 **작지만 설명 가능하고 분석 가능한 퍼널 데이터**를 만드는 데 집중했습니다.

### 구현 원칙

- Python으로 구현
- 사용자 이용 흐름을 반영한 이벤트 생성 로직 사용
- 확률값과 상수는 별도 설정값으로 관리
- 이벤트 생성 로직과 출력 로직 분리
- 단순하고 유지보수 가능한 구조 유지
- 이후 DB 적재를 고려해 구조화된 데이터 형태로 출력

## Step 2 로그 저장

### DB 선택

이벤트 저장소는 관계형 DB를 사용합니다. 이벤트를 필드 단위의 컬럼으로 나누어 저장하면 이후 SQL 기반 집계와 시각화로 바로 연결하기 쉽고, 저장 구조도 더 명확하게 설명할 수 있기 때문입니다.

관계형 DB 중에서는 `MySQL`을 선택했습니다.

- 이벤트 로그 저장과 집계 쿼리에 필요한 기능을 충분히 제공합니다.
- Docker Compose 환경에서 비교적 단순하게 구성할 수 있습니다.
- 이후 AWS 환경으로 확장할 경우 `RDS MySQL`을 사용할 수 있고, 필요 시 `Aurora MySQL`로 이어질 수 있다는 점도 함께 고려했습니다.

### 스키마 설명

이벤트 생성 단계에서는 `metadata`와 `event_data`를 나눈 JSON 형태로 다루지만, 저장 단계에서는 하나의 `events` 테이블 컬럼으로 펼쳐 저장합니다. 이번 과제에서는 집계 쿼리와 시각화로 바로 이어지는 단순한 구조를 우선해, 단일 이벤트 로그 테이블을 사용하는 방식으로 설계했습니다.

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

#### `events` 테이블

- `event_id`
- `event_type`
- `event_time`
- `session_id`
- `user_id`
- `course_id`
- `page_stay_seconds`
- `preview_watch_seconds`
- `price`
- `error_code`
- `error_stage`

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

- 이번 과제에서 다루는 이벤트 종류가 많지 않기 때문에, 기본 집계와 분석 쿼리를 하나의 테이블 기준으로 단순하게 작성할 수 있다고 판단했습니다.
- 이벤트 로그의 필드는 가변성이 클 수 있어 처음에는 이벤트별 상세 테이블로 분리하는 방식도 고려했습니다. 다만 이벤트 수가 늘어날수록 테이블과 인덱스 관리 포인트가 함께 증가할 수 있어 현재 과제 범위에는 적합하지 않다고 보았습니다.
- 이벤트를 도메인별로 묶어 테이블을 나누는 방식도 고려했지만, 도메인 경계가 모호해질 수 있어 이후 관리와 개발 과정에서 오히려 혼란이 생길 수 있다고 판단했습니다.
- 따라서 현재 과제 범위에서는 단일 `events` 테이블로 시작하고, 이후 이벤트 유형이 늘어나면 `event_type`을 기준으로 상세 테이블을 분리할 수 있도록 확장 가능성을 열어두는 것이 더 현실적이라고 보았습니다.

## Step 3 데이터 집계 분석

이번 과제에서는 단순한 이벤트 개수 확인보다, 현재 서비스 가설과 사용자 흐름을 설명할 수 있는 분석을 우선했습니다. 시간대별 추이처럼 운영 모니터링에 가까운 지표보다는, 상세 조회 이후 미리보기와 구매로 어떻게 이어지는지, 그리고 오류가 어느 정도 발생하는지를 확인할 수 있는 쿼리를 선택했습니다.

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