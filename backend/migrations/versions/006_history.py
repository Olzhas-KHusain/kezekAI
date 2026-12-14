from alembic import op

revision = "006_history"
down_revision = "005_snapshot"


def upgrade():
    for statement in DDL.split(";"):
        if statement.strip():
            op.execute(statement)


DDL = """
ALTER TABLE status_events DROP CONSTRAINT uq_status_event_idempotency,
 ADD UNIQUE (actor_user_id,request_key,entity_type,entity_id);
ALTER TABLE jobs ADD FOREIGN KEY (business_id,booking_id) REFERENCES bookings(business_id,id);
ALTER TABLE notification_outbox ADD UNIQUE (business_id,booking_id,provider);
"""
