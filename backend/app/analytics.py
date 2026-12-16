"""Write-only event ingestion. Attribution runs after the business transaction."""
import hashlib
import hmac
import logging
import re
from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.security import HTTPAuthorizationCredentials
from pydantic import BaseModel, ConfigDict, Field, UUID4
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.config import settings
from app.db import SessionLocal, get_db
from app.pricing import limit
from app.security import bearer_scheme, current_user

router = APIRouter()
LIMIT = 120
MAX_BYTES = 512 * 1024 * 1024
COOKIE = "product_visitor"


class ProductEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")
    event: Literal["page_view", "booking_started", "user_active"]
    journey: UUID4
    page: Literal["home", "catalog", "company", "booking", "setup", "pricing"] | None = None
    slug: str | None = Field(None, max_length=100, pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$")
    source: Literal["direct", "referral", "campaign", "unknown"] = "unknown"


def sign(value):
    return hmac.new(settings.jwt_secret.encode(), b"product:" + value.bytes, hashlib.sha256).hexdigest()


def visitor(request):
    raw, _, signature = request.cookies.get(COOKIE, "").partition(".")
    try:
        value = UUID(raw)
    except ValueError:
        return None
    if signature.isascii() and hmac.compare_digest(signature, sign(value)):
        return value


def synthetic(request):
    agent = request.headers.get("user-agent", "")
    return settings.app_env == "test" or not agent or bool(re.search(
        r"bot|crawler|spider|headless|playwright|curl/|wget/|python-requests|lighthouse|k6/",
        agent, re.I,
    ))


def at_capacity(db):
    return db.scalar(text("""
        SELECT pg_total_relation_size('product_visits') +
               pg_total_relation_size('product_daily') >= :budget
    """), {"budget": MAX_BYTES})


def daily(db, params):
    db.execute(text("""
        INSERT INTO product_daily(user_id, journey, synthetic)
        VALUES (:uid, :journey, :synthetic) ON CONFLICT DO NOTHING
    """), params)


@router.post("/analytics/events")
def ingest(body: ProductEvent, request: Request, response: Response,
           credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
           db=Depends(get_db)):
    host = request.client.host if request.client else "unknown"
    limit(db, "product:" + host, LIMIT)
    if at_capacity(db):
        raise HTTPException(429, "Учёт временно недоступен")
    token = request.cookies.get("kezekai_session")
    uid = None
    if credentials or token or body.event == "user_active":
        uid = current_user(credentials, token, db).id
    vid = visitor(request)
    params = dict(journey=body.journey, uid=uid, vid=vid, synthetic=synthetic(request))
    if body.event != "page_view" and body.model_fields_set - {"event", "journey"}:
        raise HTTPException(422, "Лишние поля")
    if body.event == "user_active":
        daily(db, params)
    elif body.event == "booking_started":
        result = db.execute(text("""
            UPDATE product_visits SET started_at=coalesce(started_at,clock_timestamp()),
                   viewer_id=coalesce(viewer_id,:uid)
            WHERE journey=:journey AND visitor=:vid AND page='booking'
              AND (viewer_id IS NULL OR viewer_id=:uid)
              AND (registered_id IS NULL OR registered_id=:uid)
              AND viewed_at > now()-interval '24 hours'
              AND EXISTS (SELECT FROM businesses b WHERE b.id=business_id AND b.active AND b.published)
        """), params)
        if not result.rowcount:
            raise HTTPException(409, "Нет подходящего просмотра")
    else:
        if not body.page or ("slug" in body.model_fields_set and not body.slug) or (
            bool(body.slug) != (body.page in ("booking", "company"))
        ):
            raise HTTPException(422, "Проверьте страницу")
        business = None
        if body.slug:
            business = db.scalar(text("""
                SELECT id FROM businesses WHERE slug=:slug AND published AND active
            """), {"slug": body.slug})
            if not business:
                raise HTTPException(404, "Страница недоступна")
        if not vid:
            vid = uuid4()
            response.set_cookie(COOKIE, f"{vid}.{sign(vid)}", httponly=True,
                                secure=settings.cookie_secure, samesite="lax", max_age=90*86400)
        db.execute(text("""
            INSERT INTO product_visits(journey,visitor,page,business_id,viewer_id,source,synthetic)
            VALUES (:journey,:vid,:page,:business,:uid,:source,:synthetic)
            ON CONFLICT DO NOTHING
        """), dict(params, vid=vid, page=body.page, business=business, source=body.source))
    db.commit()
    return {"status": "ok"}


def attribute(tasks, request, uid, booking=None):
    try:
        journey = UUID(request.headers.get("x-journey", ""))
    except ValueError:
        return
    vid = visitor(request)
    if journey.version != 4 or not vid:
        return
    tasks.add_task(link, dict(journey=journey, uid=uid, vid=vid,
                              booking=booking, synthetic=synthetic(request)))


def link(params):
    try:
        with SessionLocal() as db:
            db.execute(text("SET LOCAL statement_timeout='1s'"))
            if params["booking"]:
                if at_capacity(db):
                    return
                linked = db.execute(text("""
                    UPDATE product_visits v SET booking_id=b.id, viewer_id=:uid
                    FROM bookings b WHERE v.journey=:journey AND v.visitor=:vid
                      AND v.business_id=b.business_id AND b.id=:booking
                      AND b.customer_user_id=:uid AND v.booking_id IS NULL
                      AND (v.viewer_id IS NULL OR v.viewer_id=:uid)
                      AND (v.registered_id IS NULL OR v.registered_id=:uid)
                      AND b.created_at >= v.started_at
                      AND b.created_at < v.started_at + interval '24 hours'
                """), params)
                if linked.rowcount:
                    db.execute(text("""
                        INSERT INTO product_daily(user_id, day, journey, occurred_at, synthetic)
                        SELECT :uid, (created_at AT TIME ZONE 'Asia/Almaty')::date, :journey,
                               created_at, :synthetic FROM bookings WHERE id=:booking
                        ON CONFLICT DO NOTHING
                    """), params)
            else:
                db.execute(text("""
                    UPDATE product_visits v SET registered_id=u.id FROM users u
                    WHERE v.journey=:journey AND v.visitor=:vid AND u.id=:uid
                      AND v.registered_id IS NULL AND v.viewer_id IS NULL
                      AND u.created_at >= v.viewed_at AND u.created_at < v.viewed_at + interval '7 days'
                """), params)
            db.commit()
    except SQLAlchemyError:
        logging.getLogger(__name__).warning("product_attribution_failed")
