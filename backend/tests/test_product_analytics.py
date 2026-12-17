"""TEST/SYNTHETIC PostgreSQL fixtures. All fixture changes roll back."""
import json
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import text

from app.db import SessionLocal
from app.product_analytics import report

START = date(2025, 3, 1)
MIDNIGHT = datetime(2025, 3, 1, tzinfo=ZoneInfo("Asia/Almaty"))


@pytest.fixture
def db(monkeypatch):
    monkeypatch.delenv("PRICING_START", raising=False)
    with SessionLocal() as session:
        session.execute(text("TRUNCATE users, businesses, pricing_events, pricing_leads CASCADE"))
        yield session


def test_empty(db):
    result = report(db, START, START + timedelta(days=1))
    assert result["population"] == "TEST/SYNTHETIC"
    assert result["metrics"]["bookings_created"] == 0
    assert result["metrics"]["completion"] == {
        "numerator": 0, "denominator": 0, "pct": None,
    }
    assert result["pricing"] is None
    assert result["verified_external"] is None
    with pytest.raises(ValueError):
        report(db, START, START)


@pytest.fixture
def sample(db):
    from app.models import Booking, Business, Membership, Service, StatusEvent, User

    def add(model, **fields):
        obj = model(**fields)
        db.add(obj)
        db.flush()
        return obj

    day = datetime.now(MIDNIGHT.tzinfo).replace(hour=0, minute=0, second=0, microsecond=0)
    zero = day - timedelta(days=15)
    owner, customer, staff = [
        add(User, name="PrivateFixture", email=f"{role}@example.test", password_hash="unused",
            role=role, created_at=zero)
        for role in ("admin", "customer", "employee")
    ]
    shop = add(Business, name="PrivateFixture", slug="synthetic-130", published=True, mode="at_business", address="SecretAddress")
    add(Membership, user_id=staff.id, business_id=shop.id, role="employee")
    add(Membership, user_id=owner.id, business_id=shop.id, role="admin")
    service = add(Service, name="PrivateFixture", business_id=shop.id, price_kzt=100,
                  duration_minutes=30)

    def booking(n, status, offset=0, actor=None, customer_id=customer.id):
        # Make creation order independent of random UUIDs when several bookings share D0.
        stamp = zero + timedelta(days=offset, hours=1, minutes=n-1)
        row = add(Booking, business_id=shop.id, customer_user_id=customer_id,
                  employee_user_id=staff.id, service_id=service.id, service_name=service.name,
                  base_price_kzt=100, total_price_kzt=100, base_duration_minutes=30,
                  duration_minutes=30, mode="at_business", service_address="SecretAddress",
                  created_at=stamp, start_at=stamp + timedelta(minutes=5),
                  end_at=stamp + timedelta(minutes=35), status=status, idempotency_key=str(n))

        def event(target, who, key, kind="booking"):
            add(StatusEvent, business_id=shop.id, entity_type=kind, entity_id=row.id,
                from_status="requested" if target == "confirmed" or not who else "confirmed",
                to_status=target, actor_user_id=who, request_key=key,
                created_at=stamp + timedelta(minutes=40 if target != "confirmed" else 2))

        if status == "completed" or actor:
            event("confirmed", owner.id, "confirm")
        if status == "completed":
            event(status, staff.id, "done")
            event(status, staff.id, "done", "job")
        else:
            event(status, actor, "cancel" if actor else "payment_expired")
        return row

    booking(1, "completed")
    booking(2, "cancelled", actor=customer.id)
    booking(3, "cancelled")
    booking(4, "completed", 1)
    booking(5, "completed", 7)
    booking(6, "completed", 14)
    booking(7, "completed", 2, customer_id=owner.id)
    fake = booking(8, "completed", 3)
    from app.models import Payment
    add(Payment, business_id=shop.id, booking_id=fake.id, amount_kzt=100, test_mode=True)
    return zero.date()


