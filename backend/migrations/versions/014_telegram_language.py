"""Telegram language preference: ru, kk or en."""

from alembic import op

revision = "014_telegram_language"
down_revision = "013_company_profile"


def upgrade():
    op.execute(
        "ALTER TABLE users "
        "ADD COLUMN telegram_language varchar(2) NOT NULL DEFAULT 'ru' "
        "CHECK (telegram_language IN ('ru', 'kk', 'en'))"
    )


def downgrade():
    op.execute("ALTER TABLE users DROP COLUMN telegram_language")
