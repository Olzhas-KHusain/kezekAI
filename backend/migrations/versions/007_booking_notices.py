"""Record booking changes for asynchronous notification delivery."""

from alembic import op

revision = "007_booking_notices"
down_revision = "006_history"


def upgrade():
    op.execute("""
        CREATE TABLE booking_notice_events (
            id uuid PRIMARY KEY,
            business_id uuid NOT NULL,
            booking_id uuid NOT NULL,
            actor_id uuid NOT NULL REFERENCES users(id),
            kind varchar(32) NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now(),
            FOREIGN KEY (business_id, booking_id) REFERENCES bookings(business_id, id)
        )
    """)
    op.execute("CREATE INDEX ix_booking_notice_time ON booking_notice_events(created_at, id)")

    op.execute("""
        CREATE TABLE whatsapp_contacts (
            user_id uuid PRIMARY KEY REFERENCES users(id),
            phone varchar(20) UNIQUE,
            consent_at timestamptz,
            challenge_hash text UNIQUE, expires_at timestamptz
        )
    """)
    op.execute("""
        CREATE TABLE whatsapp_deliveries (
            id uuid PRIMARY KEY, event_id uuid NOT NULL REFERENCES booking_notice_events(id),
            user_id uuid NOT NULL REFERENCES users(id), kind varchar(32) NOT NULL,
            due_at timestamptz NOT NULL, status text NOT NULL DEFAULT 'pending',
            attempts integer NOT NULL DEFAULT 0, provider_id text,
            UNIQUE(event_id, user_id, kind)
        )
    """)
    op.execute("CREATE INDEX ix_whatsapp_due ON whatsapp_deliveries(due_at) WHERE status='pending'")
