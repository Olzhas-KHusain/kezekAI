"""Company profile: description, contacts, social links and photo."""

from alembic import op

revision = "013_company_profile"
down_revision = "012_telegram_notifications"


def upgrade():
    op.execute(
        "ALTER TABLE businesses "
        "ADD COLUMN description text, "
        "ADD COLUMN phone varchar(40), "
        "ADD COLUMN instagram varchar(300), "
        "ADD COLUMN telegram varchar(300), "
        "ADD COLUMN whatsapp varchar(300), "
        "ADD COLUMN website varchar(300)"
    )
    op.execute("""
        CREATE TABLE business_photos (
            business_id uuid PRIMARY KEY REFERENCES businesses(id) ON DELETE CASCADE,
            content_type varchar(32) NOT NULL,
            data bytea NOT NULL,
            updated_at timestamptz NOT NULL DEFAULT now()
        )
    """)


def downgrade():
    op.execute("DROP TABLE business_photos")
    op.execute(
        "ALTER TABLE businesses "
        "DROP COLUMN website, "
        "DROP COLUMN whatsapp, "
        "DROP COLUMN telegram, "
        "DROP COLUMN instagram, "
        "DROP COLUMN phone, "
        "DROP COLUMN description"
    )
