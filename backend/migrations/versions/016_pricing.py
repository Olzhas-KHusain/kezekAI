"""Public pricing experiment, independent of business accounts."""

from alembic import op

revision = "016_pricing"
down_revision = "015_password_reset"


def upgrade():
    op.execute("""
        CREATE TABLE pricing_events (
            campaign timestamptz NOT NULL,
            visitor uuid NOT NULL,
            action text NOT NULL,
            plan text NOT NULL DEFAULT '',
            intent text NOT NULL DEFAULT '',
            created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
            PRIMARY KEY (campaign, visitor, action, plan, intent)
        )
    """)
    op.execute("""
        CREATE TABLE pricing_leads (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            campaign timestamptz NOT NULL,
            visitor uuid NOT NULL,
            plan text NOT NULL,
            intent text NOT NULL,
            city text NOT NULL,
            business text NOT NULL,
            team integer NOT NULL CHECK (team > 0),
            role text NOT NULL,
            email text NOT NULL,
            consent boolean NOT NULL CHECK (consent),
            created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
            issued_at timestamptz NOT NULL DEFAULT clock_timestamp(),
            token_hash text UNIQUE,
            confirmed_at timestamptz,
            UNIQUE (campaign, visitor, email, plan, intent)
        )
    """)
    op.execute("""
        CREATE VIEW pricing_reporting AS
        SELECT campaign, visitor, id, plan, created_at, confirmed_at, team, city, business, role,
               dense_rank() OVER (PARTITION BY campaign ORDER BY email) AS contact
        FROM pricing_leads
    """)
    op.execute("""
        CREATE TABLE pricing_limits (
            bucket text PRIMARY KEY,
            until_at timestamptz NOT NULL,
            hits integer NOT NULL
        )
    """)


def downgrade():
    op.execute("DROP VIEW pricing_reporting")
    for table in ("pricing_limits", "pricing_leads", "pricing_events"):
        op.drop_table(table)
