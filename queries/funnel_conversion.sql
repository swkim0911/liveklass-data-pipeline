-- 강의 상세 페이지 조회를 기준으로 미리보기와 구매의 전환율을 계산한다.
SELECT
  COUNT(CASE WHEN event_type = 'course_detail_view' THEN 1 END) AS detail_views,
  COUNT(CASE WHEN event_type = 'preview_play' THEN 1 END) AS preview_plays,
  COUNT(CASE WHEN event_type = 'purchase' THEN 1 END) AS purchases,
  ROUND(
    COUNT(CASE WHEN event_type = 'preview_play' THEN 1 END) * 100.0
    / NULLIF(COUNT(CASE WHEN event_type = 'course_detail_view' THEN 1 END), 0),
    2
  ) AS preview_rate,
  ROUND(
    COUNT(CASE WHEN event_type = 'purchase' THEN 1 END) * 100.0
    / NULLIF(COUNT(CASE WHEN event_type = 'course_detail_view' THEN 1 END), 0),
    2
  ) AS purchase_rate
FROM events;
