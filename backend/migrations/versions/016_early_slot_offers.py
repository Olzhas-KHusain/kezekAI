"""Waiting list for an earlier slot and offers to move a booking."""

from alembic import op

revision = "016_early_slot_offers"
down_revision = "015_password_reset"


def upgrade():
    op.execute(
        """
        CREATE TABLE early_slot_watches (
            booking_id uuid PRIMARY KEY REFERENCES bookings(id) ON DELETE CASCADE,
            business_id uuid NOT NULL REFERENCES businesses(id) ON DELETE CASCADE,
            customer_user_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            active boolean NOT NULL DEFAULT true,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now()
        )
        """
    )
    op.execute(
        "CREATE INDEX ix_early_slot_watches_active "
        "ON early_slot_watches (business_id, active)"
    )
    op.execute(
        """
        CREATE TABLE early_slot_offers (
            id uuid PRIMARY KEY,
            watch_booking_id uuid NOT NULL REFERENCES early_slot_watches(booking_id)
                ON DELETE CASCADE,
            business_id uuid NOT NULL REFERENCES businesses(id) ON DELETE CASCADE,
            booking_id uuid NOT NULL REFERENCES bookings(id) ON DELETE CASCADE,
            new_start_at timestamptz NOT NULL,
            new_end_at timestamptz NOT NULL,
            status varchar(16) NOT NULL DEFAULT 'offered'
                CHECK (status IN ('offered', 'accepted', 'declined', 'expired', 'withdrawn')),
            expires_at timestamptz NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now(),
            responded_at timestamptz
        )
        """
    )
    op.execute(
        "CREATE UNIQUE INDEX uq_early_slot_offer_active "
        "ON early_slot_offers (booking_id) WHERE status='offered'"
    )


def downgrade():
    op.execute("DROP TABLE early_slot_offers")
    op.execute("DROP TABLE early_slot_watches")
