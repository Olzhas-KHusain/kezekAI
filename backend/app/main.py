from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app import analytics, pricing
from app.api import admin, auth, bookings, chat, early_slot, employee, profiles, public, telegram, whatsapp
from app.api import feedback
from app.api import payments as payments_api
from app.config import settings
from app.db import engine, initialize_database
from app.discovery import router as discovery_router
from app.telemetry import instrument

API_PREFIX = "/api/v1"


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_database()
    yield


app = FastAPI(title="KezekAI API", version="2.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.web_origin],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Idempotency-Key", "X-Journey"],
    expose_headers=["X-Trace-Id"],
)


@app.get("/health")
def health():
    return {"status": "ok"}


app.include_router(analytics.router, prefix=API_PREFIX)
app.include_router(pricing.router, prefix=API_PREFIX)
app.include_router(discovery_router, prefix=API_PREFIX)
app.include_router(whatsapp.webhook)
app.include_router(whatsapp.router, prefix=API_PREFIX)
app.include_router(telegram.router, prefix=API_PREFIX)
app.include_router(auth.router, prefix=API_PREFIX)
app.include_router(public.router, prefix=API_PREFIX)
app.include_router(bookings.router, prefix=API_PREFIX)
app.include_router(feedback.router, prefix=API_PREFIX)
app.include_router(chat.router, prefix=API_PREFIX)
app.include_router(profiles.router, prefix=API_PREFIX)
app.include_router(early_slot.router, prefix=API_PREFIX)
app.include_router(payments_api.router, prefix=API_PREFIX)
if settings.payments_fake_enabled:
    app.include_router(payments_api.test_router, prefix=API_PREFIX)
app.include_router(admin.router, prefix=API_PREFIX)
app.include_router(employee.router, prefix=API_PREFIX)


@app.exception_handler(RequestValidationError)
async def invalid_data(request: Request, exc: RequestValidationError):
    return JSONResponse(
        {"detail": "Проверьте заполнение полей, адрес, дату и время"}, status_code=422
    )


@app.middleware("http")
async def protect_session(request: Request, call_next):
    if request.method in {"POST", "PUT", "PATCH", "DELETE"} and request.headers.get(
        "origin"
    ) not in (None, settings.web_origin):
        return JSONResponse({"detail": "Источник запроса запрещён"}, status_code=403)
    response = await call_next(request)
    if "cache-control" not in response.headers:
        response.headers["Cache-Control"] = "no-store"
    return response


instrument(app, engine, API_PREFIX)
