from alembic import op
revision = "009_flexible_addons"
down_revision = "008_discovery"

def upgrade():
    op.execute("ALTER TABLE service_addons DROP CONSTRAINT service_addons_price_kzt_check")
    op.execute("ALTER TABLE service_addons DROP CONSTRAINT service_addons_duration_minutes_check")
    op.execute("ALTER TABLE service_addons ADD CONSTRAINT service_addons_price_kzt_check CHECK(price_kzt >= 0)")
    op.execute("ALTER TABLE service_addons ADD CONSTRAINT service_addons_duration_minutes_check CHECK(duration_minutes >= 0)")