def test_history_and_filters(db, sample):
    result = report(db, sample, sample + timedelta(days=2))
    m = result["metrics"]
    assert m["customer_registrations"] == m["owner_registrations"] == 1
    assert m["published_businesses_snapshot"] == m["active_businesses"] == 1
    assert m["bookings_created"] == 4
    assert m["confirmation"]["pct"] == 75
    assert m["completion"]["pct"] == m["cancellation"]["pct"] == 50
    assert m["cancellation_reasons"] == dict(customer=1, admin=0, payment_expired=1, unknown=0)
    assert m["repeat_booking"]["pct"] == 100
    assert m["time_to_first_completed_hours"] is None
    full = report(db, sample, sample + timedelta(days=15))
    assert full["metrics"]["bookings_created"] == 6
    assert full["excluded"]["test_payments"] == full["excluded"]["owner_bookings"] == 1
    assert "SecretAddress" not in json.dumps(full)


def test_exact_days_and_first_ever(db, sample):
    result = report(db, sample, sample + timedelta(days=1))
    for kind in ("business", "customer"):
        cohort = result["metrics"][kind + "_retention"]
        for day in ("D1", "D7", "D14"):
            assert cohort[day] == {"numerator": 1, "denominator": 1, "pct": 100}
        assert cohort["D30"]["denominator"] == 0
        assert cohort["D30"]["pct"] is None
    later = report(db, sample + timedelta(days=1), sample + timedelta(days=8))
    assert later["metrics"]["business_retention"]["D1"]["denominator"] == 0
    db.execute(text("UPDATE status_events SET created_at=created_at - interval '31 days'"))
    db.execute(text("UPDATE bookings SET created_at=created_at - interval '31 days'"))
    older = report(db, sample - timedelta(days=31), sample)
    assert older["metrics"]["customer_retention"]["D30"] == {
        "numerator": 0, "denominator": 1, "pct": 0,
    }


def test_pricing_and_output(db, sample, monkeypatch):
    from app.product_analytics import render

    monkeypatch.setenv("PRICING_START", sample.isoformat())
    stamp = datetime.combine(sample, MIDNIGHT.timetz())
    db.execute(text("""
        INSERT INTO pricing_events (campaign,visitor,action,plan,intent,created_at)
        SELECT :stamp, v.id, a.*, :stamp FROM (SELECT gen_random_uuid() AS id) v
        CROSS JOIN (VALUES ('view','',''), ('click','Pro','pilot')) a(action,plan,intent)
    """), {"stamp": stamp})
    result = report(db, sample, sample + timedelta(days=15))
    assert result["pricing"]["cta_rate"]["pct"] == 100
    assert result["pricing"]["conversion_pct"] == 0
    assert result["pricing"]["visitors"] == 1
    assert json.loads(render(result, "json")) == result
    for fmt in ("json", "text"):
        output = render(result, fmt)
        assert "TEST/SYNTHETIC" in output
        for forbidden in ("@example.test", "PrivateFixture", "SecretAddress", "synthetic-130"):
            assert forbidden not in output
    print(render(result, "text"))


def test_distinct_customer_and_business_cohorts(db, sample):
    from app.models import User

    other = User(name="Other", email="other@example.test", password_hash="unused")
    db.add(other)
    db.flush()
    db.execute(text("UPDATE bookings SET customer_user_id=:uid WHERE idempotency_key='4'"),
               {"uid": other.id})
    result = report(db, sample, sample + timedelta(days=2))
    m = result["metrics"]
    assert m["business_retention"]["D1"]["pct"] == 100
    assert m["customer_retention"]["D1"] == {"numerator": 0, "denominator": 2, "pct": 0}
    assert m["customer_retention"]["D14"]["denominator"] == 1
    assert m["repeat_booking"]["pct"] == 0


def test_demo_candidate_and_unknown_population(db, sample, monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "app_env", "development")
    db.execute(text("UPDATE businesses SET slug='seed-check'"))
    db.execute(text("UPDATE users SET email='owner@example.com' WHERE role='admin'"))
    result = report(db, sample, sample + timedelta(days=15))
    assert result["population"] == "UNKNOWN"
    assert result["verified_external"] is None
    assert result["metrics"]["owner_registrations"] == 0
    assert result["metrics"]["published_businesses_snapshot"] == 0
    assert result["excluded"]["demo_bookings"] == 8
    assert result["metrics"]["bookings_created"] == 0


def test_cli(monkeypatch):
    import subprocess
    import sys

    monkeypatch.delenv("PRICING_START", raising=False)
    args = [sys.executable, "-m", "app.product_analytics",
            "--from", "2025-03-01", "--to", "2025-03-02"]
    data = json.loads(subprocess.check_output([*args, "--format", "json"], text=True))
    assert data["population"] == "TEST/SYNTHETIC"
    assert data["timezone"] == "Asia/Almaty"
    assert data["observed_until"] == "2025-03-02T00:00:00+05:00"
    assert "TEST/SYNTHETIC" in subprocess.check_output(args, text=True)


