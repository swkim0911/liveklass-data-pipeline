from __future__ import annotations

import argparse
import json
import os
from datetime import datetime
from pathlib import Path

import mysql.connector


INSERT_SQL = """
INSERT INTO events (
    event_id,
    event_type,
    event_time,
    session_id,
    user_id,
    course_id,
    page_stay_seconds,
    preview_watch_seconds,
    price,
    error_code,
    error_stage
)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
"""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Load generated events into MySQL.")
    parser.add_argument(
        "--input",
        default="data/events.jsonl",
        help="Path to the input JSONL file.",
    )
    parser.add_argument(
        "--schema",
        default="schema.sql",
        help="Path to the schema SQL file.",
    )
    parser.add_argument(
        "--host",
        default=os.getenv("MYSQL_HOST", "127.0.0.1"),
        help="MySQL host.",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=int(os.getenv("MYSQL_PORT", "3306")),
        help="MySQL port.",
    )
    parser.add_argument(
        "--user",
        default=os.getenv("MYSQL_USER", "root"),
        help="MySQL user.",
    )
    parser.add_argument(
        "--password",
        default=os.getenv("MYSQL_PASSWORD", ""),
        help="MySQL password.",
    )
    parser.add_argument(
        "--database",
        default=os.getenv("MYSQL_DATABASE", "liveklass"),
        help="MySQL database name.",
    )
    parser.add_argument(
        "--init-schema",
        action="store_true",
        help="Create the events table from the schema file before loading.",
    )
    parser.add_argument(
        "--truncate",
        action="store_true",
        help="Delete existing rows in the events table before loading.",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=1000,
        help="Number of rows to insert per batch.",
    )
    return parser.parse_args()


def mysql_connection(args: argparse.Namespace) -> mysql.connector.MySQLConnection:
    # autocommit=False로 명시해 commit() 호출 전까지 변경 사항이 반영되지 않도록 한다.
    return mysql.connector.connect(
        host=args.host,
        port=args.port,
        user=args.user,
        password=args.password,
        database=args.database,
        autocommit=False,
    )


def apply_schema(cursor: mysql.connector.cursor.MySQLCursor, schema_path: Path) -> None:
    schema_sql = schema_path.read_text(encoding="utf-8")
    # 세미콜론 단위로 분리해 스키마 파일에 여러 SQL 구문이 있어도 순서대로 실행한다.
    for statement in schema_sql.split(";"):
        statement = statement.strip()
        if statement:
            cursor.execute(statement)


def parse_event(line: str) -> tuple:
    event = json.loads(line)
    # MySQL DATETIME은 타임존 정보를 저장하지 않으므로 tzinfo를 제거한 naive datetime으로 변환한다.
    event_time = datetime.fromisoformat(event["event_time"].replace("Z", "+00:00")).replace(
        tzinfo=None
    )
    # 이벤트 타입에 따라 존재하지 않을 수 있는 선택 필드는 get()으로 읽어 없으면 None을 반환한다.
    return (
        event["event_id"],
        event["event_type"],
        event_time,
        event["session_id"],
        event["user_id"],
        event["course_id"],
        event.get("page_stay_seconds"),
        event.get("preview_watch_seconds"),
        event.get("price"),
        event.get("error_code"),
        event.get("error_stage"),
    )


def batched_events(input_path: Path, batch_size: int) -> list[list[tuple]]:
    batches: list[list[tuple]] = []
    current: list[tuple] = []

    with input_path.open("r", encoding="utf-8") as file:
        for line in file:
            if not line.strip():
                continue
            current.append(parse_event(line))
            if len(current) >= batch_size:
                batches.append(current)
                current = []

    if current:
        batches.append(current)

    return batches


def main() -> None:
    args = parse_args()
    input_path = Path(args.input)
    schema_path = Path(args.schema)

    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    connection = mysql_connection(args)
    cursor = connection.cursor()

    try:
        if args.init_schema:
            apply_schema(cursor, schema_path)

        if args.truncate:
            cursor.execute("TRUNCATE TABLE events")

        inserted_rows = 0
        for batch in batched_events(input_path, args.batch_size):
            cursor.executemany(INSERT_SQL, batch)
            inserted_rows += len(batch)

        # 모든 배치가 성공한 뒤 한 번에 커밋해 부분 삽입이 남지 않도록 한다.
        connection.commit()
        print(f"Loaded {inserted_rows} events into MySQL database `{args.database}`.")
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()
        connection.close()


if __name__ == "__main__":
    main()
