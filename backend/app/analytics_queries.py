"""Aggregate queries used by product_analytics on the same read-only snapshot."""

# The demo heuristic matches audit_deployment. Old accounts default to UNKNOWN.
SCOPE = """
WITH demo AS (
    SELECT DISTINCT b.id FROM businesses b
    JOIN memberships m ON m.business_id=b.id JOIN users u ON u.id=m.user_id
    WHERE b.slug IN ('demo','baseline','seed-check')
      AND u.email IN ('admin@example.com','owner@example.com','staff@example.com','customer@example.com')
), people AS (
    SELECT id, role, created_at, analytics_origin FROM users u
    WHERE analytics_origin <> 'INTERNAL'
      AND (NOT :verified OR analytics_origin='VERIFIED_EXTERNAL')
      AND (:testing OR analytics_origin <> 'TEST/SYNTHETIC')
      AND NOT EXISTS (SELECT FROM memberships m JOIN demo ON demo.id=m.business_id
                      WHERE m.user_id=u.id)
), shops AS (
    SELECT b.id, b.creator_id, b.created_at, b.first_published_at, b.published, b.pilot_group,
           p.analytics_origin
    FROM businesses b LEFT JOIN people p ON p.id=b.creator_id
    WHERE (NOT :verified OR p.id IS NOT NULL) AND b.id NOT IN (SELECT id FROM demo) AND (b.creator_id IS NULL OR p.id IS NOT NULL)
      AND NOT EXISTS (
        SELECT FROM memberships m WHERE m.business_id=b.id AND m.role='admin'
        AND NOT EXISTS (SELECT FROM people WHERE people.id=m.user_id)
      )
)
"""

ACTIVITY = """
, daily AS (
    SELECT d.user_id, d.day, d.occurred_at FROM product_daily d JOIN people p ON p.id=d.user_id
    WHERE (:testing OR NOT d.synthetic) AND d.occurred_at < :cutoff
), cohort AS (
    SELECT p.id, (p.created_at AT TIME ZONE 'Asia/Almaty')::date AS d0,
           array_agg(d.day) AS days
    FROM people p LEFT JOIN daily d ON d.user_id=p.id AND d.occurred_at>=p.created_at
    WHERE p.role IN ('admin','customer') AND p.created_at >= greatest(:lo,:since)
          AND p.created_at < least(:hi,:cutoff)
    GROUP BY p.id,p.created_at
)
SELECT n, count(c.id) AS eligible, count(*) FILTER (WHERE d0+n=ANY(days)) AS returned
FROM (VALUES(1),(7),(14),(30)) t(n) LEFT JOIN cohort c ON d0+n < :today GROUP BY n ORDER BY n
"""

ENGAGEMENT = """
SELECT count(DISTINCT user_id) FILTER (WHERE occurred_at>=:lo AND occurred_at<:hi) AS active_users,
       count(DISTINCT user_id) FILTER (WHERE day=:anchor-1) AS dau,
       count(DISTINCT user_id) FILTER (WHERE day>=:anchor-7 AND day<:anchor) AS wau,
       count(DISTINCT user_id) FILTER (WHERE day>=:anchor-30 AND day<:anchor) AS mau
FROM product_daily d JOIN people p ON p.id=d.user_id
WHERE (:testing OR NOT d.synthetic) AND occurred_at < :cutoff
"""

VISITS = """
, visits AS (
    SELECT v.* FROM product_visits v
    WHERE v.viewed_at < :cutoff AND (:testing OR NOT v.synthetic)
      AND (v.business_id IS NULL OR v.business_id IN (SELECT id FROM shops))
      AND (v.viewer_id IS NULL OR v.viewer_id IN (SELECT id FROM people))
      AND (v.registered_id IS NULL OR v.registered_id IN (SELECT id FROM people))
      AND (v.booking_id IS NULL OR v.booking_id IN (SELECT id FROM facts))
)
"""

