"""User profiles with public page and photo."""

from alembic import op

revision = "020_client_profiles"
down_revision = "019_chat"


def upgrade():
    op.execute(
        """
        ALTER TABLE users
            ADD COLUMN description text,
            ADD COLUMN city_id integer,
            ADD COLUMN phone varchar(40),
            ADD COLUMN instagram varchar(300),
            ADD COLUMN telegram varchar(300),
            ADD COLUMN whatsapp varchar(300),
            ADD COLUMN website varchar(300),
            ADD COLUMN profile_visible boolean NOT NULL DEFAULT true
        """
    )
    op.execute(
        """
        CREATE TABLE client_photos (
            user_id uuid PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
            content_type varchar(32) NOT NULL,
            data bytea NOT NULL,
            updated_at timestamptz NOT NULL DEFAULT now()
        )
        """
    )


def downgrade():
    op.execute("DROP TABLE client_photos")
    op.execute(
        """
        ALTER TABLE users
            DROP COLUMN profile_visible,
            DROP COLUMN website,
            DROP COLUMN whatsapp,
            DROP COLUMN telegram,
            DROP COLUMN instagram,
            DROP COLUMN phone,
            DROP COLUMN city_id,
            DROP COLUMN description
        """
    )
