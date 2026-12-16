from datetime import datetime, time
from typing import Literal
from urllib.parse import urlparse
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

from app.booking import BUSINESS_TIMEZONE


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")

    @field_validator("*", mode="before")
    @classmethod
    def trim(cls, value, info):
        if isinstance(value, str) and "password" not in info.field_name:
            return value.strip()
        return value


class RegisterInput(Input):
    email: EmailStr
    name: str = Field(min_length=1, max_length=160)
    password: str = Field(min_length=8, max_length=256)


class LoginInput(Input):
    email: EmailStr
    password: str


class PasswordChangeInput(Input):
    current_password: str
    new_password: str = Field(min_length=8, max_length=256)


class PasswordResetInput(Input):
    email: EmailStr


class PasswordResetConfirmInput(Input):
    email: EmailStr
    code: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")
    password: str = Field(min_length=8, max_length=256)


class PasswordResetSent(BaseModel):
    status: Literal["sent"] = "sent"


class PasswordResetTestCode(BaseModel):
    code: str


class PasswordChanged(BaseModel):
    status: Literal["changed"] = "changed"


class UserView(BaseModel):
    id: UUID
    name: str
    email: EmailStr
    role: str
    business_id: UUID | None = None


class SessionView(BaseModel):
    user: UserView


class ChatStartInput(Input):
    user_id: UUID


class ChatMessageInput(Input):
    body: str = Field(min_length=1, max_length=4000)


