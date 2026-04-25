from __future__ import annotations

import argparse
import json
import random
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path


COURSES = [
    {"course_id": "course_stock_001", "price": 52600},
    {"course_id": "course_python_001", "price": 89000},
    {"course_id": "course_excel_001", "price": 39000},
    {"course_id": "course_marketing_001", "price": 61000},
    {"course_id": "course_design_001", "price": 74000},
]

# flow 필드: 오류가 어느 단계에서 발생할 수 있는지를 명시
# "detail" → 상세 페이지 단계, "preview" → 미리보기 단계, "any" → 어느 단계에서나 발생 가능
ERROR_CASES = [
    {"error_code": "CONTENT_LOAD_FAIL", "error_stage": "detail_load", "flow": "detail"},
    {"error_code": "PREVIEW_TIMEOUT",   "error_stage": "preview_play", "flow": "preview"},
    {"error_code": "INTERNAL_ERROR",    "error_stage": "internal",     "flow": "any"},
]


@dataclass(frozen=True)
class GenerationConfig:
    num_flows: int = 5000          # 생성할 사용자 흐름 수
    preview_rate: float = 0.40     # 상세 조회 후 미리보기로 이동할 확률
    direct_purchase_rate: float = 0.02    # 미리보기 없이 바로 구매할 확률
    preview_purchase_rate: float = 0.075  # 미리보기 후 구매로 이어질 확률
    error_rate: float = 0.02       # 각 단계에서 오류가 발생할 확률
    num_users: int = 1200          # 전체 사용자 풀 크기
    start_time: datetime = datetime(2026, 4, 22, 9, 0, 0, tzinfo=UTC)
    time_window_hours: int = 12    # 이벤트가 분산될 시간 범위


def build_event(
    event_type: str,
    event_time: datetime,
    session_id: str,
    user_id: str,
    course_id: str,
    *,
    page_stay_seconds: int | None = None,
    preview_watch_seconds: int | None = None,
    price: int | None = None,
    error_code: str | None = None,
    error_stage: str | None = None,
) -> dict:
    return {
        "event_id": f"evt_{uuid.uuid4().hex[:12]}",
        "event_type": event_type,
        "event_time": event_time.isoformat(),
        "session_id": session_id,
        "user_id": user_id,
        "course_id": course_id,
        "page_stay_seconds": page_stay_seconds,
        "preview_watch_seconds": preview_watch_seconds,
        "price": price,
        "error_code": error_code,
        "error_stage": error_stage,
    }


def random_base_time(config: GenerationConfig, rng: random.Random) -> datetime:
    # 12시간 범위 안에서 이벤트 시작 시각을 랜덤하게 선택
    seconds = rng.randint(0, config.time_window_hours * 3600 - 1)
    return config.start_time + timedelta(seconds=seconds)


def generate_flow(
    index: int,
    config: GenerationConfig,
    rng: random.Random,
) -> list[dict]:
    """한 사용자의 한 번 이용 흐름에서 발생하는 이벤트 목록을 생성한다."""
    session_id = f"sess_{index:06d}"
    user_id = f"user_{rng.randint(1, config.num_users):05d}"
    course = rng.choice(COURSES)
    course_id = course["course_id"]
    price = course["price"]
    base_time = random_base_time(config, rng)

    events: list[dict] = []

    # 모든 흐름은 강의 상세 페이지 조회에서 시작
    detail_stay_seconds = rng.randint(20, 240)
    events.append(
        build_event(
            "course_detail_view",
            base_time,
            session_id,
            user_id,
            course_id,
            page_stay_seconds=detail_stay_seconds,
        )
    )

    # rng.random()은 0 이상 1 미만의 난수를 생성한다.
    # 이 값이 error_rate(0.02)보다 작을 확률은 2%이므로,
    # 약 2%의 흐름이 여기서 오류로 종료된다.
    if rng.random() < config.error_rate:
        error = rng.choice(ERROR_CASES)
        events.append(
            build_event(
                "system_error",
                base_time + timedelta(seconds=rng.randint(2, 25)),
                session_id,
                user_id,
                course_id,
                error_code=error["error_code"],
                error_stage=error["error_stage"],
            )
        )
        return events

    # 오류가 없는 흐름 중 2%는 미리보기 없이 바로 구매로 이어진다.
    if rng.random() < config.direct_purchase_rate:
        events.append(
            build_event(
                "purchase",
                base_time + timedelta(seconds=rng.randint(5, 45)),
                session_id,
                user_id,
                course_id,
                price=price,
            )
        )
        return events

    # 오류도 없고 바로 구매도 없는 흐름 중 40%는 미리보기로 이동합니다.
    if rng.random() < config.preview_rate:
        preview_time = base_time + timedelta(seconds=rng.randint(5, 90))
        preview_watch_seconds = rng.randint(10, 180)
        events.append(
            build_event(
                "preview_play",
                preview_time,
                session_id,
                user_id,
                course_id,
                preview_watch_seconds=preview_watch_seconds,
            )
        )

        # 미리보기 단계에서 발생할 수 있는 오류만 필터링
        if rng.random() < config.error_rate:
            preview_error_cases = [
                case for case in ERROR_CASES if case["flow"] in ("preview", "any")
            ] or ERROR_CASES
            error = rng.choice(preview_error_cases)
            events.append(
                build_event(
                    "system_error",
                    preview_time + timedelta(seconds=rng.randint(1, 20)),
                    session_id,
                    user_id,
                    course_id,
                    error_code=error["error_code"],
                    error_stage=error["error_stage"],
                )
            )
            return events

        # 미리보기를 본 사용자 중 7.5%가 구매로 이어진다.
        if rng.random() < config.preview_purchase_rate:
            events.append(
                build_event(
                    "purchase",
                    preview_time + timedelta(seconds=rng.randint(15, 120)),
                    session_id,
                    user_id,
                    course_id,
                    price=price,
                )
            )

    return events


def generate_events(config: GenerationConfig, seed: int) -> list[dict]:
    # seed를 고정해 동일한 입력에서 항상 같은 데이터가 생성되도록 한다.
    rng = random.Random(seed)
    events: list[dict] = []

    for index in range(1, config.num_flows + 1):
        events.extend(generate_flow(index, config, rng))

    # 이벤트 시각 기준으로 정렬해 시간 순서를 보장한다.
    events.sort(key=lambda event: (event["event_time"], event["session_id"], event["event_type"]))
    return events


def write_jsonl(events: list[dict], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as file:
        for event in events:
            file.write(json.dumps(event, ensure_ascii=True) + "\n")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate LiveKlass sample events.")
    parser.add_argument(
        "--output",
        default="data/events.jsonl",
        help="Path to the output JSONL file.",
    )
    parser.add_argument(
        "--num-flows",
        type=int,
        default=5000,
        help="Number of user flows to generate.",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for reproducible generation.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = GenerationConfig(num_flows=args.num_flows)
    events = generate_events(config, seed=args.seed)
    output_path = Path(args.output)
    write_jsonl(events, output_path)
    print(f"Generated {len(events)} events from {config.num_flows} user flows.")
    print(f"Output written to: {output_path}")


if __name__ == "__main__":
    main()
