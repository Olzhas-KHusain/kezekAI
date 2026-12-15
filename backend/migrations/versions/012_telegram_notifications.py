"""Telegram notification subscriptions and delivery queue."""

from alembic import op

revision = "012_telegram_notifications"
down_revision = "011_payments"


def upgrade():
    op.execute("""
        CREATE TABLE telegram_contacts (
            user_id uuid PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
            chat_id bigint UNIQUE,
            link_hash text,
            expires_at timestamptz,
            consent_at timestamptz
        )
    """)
    op.execute("""
        CREATE TABLE telegram_deliveries (
            id uuid PRIMARY KEY,
            event_id uuid NOT NULL REFERENCES booking_notice_events(id),
            user_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            kind varchar(32) NOT NULL,
            due_at timestamptz NOT NULL,
            status text NOT NULL DEFAULT 'pending',
            attempts integer NOT NULL DEFAULT 0,
            provider_id text,
            created_at timestamptz NOT NULL DEFAULT now(),
            UNIQUE(event_id, user_id, kind)
        )
    """)
    op.execute(
        "CREATE INDEX ix_telegram_due ON telegram_deliveries(due_at) WHERE status='pending'"
    )
    op.execute("""
        CREATE TABLE telegram_bot_state (
            id smallint PRIMARY KEY CHECK (id = 1),
            update_offset bigint NOT NULL DEFAULT 0
        )
    """)
    op.execute("INSERT INTO telegram_bot_state (id, update_offset) VALUES (1, 0)")


def downgrade():
    op.execute("DROP TABLE telegram_bot_state")
    op.execute("DROP TABLE telegram_deliveries")
    op.execute("DROP TABLE telegram_contacts")
