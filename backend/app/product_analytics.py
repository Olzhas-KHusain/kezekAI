"""Internal PostgreSQL snapshot for #130. No HTTP routes or raw identifiers."""
import argparse
import json
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app import analytics_queries as q, pricing
from app.config import settings
from app.db import SessionLocal

ZONE = ZoneInfo("Asia/Almaty")


def ratio(n, d):
    return {"numerator": n, "denominator": d, "pct": 100 * n / d if d else None}


def funnel(steps):
    """Each next count is a subset of the preceding participants."""
    first = previous = next(iter(steps.values()))
    result = {}
    for label, count in steps.items():
        if count is None or previous is None or first is None:
            result[label] = None
        else:
            result[label] = dict(count=count, step=ratio(count, previous),
                                 overall=ratio(count, first),
                                 drop_off=ratio(previous-count, previous))
        previous = count
    return result


def origins(db, params):
    result = dict.fromkeys(("TEST/SYNTHETIC", "INTERNAL", "UNKNOWN", "VERIFIED_EXTERNAL"), 0)
    for kind, count in db.execute(text("""
        SELECT CASE WHEN :testing THEN 'TEST/SYNTHETIC' ELSE analytics_origin END, count(*)
        FROM users WHERE created_at>=:lo AND created_at<least(:hi,:cutoff)
          AND role IN ('admin','customer') GROUP BY 1
    """), params):
        result[kind] = count
    return result


def extend(db, params, metrics):
    def one(query):
        return db.execute(text(query), params).mappings().one()

    covered = params["hi"] > params["since"]
    active = one(q.SCOPE + q.ENGAGEMENT)
    for name, days in (("dau", 1), ("wau", 7), ("mau", 30)):
        boundary = datetime.combine(params["anchor"]-timedelta(days=days), time(), ZONE)
        metrics[name] = active[name] if boundary >= params["since"] else None
    metrics["active_users"] = active.active_users if covered else None
    metrics["dau_mau"] = ratio(active.dau, active.mau) if metrics["mau"] is not None else None
    metrics["user_retention"] = {
        f"D{row.n}": ratio(row.returned, row.eligible)
        for row in db.execute(text(q.SCOPE + q.ACTIVITY), params)
    }
    acq = one(FACTS + q.VISITS + q.ACQUISITION)
    metrics.update(unique_visitors=acq.visitors if covered else None,
                   page_views=acq.page_views if covered else None,
                   new_visitors=acq.acquired if covered else None,
                   visitor_registration=ratio(acq.registrations, acq.reg_base),
                   visitor_start=ratio(acq.starts, acq.start_base))
    metrics["first_touch"] = {key: acq[key] for key in (
        "direct", "referral", "campaign", "unknown"
    )} if covered else None
    conversions = one(FACTS + q.VISITS + q.CONVERSIONS)
    metrics["booking_conversion"] = ratio(conversions.booked, conversions.attempts)
    metrics["registration_booking_7d"] = ratio(conversions.converted, conversions.customers)
    b = one(FACTS + q.BUSINESS)
    metrics.update(
        businesses_created=b.created if covered else None,
        businesses_published=b.published_in_period if covered else None,
        activated_businesses=b.activated if covered else None,
        activation_rate=ratio(b.activated, b.created),
        activation_7d=ratio(b.fast, b.eligible),
        activation_return_7_14=ratio(b.retained, b.observed),
        time_to_first_booking_hours=b.booking_hours,
        time_to_first_completed_hours=b.completed_hours,
    )
    pilots = [
        dict(activation=ratio(n, 5), four_of_five=n>=4,
             retention=ratio(r, n) if ready else None,
             sixty_percent=100*r>=60*n if ready and n else None)
        for n, r, ready in b.pilots or []
    ]
    business = dict(owner_registered=b.eligible, created=b.eligible, published=b.path_published,
                    first_booking=b.path_booked, first_completed=b.path_fast,
                    activated_7d=b.path_fast,
                    retained_7_14=b.path_retained if b.path_fast == b.path_observed else None)
    c = one(FACTS + q.VISITS + q.CUSTOMER)
    metrics["payment_if_required"] = ratio(c.paid, c.required)
    metrics["pending_in_funnel"] = c.pending
    customer = dict(viewed=c.viewed, started=c.started, created=c.created,
                    confirmed=None if c.pending else c.confirmed,
                    completed=None if c.pending else c.completed,
                    repeated=None if c.pending else c.repeated)
    return dict(customer=funnel(customer) if covered else None,
                business=funnel(business) if covered else None, pricing=None), pilots or None


