"""Issue 102. Run python -m app.pricing with read access for aggregates."""
import argparse
import hashlib
import hmac
import json
import os
import re
import secrets
import smtplib
import ssl
from contextlib import contextmanager
from datetime import date, datetime, time, timedelta, timezone
from email.message import EmailMessage
from typing import Literal
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, EmailStr, Field, UUID4
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.config import settings
from app.db import SessionLocal, get_db

router = APIRouter(prefix="/public/pricing")
duration = timedelta(days=14)
plans = ("Starter", "Business", "Pro")


def window():
    value = os.getenv("PRICING_START")
    if value:
        return datetime.combine(date.fromisoformat(value), time(), ZoneInfo("Asia/Almaty"))


class Browser(BaseModel):
    model_config = ConfigDict(extra="forbid")
    visitor: UUID4
    test: bool = Field(strict=True)


class PricingView(Browser):
    plan: Literal["Starter", "Business", "Pro"] | None = None


class PricingClick(Browser):
    plan: Literal["Starter", "Business", "Pro"]
    intent: Literal["demo", "pilot"]


class PricingLead(PricingClick):
    city: Literal["almaty", "other"]
    business: Literal["cleaning", "other"]
    team: int = Field(strict=True, ge=1, le=100000)
    role: Literal["owner", "admin", "other"]
    email: EmailStr = Field(max_length=254)
    consent: bool = Field(strict=True)


class PricingConfirmation(BaseModel):
    token: str = Field(pattern="^[a-f0-9]{64}$")


def limit(db, key, maximum):
    bucket = hmac.new(settings.jwt_secret.encode(), key.encode(), "sha256").hexdigest()
    db.execute(text("DELETE FROM pricing_limits WHERE until_at <= now()"))
    hits = db.scalar(text("""
        INSERT INTO pricing_limits VALUES (:bucket, now()+interval '10 minutes', 1)
        ON CONFLICT (bucket) DO UPDATE SET hits=pricing_limits.hits+1
        RETURNING hits
    """), {"bucket": bucket})
    db.commit()
    if hits > maximum:
        raise HTTPException(429, "Слишком много запросов")


def guard(request: Request, db: Session = Depends(get_db)):
    host = request.client.host if request.client else "unknown"
    limit(db, request.url.path + ":" + host, 15 if request.url.path.endswith("/leads") else 120)
    return db


def campaign(request, body):
    start = window()
    agent = request.headers.get("user-agent", "")
    if (body.test or not agent or re.search(
        r"bot|crawler|spider|headless|playwright|curl/|wget/|python-requests|lighthouse", agent, re.I
    ) or not start or not start <= datetime.now(timezone.utc) < start + duration):
        return None
    return start


def require_event(db, params, action):
    if not db.scalar(text("""
        SELECT 1 FROM pricing_events WHERE campaign=:campaign AND visitor=:visitor
        AND action=:action AND plan=:plan AND intent=:intent
    """), dict(params, action=action)):
        raise HTTPException(422, "Повторите выбор тарифа")


@router.post("/view")
def view(body: PricingView, request: Request, db: Session = Depends(guard)):
    if start := campaign(request, body):
        db.execute(text("""
            INSERT INTO pricing_events (campaign,visitor,action)
            VALUES (:campaign,:visitor,'view') ON CONFLICT DO NOTHING
        """), dict(campaign=start, visitor=body.visitor))
        if body.plan:
            db.execute(text("""
                INSERT INTO pricing_events (campaign,visitor,action,plan)
                VALUES (:campaign,:visitor,'plan',:plan) ON CONFLICT DO NOTHING
            """), dict(campaign=start, visitor=body.visitor, plan=body.plan))
        db.commit()
        return {"status": "ok"}
    return {"status": "inactive"}


