-- 이벤트 타입별 발생 횟수를 집계해 생성된 데이터의 분포를 확인한다.
SELECT
  event_type,
  COUNT(*) AS event_count
FROM events
GROUP BY event_type
ORDER BY event_count DESC;