def test_boundary_and_conflicting_reasons(db, sample):
    from app.models import StatusEvent

    end = datetime.combine(sample + timedelta(days=1), MIDNIGHT.timetz())
    db.execute(text("UPDATE bookings SET created_at=:end WHERE idempotency_key='4'"),
               {"end": end})
    owner = db.scalar(text("SELECT id FROM users WHERE role='admin'"))
    event = db.query(StatusEvent).filter_by(to_status="cancelled", request_key="cancel").one()
    event.actor_user_id = owner
    db.flush()
    assert report(db, sample, end.date())["metrics"]["cancellation_reasons"]["admin"] == 1
    db.add(StatusEvent(business_id=event.business_id, entity_id=event.entity_id,
                       entity_type="booking", from_status="confirmed", to_status="cancelled",
                       actor_user_id=None, request_key="payment_expired", created_at=event.created_at))
    db.flush()
    m = report(db, sample, end.date())["metrics"]
    assert m["customer_registrations"] == 1
    assert m["bookings_created"] == 3
    assert m["cancellation"]["numerator"] == 2
    assert m["cancellation_reasons"]["unknown"] == 1


def test_linked_funnels(db, sample, monkeypatch):
    """TEST/SYNTHETIC. One returning customer, one drop-off, no verified traffic."""
    from app.product_analytics import render

    start = datetime.combine(sample, MIDNIGHT.timetz())
    db.execute(text("UPDATE product_coverage SET since=:start - interval '30 days'"), {"start": start})
    db.execute(text("""
        UPDATE businesses SET creator_id=(SELECT id FROM users WHERE role='admin'),
          created_at=:start, first_published_at=:start + interval '10 minutes'
    """), {"start": start})
    db.execute(text("""
        INSERT INTO product_visits(journey,visitor,page,source,business_id,viewer_id,registered_id,
                                   booking_id,viewed_at,started_at,synthetic)
        SELECT gen_random_uuid(),gen_random_uuid(),'booking','direct',business_id,customer_user_id,customer_user_id,
               id,:start,:start + interval '20 minutes',true
        FROM bookings WHERE idempotency_key='1'
    """), {"start": start})
    db.execute(text("""
        INSERT INTO product_visits(journey,visitor,page,source,business_id,viewed_at,synthetic)
        SELECT gen_random_uuid(),gen_random_uuid(),'booking','direct',id,:start,true FROM businesses
    """), {"start": start})
    db.execute(text("""
        INSERT INTO product_daily(user_id,day,journey,occurred_at,synthetic)
        SELECT id, CAST(:day AS date)+n,gen_random_uuid(),:start + n*interval '1 day',true
        FROM users CROSS JOIN (VALUES(1),(7),(14)) days(n) WHERE role='customer'
    """), dict(day=sample, start=start))
    monkeypatch.setenv("PRICING_START", sample.isoformat())
    db.execute(text("""
        INSERT INTO pricing_events (campaign,visitor,action,plan,intent,created_at)
        SELECT :start, v.id, a.*, :start FROM (SELECT gen_random_uuid() AS id) v
        CROSS JOIN (VALUES ('view','',''),('click','Pro','demo')) a(action,plan,intent)
    """), {"start": start})
    db.execute(text("""
        INSERT INTO pricing_leads(campaign,visitor,plan,intent,city,business,team,role,
                                  email,consent,created_at,confirmed_at)
        SELECT campaign,visitor,plan,intent,'almaty','cleaning',2,'owner',
               'fixture@example.test',true,created_at,created_at + interval '1 hour'
        FROM pricing_events WHERE action='click'
    """))
    data = report(db, sample, sample + timedelta(days=15))
    m = data["metrics"]
    assert m["activation_7d"]["pct"] == 100
    assert m["activation_return_7_14"]["numerator"] == 1
    assert m["visitor_registration"]["pct"] == m["visitor_start"]["pct"] == 50
    assert m["unique_visitors"] == m["page_views"] == 2
    assert m["dau"] == m["wau"] == m["mau"] == 1
    assert m["user_retention"]["D7"]["pct"] == 50
    assert m["user_retention"]["D30"]["pct"] is None
    assert m["time_to_first_completed_hours"] == pytest.approx(100 / 60)
    funnels = data["funnels"]
    assert [v["count"] for v in funnels["customer"].values()] == [2, 1, 1, 1, 1, 1]
    assert funnels["customer"]["started"]["drop_off"]["pct"] == 50
    assert [v["count"] for v in funnels["business"].values()] == [1]*7
    assert [v["count"] for v in funnels["pricing"].values()] == [1]*5
    assert data["pricing"]["thresholds_met"] is False
    assert "fixture@" not in render(data, "json")
    print(render(data, "text"))


