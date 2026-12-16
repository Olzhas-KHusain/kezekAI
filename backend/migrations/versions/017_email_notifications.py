"""Email notification delivery queue for Resend."""

from alembic import op

revision = "017_email_notifications"
down_revision = "016_early_slot_offers"


def upgrade():
    op.execute(
        """
        CREATE TABLE email_deliveries (
            id uuid PRIMARY KEY,
            event_id uuid NOT NULL REFERENCES booking_notice_events(id) ON DELETE CASCADE,
            user_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            kind varchar(32) NOT NULL,
            due_at timestamptz NOT NULL,
            status text NOT NULL DEFAULT 'pending',
            attempts integer NOT NULL DEFAULT 0,
            provider_id text,
            created_at timestamptz NOT NULL DEFAULT now(),
            UNIQUE(event_id, user_id, kind)
        )
        """
    )
    op.execute(
        "CREATE INDEX ix_email_due ON email_deliveries(due_at) WHERE status='pending'"
    )


def downgrade():
    op.execute("DROP TABLE email_deliveries")
