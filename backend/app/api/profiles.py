from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.company import decode_photo, photo_response
from app.db import get_db
from app.discovery import CITY_IDS
from app.models import ClientPhoto, User, now_utc
from app.schemas import (
    ClientProfileInput,
    ClientProfileView,
    PhotoInput,
    PublicClientProfile,
)
from app.security import current_user

router = APIRouter()


def profile_url(user_id: UUID, photo, *, own: bool = False) -> str | None:
    if not photo:
        return None
    path = "/profile/me/photo" if own else f"/public/clients/{user_id}/photo"
    return f"{path}?v={int(photo.updated_at.timestamp() * 1_000_000)}"


def profile_view(db: Session, user: User, *, own: bool) -> dict:
    photo = db.get(ClientPhoto, user.id)
    data = dict(
        id=user.id,
        name=user.name,
        description=user.description,
        city_id=user.city_id,
        phone=user.phone,
        instagram=user.instagram,
        telegram=user.telegram,
        whatsapp=user.whatsapp,
        website=user.website,
        photo_url=profile_url(user.id, photo, own=own),
    )
    if own:
        data.update(role=user.role, profile_visible=user.profile_visible)
    return data


@router.get("/profile/me", response_model=ClientProfileView)
def my_profile(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return profile_view(db, user, own=True)


@router.put("/profile/me", response_model=ClientProfileView)
def update_profile(
    payload: ClientProfileInput,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    if payload.city_id is not None and payload.city_id not in CITY_IDS:
        raise HTTPException(422, "Город не найден")
    user.name = payload.name
    user.description = payload.description
    user.city_id = payload.city_id
    user.phone = payload.phone
    user.instagram = payload.instagram
    user.telegram = payload.telegram
    user.whatsapp = payload.whatsapp
    user.website = payload.website
    user.profile_visible = payload.profile_visible
    db.commit()
    return profile_view(db, user, own=True)


@router.post("/profile/me/photo", response_model=ClientProfileView)
def upload_photo(
    payload: PhotoInput,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    raw, content_type = decode_photo(payload)
    photo = db.get(ClientPhoto, user.id)
    if photo:
        photo.data = raw
        photo.content_type = content_type
        photo.updated_at = now_utc()
    else:
        photo = ClientPhoto(user_id=user.id, content_type=content_type, data=raw)
        db.add(photo)
    db.commit()
    db.refresh(photo)
    return profile_view(db, user, own=True)


@router.get("/profile/me/photo")
def my_photo(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return photo_response(db.get(ClientPhoto, user.id))


@router.delete("/profile/me/photo", response_model=ClientProfileView)
def delete_photo(user: User = Depends(current_user), db: Session = Depends(get_db)):
    photo = db.get(ClientPhoto, user.id)
    if photo:
        db.delete(photo)
        db.commit()
    return profile_view(db, user, own=True)


def public_user(db: Session, user_id: UUID) -> User:
    user = db.get(User, user_id)
    if user is None or not user.active or not user.profile_visible:
        raise HTTPException(404, "Профиль не найден")
    return user


@router.get("/public/clients/{user_id}", response_model=PublicClientProfile)
def public_profile(user_id: UUID, db: Session = Depends(get_db)):
    return profile_view(db, public_user(db, user_id), own=False)


@router.get("/public/clients/{user_id}/photo")
def public_photo(user_id: UUID, db: Session = Depends(get_db)):
    public_user(db, user_id)
    return photo_response(db.get(ClientPhoto, user_id))
