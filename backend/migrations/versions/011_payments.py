revision = "011_payments"
down_revision = "010_owner_cities"

from alembic import op  # noqa: E402


def upgrade():
    op.execute(
        """
        ALTER TABLE businesses
            ADD COLUMN payment_merchant_id varchar(64),
            ADD COLUMN payment_secret_enc text,
            ADD COLUMN payment_test_mode boolean NOT NULL DEFAULT true
        """
    )
    op.execute(
        """
        ALTER TABLE services
            ADD COLUMN payment_mode varchar(10) NOT NULL DEFAULT 'none',
            ADD COLUMN deposit_kzt integer
        """
    )
    op.execute(
        """
        ALTER TABLE services ADD CONSTRAINT ck_service_payment_mode
        CHECK (payment_mode IN ('none', 'full', 'deposit'))
        """
    )
    op.execute(
        """
        ALTER TABLE services ADD CONSTRAINT ck_service_deposit
        CHECK (
            (payment_mode = 'deposit' AND deposit_kzt > 0 AND deposit_kzt <= price_kzt)
            OR (payment_mode <> 'deposit' AND deposit_kzt IS NULL)
        )
        """
    )
    op.execute(
        """
        ALTER TABLE bookings
            ADD COLUMN payment_required_kzt integer NOT NULL DEFAULT 0,
            ADD COLUMN payment_status varchar(12) NOT NULL DEFAULT 'none',
            ADD COLUMN payment_expires_at timestamptz,
            ADD COLUMN paid_at timestamptz
        """
    )
    op.execute(
        """
        ALTER TABLE bookings ADD CONSTRAINT ck_booking_payment_status
        CHECK (payment_status IN ('none', 'pending', 'paid', 'failed', 'expired'))
        """
    )
    op.execute(
        """
        ALTER TABLE bookings ADD CONSTRAINT ck_booking_payment_amount
        CHECK (payment_required_kzt >= 0)
        """
    )
    op.execute(
        """
        ALTER TABLE bookings ADD CONSTRAINT ck_booking_payment_expiry
        CHECK (
            (payment_status = 'pending' AND payment_required_kzt > 0
                AND payment_expires_at IS NOT NULL)
            OR payment_status <> 'pending'
        )
        """
    )
    op.execute(
        """
        CREATE TABLE payments (
            id uuid PRIMARY KEY,
            business_id uuid NOT NULL REFERENCES businesses(id) ON DELETE CASCADE,
            booking_id uuid NOT NULL REFERENCES bookings(id) ON DELETE CASCADE,
            provider varchar(32) NOT NULL DEFAULT 'freedompay',
            provider_payment_id varchar(64),
            redirect_url text,
            amount_kzt integer NOT NULL,
            currency char(3) NOT NULL DEFAULT 'KZT',
            status varchar(16) NOT NULL DEFAULT 'created',
            test_mode boolean NOT NULL DEFAULT true,
            raw_result jsonb,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT ck_payments_status CHECK (
                status IN ('created', 'pending', 'paid', 'failed', 'expired', 'mismatch')
            ),
            CONSTRAINT ck_payments_amount CHECK (amount_kzt > 0)
        )
        """
    )
    op.execute("CREATE INDEX ix_payments_booking_id ON payments(booking_id)")
    op.execute("CREATE INDEX ix_payments_business_id ON payments(business_id)")
    op.execute(
        """
        CREATE UNIQUE INDEX uq_payments_provider_payment
        ON payments(provider, provider_payment_id)
        WHERE provider_payment_id IS NOT NULL
        """
    )
    op.execute(
        """
        CREATE UNIQUE INDEX uq_payments_booking_active
        ON payments(booking_id) WHERE status IN ('created', 'pending')
        """
    )
    op.execute("CREATE INDEX ix_bookings_payment_status ON bookings(payment_status)")
    # Automatic hold expiry has no human actor; keep the audit trail honest.
    op.execute("ALTER TABLE status_events ALTER COLUMN actor_user_id DROP NOT NULL")


def downgrade():
    op.execute("DELETE FROM status_events WHERE actor_user_id IS NULL")
    op.execute("ALTER TABLE status_events ALTER COLUMN actor_user_id SET NOT NULL")
    op.execute("DROP INDEX ix_bookings_payment_status")
    op.execute("DROP TABLE payments")
    op.execute("ALTER TABLE bookings DROP CONSTRAINT ck_booking_payment_expiry")
    op.execute("ALTER TABLE bookings DROP CONSTRAINT ck_booking_payment_amount")
    op.execute("ALTER TABLE bookings DROP CONSTRAINT ck_booking_payment_status")
    op.execute(
        """
        ALTER TABLE bookings
            DROP COLUMN paid_at,
            DROP COLUMN payment_expires_at,
            DROP COLUMN payment_status,
            DROP COLUMN payment_required_kzt
        """
    )
    op.execute("ALTER TABLE services DROP CONSTRAINT ck_service_deposit")
    op.execute("ALTER TABLE services DROP CONSTRAINT ck_service_payment_mode")
    op.execute("ALTER TABLE services DROP COLUMN deposit_kzt, DROP COLUMN payment_mode")
    op.execute(
        """
        ALTER TABLE businesses
            DROP COLUMN payment_test_mode,
            DROP COLUMN payment_secret_enc,
            DROP COLUMN payment_merchant_id
        """
    )
