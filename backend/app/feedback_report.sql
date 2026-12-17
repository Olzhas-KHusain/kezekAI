SELECT count(*) AS volume,
       avg(extract(epoch FROM first_response_at - f.created_at)/3600) AS response_hours,
       avg(extract(epoch FROM triaged_at - f.created_at)/3600) AS triage_hours,
       avg(extract(epoch FROM resolved_at - f.created_at)/3600) AS resolution_hours,
       count(first_response_at) AS responses, count(triaged_at) AS triaged,
       count(resolved_at) AS resolutions,
       count(issue_number)::numeric / nullif(count(*),0) AS conversion,
       count(resolved_at)::numeric / nullif(count(*),0) AS resolved,
       count(verified_at)::numeric / nullif(count(resolved_at),0) AS verified,
       count(coalesce(closed_at, dismissed_at))::numeric / nullif(count(*),0) AS closed
FROM product_feedback f LEFT JOIN users u ON f.author_id = u.id
WHERE f.created_at >= :start AND f.created_at < :end
  AND coalesce(u.analytics_origin, 'UNKNOWN') = :origin