def report(db, start: date, end: date, *, verified_only=False):
    if start >= end:
        raise ValueError("Начало должно предшествовать исключающей границе периода")
    now = datetime.now(ZONE)
    params = dict(lo=datetime.combine(start, time(), ZONE),
                  hi=datetime.combine(end, time(), ZONE), cutoff=now)
    if params["lo"] >= now:
        raise ValueError("Период ещё не начался")
    since = db.scalar(text("SELECT since FROM product_coverage"))
    params.update(verified=verified_only, start=start, end=end, today=now.date(), anchor=min(end, now.date()),
                  testing=settings.app_env == "test", since=since, day=timedelta(days=1),
                  week=timedelta(days=7))
    counts = db.execute(text(FACTS + SUMMARY), params).mappings().one()
    metrics = {key: counts[key] for key in (
        "customer_registrations", "owner_registrations", "published_businesses_snapshot",
        "bookings_created", "active_businesses",
    )}
    for name in ("confirmation", "completion", "cancellation"):
        metrics[name] = ratio(counts[name], counts.mature)
    metrics["cancellation_reasons"] = {
        key: counts[key] for key in ("customer", "admin", "payment_expired", "unknown")
    }
    metrics["repeat_booking"] = ratio(counts.repeated, counts.pairs)
    metrics["bookings_per_active_business"] = (
        counts.completed / counts.active_businesses if counts.active_businesses else None
    )
    metrics.update(revenue=None, arpu=None, cac=None, willingness_to_pay=None)
    funnels, pilots = extend(db, params, metrics)
    for row in db.execute(text(FACTS + RETENTION), params):
        metrics.setdefault(row.kind + "_retention", {})[f"D{row.n}"] = ratio(
            row.returned, row.eligible
        )
    campaign = pricing.window()
    smoke = None
    if not verified_only and campaign and campaign < min(params["hi"], now) and campaign + pricing.duration > params["lo"]:
        smoke = pricing.report(db, campaign, include_path=True)
        funnels["pricing"] = funnel(smoke.pop("ordered"))
        smoke["cta_rate"] = ratio(smoke["clicks"], smoke["visitors"])
        smoke["qualified_rate"] = ratio(smoke["qualified"], smoke["visitors"])
        smoke["contribution_rates"] = {
            plan: ratio(n, smoke["visitors"]) for plan, n in smoke["qualified_by_plan"].items()
        }
    if verified_only:
        for name in ("unique_visitors", "page_views", "new_visitors", "visitor_registration",
                     "visitor_start", "first_touch", "booking_conversion", "pending_in_funnel",
                     "payment_if_required"):
            metrics[name] = None
        funnels["customer"] = None
    return {
        "generated_at": now.isoformat(),
        "timezone": ZONE.key,
        "from": start.isoformat(),
        "to_exclusive": end.isoformat(),
        "observed_until": min(params["hi"], now).isoformat(),
        "population": "TEST/SYNTHETIC" if settings.app_env == "test" else (
            "VERIFIED_EXTERNAL" if verified_only else "UNKNOWN"
        ),
        "verified_external": True if verified_only and not params["testing"] else None,
        "registered_accounts_by_origin": origins(db, params),
        "tracking_since": since.astimezone(ZONE).isoformat(),
        "funnels": funnels,
        "pilot_hypotheses": pilots,
        "metrics": metrics,
        "excluded": {k: counts[k] for k in ("test_payments", "owner_bookings", "demo_bookings", "filtered_bookings")},
        "pricing": smoke,
        "windows": {"visit_to_start_hours": 24, "start_to_booking_hours": 24,
                    "activation_hours": 168, "return_days": [7, 14],
                    "engagement_end_exclusive": params["anchor"].isoformat()},
        "sources": {
            "registrations": "users.created_at, role",
            "events": "product_visits, product_daily, product_coverage",
            "published": "businesses.published (текущий срез)",
            "bookings": "bookings.created_at, status_events (booking), users, payments",
            "pricing": "app.pricing.report: pricing_events, pricing_reporting",
        },
        "limitations": [
            "Источник — серверная разметка аккаунтов. По умолчанию выборка включает UNKNOWN.",
            "Воронки по зрелым просмотрам (48 ч) и регистрациям (168 ч). "
            "При неполном наблюдении следующих шагов — N/A.",
            "Время до первой записи и завершения — средние часы по достигшим шага. "
            "Без группы из пяти зрелых пилотов гипотезы не оценены.",
            "Исключены demo-кандидаты по audit_deployment, личные записи admin и записи "
            "с тестовыми платежами. Это фильтр записей, а не классификация всех аккаунтов.",
            "Исторические даты бизнеса без подтверждения пропущены. Новые метрики только с tracking_since.",
            "Анонимные просмотры не подтверждают людей. Недоставленные события могут занижать конверсию.",
            "Нет данных о подписках, затратах привлечения и готовности платить. Денежные показатели N/A.",
            "Статусы на дату отчёта для записей периода с прошедшим end_at. "
            "Активность и повторы считаются по завершениям в периоде.",
            "D0 — первое наблюдаемое завершение за всю историю. Возвраты до даты отчёта "
            "только за полные дни. Клиент учитывается отдельно в каждом бизнесе.",
            "При нулевом знаменателе доля N/A. Полнота истории не подтверждена.",
            "Pricing — вся пересекающаяся кампания со своими фильтрами. "
            "Без PRICING_START или пересечения с наблюдаемым периодом — N/A.",
        ],
    }


