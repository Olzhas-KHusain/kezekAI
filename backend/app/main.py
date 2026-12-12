from fastapi import Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.db import initialize_database
from app.api import auth, public, bookings, admin, employee


API_PREFIX = "/api/v1"
app = FastAPI(title="KezekAI API", version="0.2.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.web_origin],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Idempotency-Key"],
)


@app.on_event("startup")
def on_startup():
    initialize_database()


@app.get("/health")
def health():
    return {"status": "ok"}


app.include_router(auth.router, prefix=API_PREFIX)
app.include_router(public.router, prefix=API_PREFIX)
app.include_router(bookings.router, prefix=API_PREFIX)
app.include_router(admin.router, prefix=API_PREFIX)
app.include_router(employee.router, prefix=API_PREFIX)


@app.exception_handler(RequestValidationError)
async def invalid_data(request: Request, exc: RequestValidationError):
    return JSONResponse({"detail":"Проверьте заполнение полей, адрес, дату и время"}, status_code=422)


@app.middleware("http")
async def protect_session(request: Request, call_next):
    if request.method in {"POST","PUT","PATCH","DELETE"} and request.headers.get("origin") not in (None,settings.web_origin):
        return JSONResponse({"detail":"Источник запроса запрещён"},status_code=403)
    response = await call_next(request)
    response.headers["Cache-Control"]="no-store"
    return response
