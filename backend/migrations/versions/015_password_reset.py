"""One-time password reset codes sent through Telegram."""

from alembic import op

revision = "015_password_reset"
down_revision = "014_telegram_language"


def upgrade():
    op.execute(
        """
        CREATE TABLE password_resets (
            id uuid PRIMARY KEY,
            user_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            code_hash text NOT NULL,
            attempts integer NOT NULL DEFAULT 0,
            expires_at timestamptz NOT NULL,
            used_at timestamptz,
            created_at timestamptz NOT NULL DEFAULT now()
        )
        """
    )
    op.execute(
        "CREATE INDEX ix_password_resets_user ON password_resets (user_id, created_at DESC)"
    )


def downgrade():
    op.execute("DROP TABLE password_resets")
