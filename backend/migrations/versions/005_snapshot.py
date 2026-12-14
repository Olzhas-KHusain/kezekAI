from alembic import op

revision = "005_snapshot"
down_revision = "004_team"


def upgrade():
    for statement in DDL.split(";"):
        if statement.strip():
            op.execute(statement)


DDL = """
ALTER TABLE bookings ADD COLUMN service_name varchar(180),
 ADD COLUMN base_price_kzt bigint, ADD COLUMN base_duration_minutes int,
 ADD COLUMN total_price_kzt bigint, ADD COLUMN duration_minutes int,
 ADD COLUMN mode varchar(20), ADD COLUMN service_address varchar(500),
 ADD UNIQUE (business_id,id),
 ADD FOREIGN KEY (business_id,service_id) REFERENCES services(business_id,id),
 ADD FOREIGN KEY (business_id,employee_user_id) REFERENCES memberships(business_id,user_id);
ALTER TABLE bookings ADD CONSTRAINT valid_snapshot CHECK (
 service_name IS NOT NULL AND base_price_kzt IS NOT NULL AND base_price_kzt >= 0
 AND total_price_kzt IS NOT NULL AND total_price_kzt >= base_price_kzt
 AND base_duration_minutes IS NOT NULL AND base_duration_minutes > 0 AND duration_minutes IS NOT NULL
 AND duration_minutes >= base_duration_minutes AND mode IS NOT NULL AND mode IN ('at_customer','at_business')
 AND NULLIF(trim(service_address),'') IS NOT NULL
 AND end_at = start_at + duration_minutes * interval '1 minute') NOT VALID;
CREATE TABLE booking_addons (
 business_id uuid NOT NULL, booking_id uuid NOT NULL, addon_id uuid NOT NULL REFERENCES service_addons(id),
 name varchar(160) NOT NULL, price_kzt bigint NOT NULL, duration_minutes int NOT NULL,
 PRIMARY KEY(booking_id,addon_id), FOREIGN KEY(business_id,booking_id) REFERENCES bookings(business_id,id)
);
CREATE TABLE command_receipts (
 actor_user_id uuid NOT NULL REFERENCES users(id), request_key varchar(120) NOT NULL,
 operation varchar(32) NOT NULL, fingerprint varchar(64) NOT NULL, resource_id uuid NOT NULL,
 PRIMARY KEY(actor_user_id,request_key)
);
"""
