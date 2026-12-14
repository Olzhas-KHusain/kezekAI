from alembic import op

revision = "003_prices"
down_revision = "002_profile"


def upgrade():
    for statement in DDL.split(";"):
        if statement.strip():
            op.execute(statement)


DDL = """
ALTER TABLE services ADD COLUMN price_kzt bigint CHECK (price_kzt >= 0), ADD UNIQUE(business_id,id);
CREATE TABLE service_addons (
 id uuid PRIMARY KEY, business_id uuid NOT NULL, service_id uuid NOT NULL,
 name varchar(160) NOT NULL, price_kzt bigint NOT NULL CHECK(price_kzt > 0),
 duration_minutes integer NOT NULL CHECK(duration_minutes > 0), active boolean NOT NULL,
 FOREIGN KEY(business_id,service_id) REFERENCES services(business_id,id)
);
"""
