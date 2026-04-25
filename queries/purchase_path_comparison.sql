-- 구매 세션 중 미리보기를 거친 경우와 바로 구매한 경우를 비교한다.
-- EXISTS로 같은 session_id 내에 preview_play 이벤트가 있는지 확인한다.
SELECT
  purchase_path,
  COUNT(*) AS purchase_count
FROM (
  SELECT
    p.session_id,
    CASE
      WHEN EXISTS (
        SELECT 1
        FROM events e
        WHERE e.session_id = p.session_id
          AND e.event_type = 'preview_play'
      ) THEN 'after_preview'
      ELSE 'direct_purchase'
    END AS purchase_path
  FROM events p
  WHERE p.event_type = 'purchase'
) t
GROUP BY purchase_path
ORDER BY purchase_count DESC;