ACQUISITION = """
, visitors AS (
    SELECT visitor, min(viewed_at) AS first_view,
           (array_agg(source ORDER BY viewed_at,journey))[1] AS channel,
           min(started_at) AS first_start, min(p.created_at) AS registered,
           count(*) FILTER (WHERE viewed_at>=:lo AND viewed_at<:hi) AS views
    FROM visits LEFT JOIN people p ON p.id=registered_id AND p.created_at>=viewed_at
    GROUP BY visitor
), cohort AS (
    SELECT *, first_view>=:lo AND first_view<:hi AS fresh FROM visitors
)
SELECT coalesce(sum(views),0)::bigint AS page_views, count(*) FILTER (WHERE views>0) AS visitors,
       count(*) FILTER (WHERE fresh) AS acquired,
       count(*) FILTER (WHERE fresh AND channel='direct') AS direct,
       count(*) FILTER (WHERE fresh AND channel='campaign') AS campaign,
       count(*) FILTER (WHERE fresh AND channel='referral') AS referral,
       count(*) FILTER (WHERE fresh AND channel='unknown') AS unknown,
       count(*) FILTER (WHERE fresh AND first_view+:week<=:cutoff) AS reg_base,
       count(*) FILTER (WHERE fresh AND first_view+:week<=:cutoff
           AND registered<first_view+:week) AS registrations,
       count(*) FILTER (WHERE fresh AND first_view+:day<=:cutoff) AS start_base,
       count(*) FILTER (WHERE fresh AND first_view+:day<=:cutoff
           AND first_start<first_view+:day) AS starts
FROM cohort
"""

CONVERSIONS = """
, eligible AS (
    SELECT p.id, min(f.created_at) AS first_booking, p.created_at
    FROM people p LEFT JOIN facts f ON p.id=f.customer_user_id AND f.created_at>=p.created_at
    WHERE p.role='customer' AND p.created_at>=:lo AND p.created_at<:hi
      AND p.created_at+:week<=:cutoff GROUP BY p.id,p.created_at
), attempts AS (
    SELECT v.journey, f.id FROM visits v LEFT JOIN facts f ON f.id=v.booking_id
        AND f.customer_user_id=v.viewer_id AND f.business_id=v.business_id
        AND f.created_at>=v.started_at AND f.created_at<v.started_at+:day
    WHERE v.started_at>=:lo AND v.started_at<:hi AND v.started_at+:day<=:cutoff
)
SELECT (SELECT count(*) FROM eligible) AS customers,
       (SELECT count(*) FROM eligible WHERE first_booking<created_at+:week) AS converted,
       count(*) AS attempts, count(id) AS booked FROM attempts
"""

CUSTOMER = """
, completions AS (
    SELECT id, max(created_at) OVER (
        PARTITION BY business_id,customer_user_id
    ) AS next_created
    FROM facts WHERE done IS NOT NULL AND done>=confirmation_at
), paths AS (
    SELECT v.journey, v.started_at, f.id,
           CASE WHEN f.payment_required_kzt=0 OR f.paid_at<=f.confirmation_at
                THEN f.confirmation_at END AS confirmation_at, f.done, c.next_created,
           f.payment_required_kzt>0 AS required, f.paid_at, f.mature
    FROM visits v LEFT JOIN facts f ON f.id=v.booking_id AND f.business_id=v.business_id
      AND f.customer_user_id=v.viewer_id AND f.created_at>=v.started_at
      AND f.created_at<v.started_at+:day
    LEFT JOIN completions c ON c.id=f.id
    WHERE v.page='booking' AND v.viewed_at>=:lo AND v.viewed_at<:hi
      AND v.viewed_at+:day+:day<=:cutoff
)
SELECT count(*) AS viewed, count(started_at) AS started, count(id) AS created,
       count(*) FILTER (WHERE required) AS required,
       count(*) FILTER (WHERE required AND paid_at<:cutoff) AS paid,
       count(*) FILTER (WHERE NOT mature) AS pending,
       count(confirmation_at) AS confirmed,
       count(*) FILTER (WHERE done>=confirmation_at) AS completed,
       count(*) FILTER (WHERE done>=confirmation_at AND next_created>done) AS repeated
FROM paths
"""

