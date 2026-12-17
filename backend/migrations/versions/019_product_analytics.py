"""Nullable historical dates and bounded, private analytics for #130."""
from alembic import op

revision = "019_product_analytics"
down_revision = "018_merge_pricing"


def upgrade():
    op.execute("""
        CREATE OR REPLACE VIEW pricing_reporting AS
        SELECT campaign, visitor, id, plan, created_at, confirmed_at, team, city, business, role,
               dense_rank() OVER (PARTITION BY campaign ORDER BY email) AS contact, intent
        FROM pricing_leads;
        ALTER TABLE businesses ADD COLUMN created_at timestamptz,
          ADD COLUMN first_published_at timestamptz,
          ADD COLUMN creator_id uuid REFERENCES users(id),
          ADD COLUMN pilot_group uuid;
        ALTER TABLE users ADD COLUMN analytics_origin text NOT NULL DEFAULT 'UNKNOWN'
          CHECK (analytics_origin IN ('TEST/SYNTHETIC','INTERNAL','UNKNOWN','VERIFIED_EXTERNAL'));
        CREATE TABLE product_visits (
          journey uuid PRIMARY KEY, visitor uuid NOT NULL,
          page text NOT NULL CHECK (page IN ('home','catalog','company','booking','setup','pricing')),
          source text NOT NULL CHECK (source IN ('direct','referral','campaign','unknown')),
          business_id uuid REFERENCES businesses(id) ON DELETE CASCADE,
          viewer_id uuid REFERENCES users(id) ON DELETE CASCADE,
          registered_id uuid UNIQUE REFERENCES users(id) ON DELETE CASCADE,
          booking_id uuid UNIQUE REFERENCES bookings(id) ON DELETE CASCADE,
          viewed_at timestamptz NOT NULL DEFAULT clock_timestamp(),
          started_at timestamptz, synthetic boolean NOT NULL,
          CHECK (started_at IS NULL OR (page='booking' AND started_at >= viewed_at))
        );
        CREATE INDEX product_first_touch ON product_visits(visitor, viewed_at);
        CREATE INDEX product_visit_time ON product_visits(viewed_at);
        CREATE TABLE product_daily (
          user_id uuid REFERENCES users(id) ON DELETE CASCADE,
          day date NOT NULL DEFAULT (clock_timestamp() AT TIME ZONE 'Asia/Almaty')::date,
          occurred_at timestamptz NOT NULL DEFAULT clock_timestamp(),
          journey uuid NOT NULL, synthetic boolean NOT NULL,
          PRIMARY KEY(user_id,day)
        );
        CREATE INDEX product_activity_time ON product_daily(day, user_id);
        CREATE INDEX product_booking_time ON bookings(business_id, created_at);
        CREATE INDEX product_history ON status_events(business_id, entity_id, created_at)
          WHERE entity_type='booking';
        CREATE TABLE product_coverage (
          singleton boolean PRIMARY KEY DEFAULT true CHECK (singleton),
          since timestamptz NOT NULL DEFAULT clock_timestamp()
        );
        INSERT INTO product_coverage DEFAULT VALUES;
    """)


def downgrade():
    op.execute("""
        DROP TABLE product_daily, product_visits, product_coverage;
        DROP INDEX product_booking_time, product_history;
        ALTER TABLE businesses DROP COLUMN created_at, DROP COLUMN first_published_at,
          DROP COLUMN creator_id, DROP COLUMN pilot_group;
        ALTER TABLE users DROP COLUMN analytics_origin;
    """)
