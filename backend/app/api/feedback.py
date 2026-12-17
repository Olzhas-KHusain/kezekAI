"""Private product intake. No business or user-facing read API."""
from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import User
from app.pricing import limit
from app.security import current_user

router = APIRouter()


class FeedbackInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    category: Literal["bug", "feature", "usability", "booking", "pricing", "general"]
    description: str = Field(min_length=5, max_length=1500, pattern=r"^[^\s\x00][^\x00]*[^\s\x00]$")


class FeedbackReceipt(BaseModel):
    id: UUID


@router.post("/feedback", status_code=201)
def submit_feedback(
    body: FeedbackInput,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> FeedbackReceipt:
    limit(db, f"feedback:{user.id}", 5)
    receipt = FeedbackReceipt(id=uuid4())
    db.execute(text("""
        INSERT INTO product_feedback (id, author_id, segment, category, description)
        VALUES (:id, :author, :segment, :category, :description)
    """), dict(id=receipt.id, author=user.id, segment=user.role, **body.model_dump()))
    db.commit()
    return receipt