def test_origin_filters_and_unverified_pilot(db, sample, monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "app_env", "development")
    db.execute(text("UPDATE users SET analytics_origin='INTERNAL' WHERE role='customer'"))
    end = sample + timedelta(days=15)
    data = report(db, sample, end)
    assert data["registered_accounts_by_origin"]["INTERNAL"] == 1
    assert data["metrics"]["bookings_created"] == 0
    assert data["metrics"]["customer_registrations"] == 0
    db.execute(text("UPDATE users SET analytics_origin='TEST/SYNTHETIC' WHERE role='customer'"))
    assert report(db, sample, end)["metrics"]["bookings_created"] == 0
    assert report(db, sample, end)["pilot_hypotheses"] is None


def test_no_pilot_claim_for_small_group(db, sample):
    db.execute(text("""
        UPDATE businesses SET created_at=(SELECT created_at FROM users WHERE role='admin'),
        first_published_at=(SELECT created_at FROM users WHERE role='admin'),
        creator_id=(SELECT id FROM users WHERE role='admin'),pilot_group=gen_random_uuid()
    """))
    assert report(db, sample, sample+timedelta(days=15))["pilot_hypotheses"] is None


def test_five_synthetic_pilots(db, sample):
    from uuid import uuid4
    from app.models import Business, User
    from app.product_analytics import render

    group = uuid4()
    stamp = datetime.combine(sample, MIDNIGHT.timetz())
    db.execute(text("""
        UPDATE businesses SET creator_id=(SELECT id FROM users WHERE role='admin'),
            created_at=:stamp, first_published_at=:stamp,pilot_group=:group
    """), dict(stamp=stamp, group=group))
    for i in range(4):
        owner = User(name="TEST", email=f"pilot{i}@example.test", password_hash="unused",
                     role="admin", created_at=stamp)
        db.add(owner)
        db.flush()
        db.add(Business(name="TEST", slug=f"test-{i}", pilot_group=group,
                        created_at=stamp, creator_id=owner.id))
    db.flush()
    data = report(db, sample, sample + timedelta(days=15))
    pilot, = data["pilot_hypotheses"]
    assert pilot["activation"]["pct"] == 20
    assert pilot["four_of_five"] is False
    assert pilot["retention"]["pct"] == 100
    assert "TEST/SYNTHETIC" in render(data, "text")


def test_verified_scope_never_promotes_unknown(db, sample, monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "app_env", "development")
    result = report(db, sample, sample+timedelta(days=15), verified_only=True)
    assert result["registered_accounts_by_origin"]["UNKNOWN"] == 2
    assert result["metrics"]["customer_registrations"] == 0
    assert result["metrics"]["bookings_created"] == 0
    assert result["metrics"]["unique_visitors"] is None
    assert result["pricing"] is None


def test_return_inside_interval_is_not_exact_day(db, sample):
    start = datetime.combine(sample, MIDNIGHT.timetz())
    db.execute(text("""
        UPDATE businesses SET creator_id=(SELECT id FROM users WHERE role='admin'),
          created_at=:start, first_published_at=:start
    """), {"start": start})
    db.execute(text("""
        UPDATE status_events e SET created_at=e.created_at+interval '1 day'
        FROM bookings b WHERE b.id=e.entity_id AND b.idempotency_key IN ('5','6')
    """))
    m = report(db, sample, sample+timedelta(days=15))["metrics"]
    assert m["business_retention"]["D7"]["numerator"] == 0
    assert m["business_retention"]["D14"]["numerator"] == 0
    assert m["activation_return_7_14"]["numerator"] == 1