# Keep one row per booking, even with several payment attempts or job transitions.
FACTS = q.SCOPE + """
, classified AS (
    SELECT b.id, b.business_id, b.customer_user_id, b.created_at, b.end_at, b.payment_required_kzt, b.paid_at,
           b.created_at >= :lo AND b.created_at < :hi AS in_period,
           CASE WHEN b.business_id IN (SELECT id FROM demo) THEN 'demo'
                WHEN u.role='admin' THEN 'owner'
                WHEN b.customer_user_id NOT IN (SELECT id FROM people)
                  OR b.business_id NOT IN (SELECT id FROM shops) THEN 'filtered'
                WHEN EXISTS (SELECT FROM payments p WHERE p.business_id=b.business_id
                      AND p.booking_id=b.id AND (p.test_mode OR p.raw_result->>'simulated' IS NOT NULL))
                    THEN 'test' END AS exclusion
    FROM bookings b JOIN users u ON u.id=b.customer_user_id
    WHERE b.created_at < :cutoff
), facts AS (
    SELECT b.id, b.business_id, b.customer_user_id, b.created_at, b.payment_required_kzt, b.paid_at, b.in_period,
           b.in_period AND b.end_at < :cutoff AS mature,
           bool_or(e.to_status='confirmed') AS confirmed,
           min(e.created_at) FILTER (WHERE e.to_status='confirmed') AS confirmation_at,
           min(e.created_at) FILTER (WHERE e.to_status='completed') AS done,
           CASE WHEN count(*) FILTER (WHERE e.to_status='cancelled') > 1 THEN 'unknown'
           ELSE min(CASE WHEN e.actor_user_id IS NULL AND e.request_key='payment_expired'
                     THEN 'payment_expired'
                    WHEN e.actor_user_id=b.customer_user_id THEN 'customer'
                    WHEN actor.role='admin' THEN 'admin' ELSE 'unknown' END)
               FILTER (WHERE e.to_status='cancelled') END AS reason
    FROM classified b
    LEFT JOIN status_events e ON e.business_id=b.business_id AND e.entity_id=b.id
        AND e.entity_type='booking' AND e.created_at >= b.created_at AND e.created_at < :cutoff
    LEFT JOIN users actor ON actor.id=e.actor_user_id
    WHERE b.exclusion IS NULL
    GROUP BY b.id, b.business_id, b.customer_user_id, b.created_at, b.payment_required_kzt, b.paid_at, b.in_period, b.end_at
)
"""

