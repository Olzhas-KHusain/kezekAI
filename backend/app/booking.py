from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app.models import Booking, BookingStatus, Business, BusinessHours, EmployeeHours

BUSINESS_TIMEZONE = ZoneInfo("Asia/Almaty")
SLOT_STEP_MINUTES = 15


def local_time_range(db: Session, business: Business, employee_id, day: date):
    business_hours = (
        db.query(BusinessHours)
        .filter_by(business_id=business.id, weekday=day.weekday(), active=True)
        .one_or_none()
    )
    employee_hours = (
        db.query(EmployeeHours)
        .filter_by(
            business_id=business.id,
            employee_user_id=employee_id,
            weekday=day.weekday(),
            active=True,
        )
        .one_or_none()
    )
    if business_hours is None or employee_hours is None:
        return None
    opens = max(business_hours.opens_at, employee_hours.opens_at)
    closes = min(business_hours.closes_at, employee_hours.closes_at)
    return (opens, closes) if opens < closes else None


def available_starts(
    db: Session, business: Business, service, employee_id, day: date, exclude_id=None
):
    local_range = local_time_range(db, business, employee_id, day)
    if local_range is None:
        return []
    opens, closes = local_range
    start_local = datetime.combine(day, opens, BUSINESS_TIMEZONE)
    close_local = datetime.combine(day, closes, BUSINESS_TIMEZONE)
    duration = timedelta(minutes=service.duration_minutes)
    buffer = timedelta(minutes=service.buffer_minutes or 0)
    now = datetime.now(BUSINESS_TIMEZONE)
    existing = (
        db.query(Booking)
        .filter(
            Booking.employee_user_id == employee_id,
            Booking.status.in_([BookingStatus.REQUESTED.value, BookingStatus.CONFIRMED.value]),
            Booking.start_at < close_local.astimezone(now.tzinfo),
            Booking.end_at > start_local.astimezone(now.tzinfo) - timedelta(days=1),
        )
        .all()
    )
    candidate = start_local
    results = []
    while candidate + duration <= close_local:
        slot_start = candidate.astimezone(now.tzinfo)
        slot_end = slot_start + duration
        occupied_end = slot_end + buffer
        overlaps = any(
            slot_start < booking.end_at + timedelta(minutes=booking.buffer_minutes)
            and booking.start_at < occupied_end
            for booking in existing
            if booking.id != exclude_id
        )
        # The service plus its own buffer must fit in both the business and employee hours.
        if (
            slot_start > now
            and slot_end + buffer <= close_local.astimezone(now.tzinfo)
            and not overlaps
        ):
            results.append(slot_start)
        candidate += timedelta(minutes=SLOT_STEP_MINUTES)
    return results
