from alembic import op

revision = "008_discovery"
down_revision = "007_booking_notices"


def upgrade():
    op.execute("ALTER TABLE businesses ADD COLUMN city_id integer")
    op.execute("ALTER TABLE services ADD COLUMN category varchar(32)")
    op.execute("CREATE INDEX ix_business_city ON businesses(city_id)")
    op.execute("CREATE INDEX ix_service_category ON services(category)")


def downgrade():
    op.execute("ALTER TABLE services DROP COLUMN category")
    op.execute("ALTER TABLE businesses DROP COLUMN city_id")