RETENTION = """
, days AS (
    SELECT business_id, customer_user_id, (done AT TIME ZONE 'Asia/Almaty')::date AS day
    FROM facts WHERE done IS NOT NULL
      AND NOT EXISTS (SELECT FROM shops s WHERE s.id=facts.business_id
                      AND s.first_published_at>facts.created_at)
), cohorts AS (
    SELECT CASE WHEN grouping(customer_user_id)=1 THEN 'business' ELSE 'customer' END AS kind,
           min(day) AS d0, array_agg(DISTINCT day) AS visits
    FROM days GROUP BY GROUPING SETS ((business_id), (business_id, customer_user_id))
    HAVING min(day) >= :start AND min(day) < :end
)
SELECT k.kind, d.n, count(c.d0) AS eligible,
       count(*) FILTER (WHERE c.d0 + d.n = ANY(c.visits)) AS returned
FROM (VALUES ('business'), ('customer')) k(kind)
CROSS JOIN (VALUES (1),(7),(14),(30)) d(n)
LEFT JOIN cohorts c ON c.kind=k.kind AND c.d0 + d.n < :today
GROUP BY k.kind, d.n ORDER BY k.kind, d.n
"""

SUMMARY = """
, registrations AS (
    SELECT count(*) FILTER (WHERE role='customer') AS customer_registrations,
           count(*) FILTER (WHERE role='admin') AS owner_registrations
    FROM people u WHERE created_at >= :lo AND created_at < least(:hi,:cutoff)
), excluded AS (
    SELECT count(*) FILTER (WHERE exclusion='test') AS test_payments,
           count(*) FILTER (WHERE exclusion='owner') AS owner_bookings,
           count(*) FILTER (WHERE exclusion='demo') AS demo_bookings,
           count(*) FILTER (WHERE exclusion='filtered') AS filtered_bookings
    FROM classified WHERE in_period
), outcomes AS (
    SELECT count(*) FILTER (WHERE in_period) AS bookings_created,
           count(*) FILTER (WHERE mature) AS mature,
           count(*) FILTER (WHERE mature AND confirmed) AS confirmation,
           count(*) FILTER (WHERE mature AND done IS NOT NULL) AS completion,
           count(reason) FILTER (WHERE mature) AS cancellation,
           count(*) FILTER (WHERE mature AND reason='customer') AS customer,
           count(*) FILTER (WHERE mature AND reason='admin') AS admin,
           count(*) FILTER (WHERE mature AND reason='payment_expired') AS payment_expired,
           count(*) FILTER (WHERE mature AND reason='unknown') AS unknown
    FROM facts
), repeats AS (
    SELECT count(DISTINCT business_id) AS active_businesses,
           coalesce(sum(total),0)::bigint AS completed, count(*) AS pairs, count(*) FILTER (WHERE total>=2) AS repeated
    FROM (SELECT business_id, customer_user_id, count(*) AS total FROM facts
          WHERE done >= :lo AND done < :hi GROUP BY business_id, customer_user_id) p
)
SELECT *, (SELECT count(*) FROM shops WHERE published)
    AS published_businesses_snapshot
FROM registrations CROSS JOIN excluded CROSS JOIN outcomes CROSS JOIN repeats
"""


def render(result, fmt):
    if fmt == "json":
        return json.dumps(result, ensure_ascii=False, indent=2)

    lines = []

    def show(label, value, indent=""):
        prefix = f"{indent}{label}"
        if isinstance(value, dict) and "pct" in value:
            pct = "N/A" if value["pct"] is None else f"{value['pct']:.2f}%"
            lines.append(f"{prefix}  {value['numerator']}/{value['denominator']}  {pct}")
        elif isinstance(value, dict):
            lines.append(prefix)
            for key, item in value.items():
                show(key, item, indent + "  ")
        elif isinstance(value, list):
            lines.append(prefix)
            for i, item in enumerate(value, 1):
                show(f"• {i}", item, indent + "  ")
        else:
            lines.append(f"{prefix}  {value if value is not None else 'N/A'}")

    for key, value in result.items():
        show(key, value)
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Внутренний отчёт KezekAI · Asia/Almaty")
    parser.add_argument("--from", dest="start", type=date.fromisoformat, required=True)
    parser.add_argument("--to", type=date.fromisoformat, required=True, help="Дата без включения")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument("--verified-only", action="store_true",
                        help="Только проверенные аккаунты и бизнесы. Без анонимных воронок")
    args = parser.parse_args()
    try:
        with SessionLocal() as db:
            db.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"))
            result = report(db, args.start, args.to, verified_only=args.verified_only)
    except ValueError:
        parser.error("Проверьте даты периода и PRICING_START")
    except SQLAlchemyError:
        parser.exit(1, "Отчёт недоступен. Проверьте подключение, схему и права чтения.\n")
    print(render(result, args.format))


if __name__ == "__main__":
    main()
