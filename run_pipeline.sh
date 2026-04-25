#!/bin/sh
# 명령어가 실패하거나 선언되지 않은 변수를 사용하면 즉시 종료한다.
set -eu

echo "Generating events..."
python3 generate_events.py --output data/events.jsonl --num-flows "${NUM_FLOWS:-5000}" --seed "${SEED:-42}"

echo "Loading events into MySQL..."
python3 load_events_to_mysql.py \
  --input data/events.jsonl \
  --schema schema.sql \
  --init-schema \
  --truncate \
  --host "${MYSQL_HOST:-mysql}" \
  --port "${MYSQL_PORT:-3306}" \
  --user "${MYSQL_USER:-root}" \
  --password "${MYSQL_PASSWORD:-root}" \
  --database "${MYSQL_DATABASE:-liveklass}"

echo "Generating chart images..."
python3 visualize_results.py \
  --host "${MYSQL_HOST:-mysql}" \
  --port "${MYSQL_PORT:-3306}" \
  --user "${MYSQL_USER:-root}" \
  --password "${MYSQL_PASSWORD:-root}" \
  --database "${MYSQL_DATABASE:-liveklass}" \
  --output-dir output/charts

echo "Pipeline completed."