@router.post("/click")
def click(body: PricingClick, request: Request, db: Session = Depends(guard)):
    if start := campaign(request, body):
        params = dict(campaign=start, visitor=body.visitor, plan="", intent="")
        require_event(db, params, "view")
        db.execute(text("""
            INSERT INTO pricing_events (campaign,visitor,action,plan,intent)
            VALUES (:campaign,:visitor,'click',:plan,:intent) ON CONFLICT DO NOTHING
        """), dict(params, plan=body.plan, intent=body.intent))
        db.commit()
    return {"status": "ok"}


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def smtp_configured():
    return all(os.getenv("PRICING_SMTP_" + key) for key in ("HOST", "FROM", "USER", "PASSWORD"))


@contextmanager
def smtp_session():
    with smtplib.SMTP_SSL(os.environ["PRICING_SMTP_HOST"], 465, timeout=6,
                          context=ssl.create_default_context()) as smtp:
        smtp.login(os.environ["PRICING_SMTP_USER"], os.environ["PRICING_SMTP_PASSWORD"])
        yield smtp


def check_smtp():
    if not smtp_configured():
        raise SystemExit("Pricing SMTP configuration incomplete")
    try:
        with smtp_session():
            pass
    except (OSError, smtplib.SMTPException, ValueError) as error:
        raise SystemExit(f"Pricing SMTP check failed ({type(error).__name__})") from None


def deliver(email, token):
    msg = EmailMessage()
    msg["From"] = os.environ["PRICING_SMTP_FROM"]
    msg["To"] = email
    msg["Subject"] = "KezekAI — подтверждение заявки"
    msg.set_content("Откройте ссылку и подтвердите заявку в течение 24 часов. "
                    "Если вы не отправляли заявку, проигнорируйте письмо.\n"
                    f"{settings.web_origin}/pricing#confirm={token}")
    with smtp_session() as smtp:
        smtp.send_message(msg)


@router.post("/leads")
def submit(body: PricingLead, request: Request, db: Session = Depends(guard)):
    if not body.consent:
        raise HTTPException(422, "Требуется согласие")
    start = campaign(request, body)
    if not start:
        return {"status": "inactive"}
    email = body.email.casefold()
    params = body.model_dump() | dict(email=email, campaign=start)
    require_event(db, params, "click")
    limit(db, "email:" + email, 4)
    configured = smtp_configured()
    token = secrets.token_hex(32)
    try:
        inserted = db.scalar(text("""
        INSERT INTO pricing_leads
        (campaign,visitor,plan,intent,city,business,team,role,email,consent,token_hash)
        VALUES (:campaign,:visitor,:plan,:intent,:city,:business,:team,:role,:email,true,:hash)
        ON CONFLICT (campaign,visitor,email,plan,intent) DO UPDATE
        SET token_hash=excluded.token_hash, issued_at=clock_timestamp()
        WHERE pricing_leads.confirmed_at IS NULL AND
            (pricing_leads.token_hash IS NULL OR
             pricing_leads.issued_at < now()-interval '24 hours')
        RETURNING id
        """), dict(params, hash=digest(token) if configured else None))
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(503, "Заявка не сохранена") from None
    if not configured:
        return {"status": "unavailable"}
    if inserted:
        try:
            deliver(email, token)
        except (OSError, smtplib.SMTPException, ValueError):
            db.execute(text("UPDATE pricing_leads SET token_hash=NULL WHERE token_hash=:hash"),
                       {"hash":digest(token)})
            db.commit()
            return {"status": "unavailable"}
    return {"status": "accepted"}


@router.post("/confirm")
def confirm(body: PricingConfirmation, db: Session = Depends(guard)):
    confirmed = db.scalar(text("""
        UPDATE pricing_leads SET confirmed_at=now(), token_hash=NULL
        WHERE token_hash=:hash AND campaign=:start AND now() >= campaign
        AND now() < campaign + interval '336 hours'
        AND now() < issued_at + interval '24 hours' RETURNING id
    """), {"hash": digest(body.token), "start": window()})
    db.commit()
    if not confirmed:
        raise HTTPException(422, "Ссылка недействительна")
    return {"status": "ok"}


