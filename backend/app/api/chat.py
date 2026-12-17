from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.models import User
from app.schemas import (
    ChatConversationView,
    ChatMessageInput,
    ChatMessageView,
    ChatStartInput,
    ChatUserView,
)
from app.security import current_user

router = APIRouter()


def other_participant(db: Session, conversation_id: UUID, user_id: UUID) -> UUID:
    other = db.scalar(
        text(
            """
            SELECT CASE WHEN user_low_id=:uid THEN user_high_id ELSE user_low_id END
            FROM chat_conversations
            WHERE id=:cid AND (user_low_id=:uid OR user_high_id=:uid)
        """
        ),
        {"cid": conversation_id, "uid": user_id},
    )
    if other is None:
        raise HTTPException(404, "Диалог не найден")
    return other


def conversation_view(db: Session, conversation_id: UUID, user_id: UUID):
    row = (
        db.execute(
            text(
                """
                SELECT c.id, c.updated_at,
                       u.id AS other_id, u.name AS other_name, u.role AS other_role,
                       (SELECT m.body FROM chat_messages m
                        WHERE m.conversation_id=c.id
                        ORDER BY m.created_at DESC, m.id DESC LIMIT 1) AS last_message,
                       (SELECT m.created_at FROM chat_messages m
                        WHERE m.conversation_id=c.id
                        ORDER BY m.created_at DESC, m.id DESC LIMIT 1) AS last_message_at,
                       (SELECT count(*) FROM chat_messages m
                        WHERE m.conversation_id=c.id
                          AND m.sender_id<>:uid AND m.read_at IS NULL) AS unread_count
                FROM chat_conversations c
                JOIN users u ON u.id = CASE
                    WHEN c.user_low_id=:uid THEN c.user_high_id ELSE c.user_low_id END
                WHERE c.id=:cid AND (c.user_low_id=:uid OR c.user_high_id=:uid)
            """
            ),
            {"cid": conversation_id, "uid": user_id},
        )
        .mappings()
        .first()
    )
    if row is None:
        raise HTTPException(404, "Диалог не найден")
    return dict(
        id=row["id"],
        user=dict(id=row["other_id"], name=row["other_name"], role=row["other_role"]),
        last_message=row["last_message"],
        last_message_at=row["last_message_at"],
        unread_count=row["unread_count"],
    )


@router.get("/chat/users", response_model=list[ChatUserView])
def search_users(
    q: str = Query(min_length=2, max_length=100),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    pattern = "%" + q.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
    return (
        db.query(User)
        .filter(
            User.active.is_(True),
            User.id != user.id,
            User.name.ilike(pattern, escape="\\") | User.email.ilike(pattern, escape="\\"),
        )
        .order_by(User.name, User.id)
        .limit(20)
        .all()
    )


@router.get("/chat/conversations", response_model=list[ChatConversationView])
def list_conversations(
    user: User = Depends(current_user), db: Session = Depends(get_db)
):
    rows = (
        db.execute(
            text(
                """
                SELECT c.id
                FROM chat_conversations c
                WHERE c.user_low_id=:uid OR c.user_high_id=:uid
                ORDER BY c.updated_at DESC, c.id DESC
            """
            ),
            {"uid": user.id},
        )
        .scalars()
        .all()
    )
    return [conversation_view(db, cid, user.id) for cid in rows]


@router.post("/chat/conversations", response_model=ChatConversationView)
def start_conversation(
    payload: ChatStartInput,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    if payload.user_id == user.id:
        raise HTTPException(422, "Нельзя начать чат с самим собой")
    target = db.query(User).filter_by(id=payload.user_id, active=True).first()
    if target is None:
        raise HTTPException(404, "Пользователь не найден")
    low, high = sorted((user.id, target.id))
    conversation_id = db.scalar(
        text(
            """
            INSERT INTO chat_conversations (id, user_low_id, user_high_id)
            VALUES (:id, :low, :high)
            ON CONFLICT (user_low_id, user_high_id)
            DO UPDATE SET updated_at=chat_conversations.updated_at
            RETURNING id
        """
        ),
        {"id": uuid4(), "low": low, "high": high},
    )
    db.commit()
    return conversation_view(db, conversation_id, user.id)


@router.get(
    "/chat/conversations/{conversation_id}/messages", response_model=list[ChatMessageView]
)
def list_messages(
    conversation_id: UUID,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    other_participant(db, conversation_id, user.id)
    db.execute(
        text(
            """
            UPDATE chat_messages SET read_at=now()
            WHERE conversation_id=:cid AND sender_id<>:uid AND read_at IS NULL
        """
        ),
        {"cid": conversation_id, "uid": user.id},
    )
    rows = (
        db.execute(
            text(
                """
                SELECT id, sender_id, body, created_at, read_at
                FROM chat_messages
                WHERE conversation_id=:cid
                ORDER BY created_at, id
            """
            ),
            {"cid": conversation_id},
        )
        .mappings()
        .all()
    )
    db.commit()
    return [dict(row) for row in rows]


@router.post(
    "/chat/conversations/{conversation_id}/messages",
    response_model=ChatMessageView,
    status_code=201,
)
def send_message(
    conversation_id: UUID,
    payload: ChatMessageInput,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    other = other_participant(db, conversation_id, user.id)
    message = (
        db.execute(
            text(
                """
                INSERT INTO chat_messages (id, conversation_id, sender_id, body)
                VALUES (:id, :cid, :sender, :body)
                RETURNING id, sender_id, body, created_at, read_at
            """
            ),
            {"id": uuid4(), "cid": conversation_id, "sender": user.id, "body": payload.body},
        )
        .mappings()
        .one()
    )
    db.execute(
        text("UPDATE chat_conversations SET updated_at=now() WHERE id=:cid"),
        {"cid": conversation_id},
    )
    if settings.telegram_enabled:
        db.execute(
            text(
                """
                INSERT INTO chat_notifications (id, message_id, user_id, chat_id)
                SELECT :id, :mid, c.user_id, c.chat_id
                FROM telegram_contacts c
                JOIN users u ON u.id=c.user_id
                WHERE c.user_id=:other AND u.active=true
                  AND c.consent_at IS NOT NULL AND c.chat_id IS NOT NULL
                ON CONFLICT (message_id, user_id) DO NOTHING
            """
            ),
            {"id": uuid4(), "mid": message["id"], "other": other},
        )
    db.commit()
    return dict(message)
