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

## 이벤트 타입 정의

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

## 필드 구성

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

## 구현 방식

이벤트는 서로 독립적으로 생성하지 않고, 한 사용자가 강의를 탐색하고 구매를 시도하는 흐름을 따라 순서 있게 생성합니다. 즉, 강의 상세 페이지 조회를 시작으로 미리보기 재생이나 바로 구매로 이어질 수 있으며, 일부 흐름에서는 중간에 종료되거나 오류 이벤트가 발생할 수 있도록 구성했습니다.

기본 흐름은 아래와 같습니다.

- `course_detail_view`
- `course_detail_view -> preview_play`
- `course_detail_view -> purchase`
- `course_detail_view -> preview_play -> purchase`
- `course_detail_view -> system_error`
- `course_detail_view -> preview_play -> system_error`

### 전환 확률

이벤트 생성 시 아래 확률을 기준으로 사용자 흐름을 구성합니다.

- `detail -> preview` : 40%
- `detail -> purchase` : 2%
- `preview -> purchase` : 7.5%
- `system_error` : 2.0%

이 값들은 실제 서비스 데이터를 반영한 값은 아니며, 과제 목적상 **현실적인 차이를 표현하기 위한 단순 모델**입니다.

모든 사용자는 `course_detail_view`에서 시작하며, 일부는 `preview_play`로 이동하고 일부는 바로 구매로 이어지도록 구성했습니다. 구매로 이어지지 않은 경우에는 상세 페이지 단계 또는 미리보기 단계에서 흐름이 종료되며, 일부 세션은 예외적으로 `system_error`로 종료되도록 설정했습니다.

#### 참고 사이트
- [Conversion Rate Benchmarks 2026: Industry and Channel Data](https://www.digitalapplied.com/blog/conversion-rate-benchmarks-2026-industry-channel)

### 생성 규모

기본 생성량은 다음과 같습니다.

- `5,000`개의 사용자 흐름

하나의 사용자 흐름은 “한 사용자가 하나의 강의에 대해 상세 페이지를 확인하고, 미리보기 또는 구매로 이어질 수 있는 과정”으로 정의합니다.

현재 설정한 전환 확률을 기준으로 하면, 상세 페이지 조회 이벤트는 `5,000`건 생성되며 이 중 약 `2,000`건은 미리보기 재생으로 이어집니다. 구매 이벤트는 미리보기 후 구매 약 `150`건, 상세 페이지에서 바로 구매하는 경우 약 `100`건으로 예상할 수 있으며, 오류 이벤트는 전체 흐름 중 약 `100`건 수준으로 생성될 수 있습니다.

이벤트 흐름과 분포를 확인하고, 이후 저장과 집계, 시각화 단계로 확장할 수 있도록 이 정도 규모로 설정했습니다.

## 설계 의도

이번 Step 1에서는 다음 기준을 우선했습니다.

- 현실성: 강의 판매 서비스에서 일어날 법한 행동 흐름을 단순화
- 분석 가치: 조회, 미리보기, 구매, 오류 간 관계를 분석할 수 있도록 설계
- 구현 난이도: 과도한 기술 도입 없이 Python으로 명확하게 구현 가능
- 확장성: 이후 저장, 집계, 시각화 단계로 자연스럽게 이어질 수 있는 구조 유지

즉, 이벤트 종류를 많이 늘리기보다 **작지만 설명 가능하고 분석 가능한 퍼널 데이터**를 만드는 데 집중했습니다.

## 구현 원칙

- Python으로 구현
- 사용자 이용 흐름을 반영한 이벤트 생성 로직 사용
- 확률값과 상수는 별도 설정값으로 관리
- 이벤트 생성 로직과 출력 로직 분리
- 단순하고 유지보수 가능한 구조 유지
- 이후 DB 적재를 고려해 구조화된 데이터 형태로 출력

## 이후 단계

Step 1 이후에는 아래 순서로 확장할 예정입니다.

- Step 2: 구조화된 저장소 적재
- Step 3: 분석 쿼리 작성
- Step 4: 시각화
- Step 5: `docker compose up` 한 번으로 전체 실행 가능하도록 통합