class ChatUserView(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    name: str
    role: str


class ChatConversationView(BaseModel):
    id: UUID
    user: ChatUserView
    last_message: str | None
    last_message_at: datetime | None
    unread_count: int


class ChatMessageView(BaseModel):
    id: UUID
    sender_id: UUID
    body: str
    created_at: datetime
    read_at: datetime | None


class AddonInput(Input):
    name: str = Field(min_length=1, max_length=160)
    price_kzt: int = Field(ge=0, le=10**12, strict=True)
    duration_minutes: int = Field(ge=0, le=1440, strict=True)


class AddonView(AddonInput):
    model_config = ConfigDict(from_attributes=True)
    id: UUID


class ServiceView(BaseModel):
    price_kzt: int
    addons: list[AddonView]
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    description: str | None
    duration_minutes: int
    buffer_minutes: int
    payment_mode: str
    deposit_kzt: int | None


class ServiceInput(Input):
    price_kzt: int = Field(ge=0, le=10**12, strict=True)
    addons: list[AddonInput] = Field(default_factory=list, max_length=100)
    name: str = Field(min_length=1, max_length=180)
    description: str | None = Field(default=None, max_length=4000)
    duration_minutes: int = Field(gt=0, le=1440)
    buffer_minutes: int = Field(default=0, ge=0, le=1440)
    payment_mode: Literal["none", "full", "deposit"] = "none"
    deposit_kzt: int | None = Field(default=None, ge=1, le=10**12, strict=True)

    @model_validator(mode="after")
    def check_payment(self):
        if self.payment_mode == "deposit":
            if self.deposit_kzt is None:
                raise ValueError("Укажите размер предоплаты")
            if self.deposit_kzt > self.price_kzt:
                raise ValueError("Предоплата не может быть больше цены услуги")
        elif self.deposit_kzt is not None:
            raise ValueError("Предоплата задаётся только для режима предоплаты")
        return self


class QualificationInput(Input):
    service_ids: list[UUID]


class EmployeeInput(QualificationInput):
    email: EmailStr
    name: str = Field(min_length=1, max_length=160)
    temporary_password: str = Field(min_length=8, max_length=256)


class HoursEntry(Input):
    weekday: int = Field(ge=0, le=6)
    opens_at: time
    closes_at: time


class EmployeeHoursEntry(HoursEntry):
    employee_user_id: UUID


class HoursInput(Input):
    business_hours: list[HoursEntry]
    employee_hours: list[EmployeeHoursEntry]


class BusinessHoursView(BaseModel):
    weekday: int
    opens_at: time
    closes_at: time


class PublicBusinessView(BaseModel):
    mode: str
    id: UUID
    name: str
    slug: str
    owner_user_id: UUID | None = None
    timezone: str
    address: str | None
    description: str | None
    phone: str | None
    instagram: str | None
    telegram: str | None
    whatsapp: str | None
    website: str | None
    photo_url: str | None
    hours: list[BusinessHoursView]
    services: list[ServiceView]


class ClientProfileInput(Input):
    name: str = Field(min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=2000)
    city_id: int | None = Field(default=None, ge=1)
    phone: str | None = Field(default=None, max_length=40, pattern=r"^\+?[0-9][0-9 ()-]{4,39}$")
    instagram: str | None = Field(default=None, max_length=300)
    telegram: str | None = Field(default=None, max_length=300)
    whatsapp: str | None = Field(default=None, max_length=300)
    website: str | None = Field(default=None, max_length=300)
    profile_visible: bool = True

    @field_validator(
        "description", "phone", "instagram", "telegram", "whatsapp", "website",
        mode="before",
    )
    @classmethod
    def blank_to_none(cls, value):
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @field_validator("instagram", "telegram", "whatsapp", "website")
    @classmethod
    def check_link(cls, value):
        if value is None:
            return value
        parsed = urlparse(value)
        if (
            parsed.scheme not in ("http", "https")
            or not parsed.netloc
            or any(ch.isspace() for ch in value)
        ):
            raise ValueError("Укажите ссылку, начинающуюся с http:// или https://")
        return value


class ClientProfileView(BaseModel):
    id: UUID
    name: str
    role: str
    description: str | None
    city_id: int | None
    phone: str | None
    instagram: str | None
    telegram: str | None
    whatsapp: str | None
    website: str | None
    profile_visible: bool
    photo_url: str | None


class PublicClientProfile(BaseModel):
    id: UUID
    name: str
    description: str | None
    city_id: int | None
    phone: str | None
    instagram: str | None
    telegram: str | None
    whatsapp: str | None
    website: str | None
    photo_url: str | None


class PhotoInput(Input):
    content_type: Literal["image/jpeg", "image/png", "image/webp"]
    data: str = Field(min_length=1, max_length=4_000_000)


class BookingInput(Input):
    business_slug: str
    service_id: UUID
    addon_ids: list[UUID]
    starts_at: datetime
    quote_version: str
    customer_address: str | None = Field(default=None, min_length=1, max_length=500)


class AddonSnapshot(AddonInput):
    model_config = ConfigDict(from_attributes=True)
    addon_id: UUID


class CustomerBooking(BaseModel):
    can_cancel: bool
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    service_id: UUID
    service_name: str
    base_price_kzt: int
    base_duration_minutes: int
    total_price_kzt: int
    duration_minutes: int
    buffer_minutes: int
    mode: str
    service_address: str
    start_at: datetime
    end_at: datetime
    status: str
    payment_required_kzt: int
    payment_status: str
    payment_expires_at: datetime | None
    paid_at: datetime | None
    addons: list[AddonSnapshot]

    @field_validator("start_at", "end_at")
    @classmethod
    def local_time(cls, value: datetime) -> datetime:
        return value.astimezone(BUSINESS_TIMEZONE)


class BookingView(CustomerBooking):
    customer_name: str
    job_status: str | None
    employee_user_id: UUID


class ConfirmInput(Input):
    employee_user_id: UUID


class ClientHistoryItem(BaseModel):
    id: UUID
    business_name: str
    service_name: str
    total_price_kzt: int
    start_at: datetime
    end_at: datetime
    status: str
    payment_status: str
    paid_at: datetime | None


class AdminClientView(BaseModel):
    user_id: UUID
    name: str
    email: EmailStr
    visits_completed: int
    visits_cancelled: int
    visits_total: int
    total_spent_kzt: int
    last_visit_at: datetime | None
    next_visit_at: datetime | None


class PaymentInitView(BaseModel):
    payment_id: UUID
    booking_id: UUID
    amount_kzt: int
    currency: str
    status: str
    test_mode: bool
    expires_at: datetime | None
    redirect_url: str | None


class PaymentSettingsInput(Input):
    merchant_id: str = Field(pattern=r"^[0-9]{1,64}$")
    secret: str | None = Field(default=None, max_length=512)
    test_mode: bool


class PaymentSettingsView(BaseModel):
    provider: Literal["freedompay"]
    merchant_id: str | None
    test_mode: bool
    configured: bool
    secret_set: bool
    encryption_ready: bool


class PaymentSimulationInput(Input):
    result: Literal["success", "failure"]


class PaymentSimulationView(BaseModel):
    payment_id: UUID
    payment_status: str
    booking_payment_status: str


class JobView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    booking_id: UUID
    assigned_employee_user_id: UUID
    status: str


class JobStatusInput(Input):
    status: str = Field(pattern="^(in_progress|completed)$")


class Location(Input):
    mode: Literal["at_business", "at_customer"]
    address: str | None = Field(max_length=500)

    @model_validator(mode="after")
    def check_address(self):
        if self.mode == "at_business" and not self.address:
            raise ValueError("Укажите адрес заведения")
        return self


class OwnerInput(RegisterInput, Location):
    template: Literal["cleaning", "car_wash", "barbershop"] | None = None
    slug: str = Field(pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$", max_length=100)
    business_name: str = Field(min_length=1, max_length=160)
    business_hours: list[HoursEntry]


class BusinessInput(Location):
    name: str = Field(min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=2000)
    phone: str | None = Field(default=None, max_length=40, pattern=r"^\+?[0-9][0-9 ()\-]{4,39}$")
    instagram: str | None = Field(default=None, max_length=300)
    telegram: str | None = Field(default=None, max_length=300)
    whatsapp: str | None = Field(default=None, max_length=300)
    website: str | None = Field(default=None, max_length=300)

    @field_validator("description", "phone", "instagram", "telegram", "whatsapp", "website", mode="before")
    @classmethod
    def blank_to_none(cls, value):
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @field_validator("instagram", "telegram", "whatsapp", "website")
    @classmethod
    def check_link(cls, value):
        if value is None:
            return value
        parsed = urlparse(value)
        if (
            parsed.scheme not in ("http", "https")
            or not parsed.netloc
            or any(ch.isspace() for ch in value)
        ):
            raise ValueError("Укажите ссылку, начинающуюся с http:// или https://")
        return value
