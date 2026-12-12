from datetime import date, datetime, time
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class RegisterInput(BaseModel):
    email: EmailStr
    name: str = Field(min_length=1, max_length=160)
    password: str = Field(min_length=12, max_length=256)


class LoginInput(BaseModel):
    email: EmailStr
    password: str


class UserView(BaseModel):
    id: UUID
    name: str
    email: EmailStr
    role: str
    business_id: UUID | None = None


class SessionView(BaseModel):
    user: UserView


class ServiceView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    description: str | None
    duration_minutes: int
    buffer_minutes: int


class ServiceInput(BaseModel):
    name: str = Field(min_length=1, max_length=180)
    description: str | None = Field(default=None, max_length=4000)
    duration_minutes: int = Field(gt=0, le=1440)
    buffer_minutes: int = Field(default=0, ge=0, le=1440)


class EmployeeInput(BaseModel):
    email: EmailStr
    name: str = Field(min_length=1, max_length=160)
    temporary_password: str = Field(min_length=12, max_length=256)


class HoursEntry(BaseModel):
    weekday: int = Field(ge=0, le=6)
    opens_at: time
    closes_at: time


class EmployeeHoursEntry(HoursEntry):
    employee_user_id: UUID


class HoursInput(BaseModel):
    business_hours: list[HoursEntry]
    employee_hours: list[EmployeeHoursEntry]


class PublicBusinessView(BaseModel):
    id: UUID
    name: str
    slug: str
    timezone: str
    address: str | None
    services: list[ServiceView]


class RecommendationInput(BaseModel):
    request_text: str = Field(min_length=2, max_length=2000)
    preferred_date: date | None = None


class RecommendationCandidate(BaseModel):
    service_id: UUID
    service_name: str
    starts_at: datetime
    reason: str


class RecommendationView(BaseModel):
    source: str
    candidates: list[RecommendationCandidate]


class BookingInput(BaseModel):
    business_slug: str
    service_id: UUID
    employee_user_id: UUID
    starts_at: datetime
    request_text: str | None = Field(default=None, max_length=2000)


class BookingView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    service_id: UUID
    employee_user_id: UUID
    start_at: datetime
    end_at: datetime
    buffer_minutes: int
    status: str


class ConfirmInput(BaseModel):
    employee_user_id: UUID


class JobView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    booking_id: UUID
    assigned_employee_user_id: UUID
    status: str


class JobStatusInput(BaseModel):
    status: str = Field(pattern="^(in_progress|completed)$")