def report(db, start, *, include_path=False):
    bounds = {"start": start, "end": start + duration}
    events = db.execute(text("""
        SELECT action, count(DISTINCT visitor), count(*) FROM pricing_events
        WHERE campaign=:start AND created_at >= :start AND created_at < :end GROUP BY action
    """), bounds)
    counts = {action: (people, total) for action, people, total in events}
    v = counts.get("view", (0, 0))[0]
    clicks, actions = counts.get("click", (0, 0))
    views = dict.fromkeys(plans, 0)
    for plan, count in db.execute(text("""
        SELECT plan, count(*) FROM pricing_events WHERE campaign=:start AND action='plan'
        AND created_at >= :start AND created_at < :end GROUP BY plan
    """), bounds):
        views[plan] = count
    rows = db.execute(text("""
        SELECT visitor, contact, plan,
          (city='almaty' AND business='cleaning' AND role IN ('owner','admin')
           AND team>=2 AND confirmed_at >= created_at AND confirmed_at < :end) AS qualified
        FROM pricing_reporting WHERE campaign=:start AND created_at >= :start AND created_at < :end
        ORDER BY created_at, id
    """), bounds).all()

    def first(qualified_only):
        visitors, contacts = set(), set()
        totals = dict.fromkeys(plans, 0)
        for visitor, contact, plan, qualified in rows:
            if qualified_only and not qualified:
                continue
            if visitor not in visitors and contact not in contacts:
                visitors.add(visitor)
                contacts.add(contact)
                totals[plan] += 1
        return totals

    submitted, qualified = first(False), first(True)
    a = sum(qualified.values())
    complete = datetime.now(timezone.utc) >= bounds["end"]
    result = dict(start=start.isoformat(), end=bounds["end"].isoformat(), complete=complete,
                visitors=v, price_block_views=v, views_by_plan=views, clicks=clicks, distinct_actions=actions,
                submitted=sum(submitted.values()), submitted_by_plan=submitted,
                qualified=a, qualified_by_plan=qualified,
                conversion_pct=100*a/v if v else None,
                contribution_pct={p: 100*n/v if v else None for p,n in qualified.items()},
                thresholds_met=complete and v>=100 and a>=5 and 100*a>=5*v)


    if include_path:
        # Preserve #102 aggregates. The diagnostic path has a single unit (visitor)
        # through confirmation, followed by the protocol's deduplicated A.
        path = db.execute(text("""
            WITH views AS (
                SELECT visitor, created_at FROM pricing_events WHERE campaign=:start
                  AND action='view' AND created_at>=:start AND created_at<:end
            ), clicks AS (
                SELECT c.* FROM pricing_events c JOIN views v USING(visitor)
                WHERE c.campaign=:start AND c.action='click'
                  AND c.created_at>=v.created_at AND c.created_at<:end
            )
            SELECT count(DISTINCT c.visitor) AS clicked,
                   count(DISTINCT l.visitor) AS submitted,
                   count(DISTINCT l.visitor) FILTER (WHERE l.confirmed_at>=l.created_at
                       AND l.confirmed_at<:end) AS confirmed,
                   count(DISTINCT l.id) AS linked
            FROM clicks c LEFT JOIN pricing_reporting l
              ON l.campaign=c.campaign AND l.visitor=c.visitor AND l.plan=c.plan
             AND l.intent=c.intent AND l.created_at>=c.created_at AND l.created_at<:end
        """), bounds).one()
        result["ordered"] = dict(viewed=v, clicked=path.clicked, submitted=path.submitted,
                                 confirmed=path.confirmed,
                                 qualified=a if path.linked == len(rows) else None)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-smtp", action="store_true", help="Check TLS and login without sending mail")
    if parser.parse_args().check_smtp:
        check_smtp()
        print("SMTP TLS and login OK. No email sent.")
        raise SystemExit(0)
    if not (start := window()):
        raise SystemExit("Set PRICING_START=YYYY-MM-DD")
    with SessionLocal() as db:
        print(json.dumps(report(db, start), indent=2))