BUSINESS = """
, timeline AS (
    SELECT s.id, s.pilot_group, s.created_at, s.first_published_at, s.analytics_origin,
           f.id AS booking, f.created_at AS booked,
           CASE WHEN f.confirmation_at<=f.done THEN f.done END AS done,
           row_number() OVER (PARTITION BY s.id ORDER BY f.created_at,f.id) AS seq,
           min(f.done) FILTER (WHERE f.confirmation_at<=f.done) OVER (PARTITION BY s.id) AS activated
    FROM shops s LEFT JOIN facts f ON f.business_id=s.id AND f.created_at>=s.first_published_at
      AND (:testing OR s.pilot_group IS NULL OR f.customer_user_id IN
            (SELECT id FROM people WHERE analytics_origin='VERIFIED_EXTERNAL'))
    WHERE s.created_at>=:lo AND s.created_at<least(:hi,:cutoff)
      AND s.creator_id IS NOT NULL
), cohort AS (
    SELECT id, pilot_group, created_at, first_published_at, analytics_origin,
           min(booked) AS first_booking, min(done) FILTER (WHERE seq=1) AS first_done,
           activated, activated<created_at+:week AS fast,
           created_at+:week<=:cutoff AS mature,
           (activated AT TIME ZONE 'Asia/Almaty')::date+14<:today AS observed,
           bool_or((done AT TIME ZONE 'Asia/Almaty')::date -
                   (activated AT TIME ZONE 'Asia/Almaty')::date BETWEEN 7 AND 14) AS retained
    FROM timeline GROUP BY id,pilot_group,created_at,first_published_at,analytics_origin,activated
), pilots AS (
    SELECT pilot_group, count(*) FILTER (WHERE fast) AS activated,
           count(*) FILTER (WHERE fast AND observed AND retained) AS retained,
           bool_and(observed) FILTER (WHERE fast) AS ready
    FROM cohort WHERE pilot_group IS NOT NULL AND (:testing OR analytics_origin='VERIFIED_EXTERNAL')
    GROUP BY pilot_group HAVING count(*)=5 AND bool_and(mature)
      AND count(*)=(SELECT count(*) FROM businesses b WHERE b.pilot_group=cohort.pilot_group)
)
SELECT count(*) AS created, count(first_published_at) AS published, count(first_booking) AS booked,
       count(first_done) AS finished, count(activated) AS activated,
       count(*) FILTER (WHERE mature AND first_published_at<created_at+:week) AS path_published,
       count(*) FILTER (WHERE mature AND first_booking<created_at+:week) AS path_booked,
       count(*) FILTER (WHERE mature AND first_done<created_at+:week) AS path_fast,
       count(*) FILTER (WHERE mature AND first_done<created_at+:week AND observed) AS path_observed,
       count(*) FILTER (WHERE mature AND first_done<created_at+:week AND observed AND retained) AS path_retained,
       count(*) FILTER (WHERE mature) AS eligible,
       count(*) FILTER (WHERE mature AND fast) AS fast,
       count(*) FILTER (WHERE fast AND observed) AS observed,
       count(*) FILTER (WHERE fast AND observed AND retained) AS retained,
       avg(extract(epoch FROM first_booking-created_at)/3600)::float AS booking_hours,
       avg(extract(epoch FROM activated-created_at)/3600)::float AS completed_hours,
       (SELECT count(*) FROM shops WHERE first_published_at>=:lo AND first_published_at<:hi)
           AS published_in_period,
       (SELECT json_agg(json_build_array(activated,retained,ready)) FROM pilots) AS pilots
FROM cohort
"""
