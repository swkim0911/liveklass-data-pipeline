-- 전체 이벤트 중 오류 이벤트의 비율을 계산한다.
SELECT
  ROUND(
    COUNT(CASE WHEN event_type = 'system_error' THEN 1 END) * 100.0 / COUNT(*),
    2
  ) AS error_event_ratio
FROM events;

-- 오류가 발생한 단계별 건수를 집계한다.
SELECT
  COALESCE(error_stage, 'unknown') AS error_stage,
  COUNT(*) AS error_count
FROM events
WHERE event_type = 'system_error'
GROUP BY error_stage
ORDER BY error_count DESC;
