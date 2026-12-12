"""Initial verified schema. Existing databases require an explicit baseline review."""

from alembic import op

revision = "001_base"
down_revision = None


def upgrade():
    op.execute("CREATE EXTENSION IF NOT EXISTS btree_gist")
    for statement in DDL.split(";"):
        if statement.strip():
            op.execute(statement)


DDL = """
CREATE TABLE users (
    id UUID NOT NULL,
    email VARCHAR(320) NOT NULL,
    name VARCHAR(160) NOT NULL,
    password_hash VARCHAR(512) NOT NULL,
    role VARCHAR(16) NOT NULL,
    active BOOLEAN NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT ck_users_role CHECK (role IN ('customer', 'employee', 'admin'))
);

CREATE UNIQUE INDEX ix_users_email ON users (email);

CREATE TABLE businesses (
    id UUID NOT NULL,
    name VARCHAR(200) NOT NULL,
    slug VARCHAR(100) NOT NULL,
    timezone VARCHAR(80) NOT NULL,
    address VARCHAR(500),
    opening_time TIME WITHOUT TIME ZONE NOT NULL,
    closing_time TIME WITHOUT TIME ZONE NOT NULL,
    active BOOLEAN NOT NULL,
    PRIMARY KEY (id)
);

CREATE UNIQUE INDEX ix_businesses_slug ON businesses (slug);

CREATE TABLE memberships (
    id UUID NOT NULL,
    business_id UUID NOT NULL,
    user_id UUID NOT NULL,
    role VARCHAR(16) NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT uq_membership_business_user UNIQUE (business_id, user_id),
    CONSTRAINT ck_memberships_role CHECK (role IN ('customer', 'employee', 'admin')),
    FOREIGN KEY(business_id) REFERENCES businesses (id) ON DELETE CASCADE,
    FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_memberships_business_id ON memberships (business_id);

CREATE INDEX ix_memberships_user_id ON memberships (user_id);

CREATE TABLE services (
    id UUID NOT NULL,
    business_id UUID NOT NULL,
    name VARCHAR(180) NOT NULL,
    description TEXT,
    duration_minutes INTEGER NOT NULL,
    buffer_minutes INTEGER NOT NULL,
    active BOOLEAN NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT ck_service_duration_positive CHECK (duration_minutes > 0),
    CONSTRAINT ck_service_buffer_nonnegative CHECK (buffer_minutes >= 0),
    FOREIGN KEY(business_id) REFERENCES businesses (id) ON DELETE CASCADE
);

CREATE INDEX ix_services_business_id ON services (business_id);

CREATE TABLE business_hours (
    id UUID NOT NULL,
    business_id UUID NOT NULL,
    weekday INTEGER NOT NULL,
    opens_at TIME WITHOUT TIME ZONE NOT NULL,
    closes_at TIME WITHOUT TIME ZONE NOT NULL,
    active BOOLEAN NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT uq_business_hours_day UNIQUE (business_id, weekday),
    FOREIGN KEY(business_id) REFERENCES businesses (id) ON DELETE CASCADE
);

CREATE INDEX ix_business_hours_business_id ON business_hours (business_id);

CREATE TABLE employee_hours (
    id UUID NOT NULL,
    business_id UUID NOT NULL,
    employee_user_id UUID NOT NULL,
    weekday INTEGER NOT NULL,
    opens_at TIME WITHOUT TIME ZONE NOT NULL,
    closes_at TIME WITHOUT TIME ZONE NOT NULL,
    active BOOLEAN NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT uq_employee_hours_day UNIQUE (business_id, employee_user_id, weekday),
    FOREIGN KEY(business_id) REFERENCES businesses (id) ON DELETE CASCADE,
    FOREIGN KEY(employee_user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_employee_hours_business_id ON employee_hours (business_id);

CREATE INDEX ix_employee_hours_employee_user_id ON employee_hours (employee_user_id);

CREATE TABLE status_events (
    id UUID NOT NULL,
    business_id UUID NOT NULL,
    entity_type VARCHAR(16) NOT NULL,
    entity_id UUID NOT NULL,
    from_status VARCHAR(16) NOT NULL,
    to_status VARCHAR(16) NOT NULL,
    actor_user_id UUID NOT NULL,
    request_key VARCHAR(120) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT uq_status_event_idempotency UNIQUE (actor_user_id, request_key),
    FOREIGN KEY(business_id) REFERENCES businesses (id) ON DELETE CASCADE,
    FOREIGN KEY(actor_user_id) REFERENCES users (id)
);

CREATE INDEX ix_status_events_entity_id ON status_events (entity_id);

CREATE INDEX ix_status_events_business_id ON status_events (business_id);

CREATE TABLE integration_states (
    id UUID NOT NULL,
    business_id UUID NOT NULL,
    kind VARCHAR(32) NOT NULL,
    provider VARCHAR(100),
    enabled BOOLEAN NOT NULL,
    status VARCHAR(32) NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT uq_business_integration_kind UNIQUE (business_id, kind),
    FOREIGN KEY(business_id) REFERENCES businesses (id) ON DELETE CASCADE
);

CREATE INDEX ix_integration_states_business_id ON integration_states (business_id);

CREATE TABLE bookings (
    id UUID NOT NULL,
    business_id UUID NOT NULL,
    customer_user_id UUID NOT NULL,
    service_id UUID NOT NULL,
    employee_user_id UUID NOT NULL,
    start_at TIMESTAMP WITH TIME ZONE NOT NULL,
    end_at TIMESTAMP WITH TIME ZONE NOT NULL,
    buffer_minutes INTEGER NOT NULL,
    status VARCHAR(16) NOT NULL,
    request_text TEXT,
    idempotency_key VARCHAR(120) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT uq_booking_customer_idempotency UNIQUE (customer_user_id, idempotency_key),
    CONSTRAINT ck_booking_status CHECK (status IN ('requested', 'confirmed', 'cancelled', 'completed')),
    CONSTRAINT ex_booking_employee_time_overlap EXCLUDE USING gist (employee_user_id WITH =, tsrange(start_at AT TIME ZONE 'UTC', (end_at AT TIME ZONE 'UTC') + buffer_minutes * interval '1 minute', '[)') WITH &&) WHERE (status IN ('requested', 'confirmed')),
    FOREIGN KEY(business_id) REFERENCES businesses (id) ON DELETE CASCADE,
    FOREIGN KEY(customer_user_id) REFERENCES users (id),
    FOREIGN KEY(service_id) REFERENCES services (id),
    FOREIGN KEY(employee_user_id) REFERENCES users (id)
);

CREATE INDEX ix_bookings_start_at ON bookings (start_at);

CREATE INDEX ix_bookings_status ON bookings (status);

CREATE INDEX ix_bookings_employee_user_id ON bookings (employee_user_id);

CREATE INDEX ix_bookings_business_id ON bookings (business_id);

CREATE INDEX ix_bookings_customer_user_id ON bookings (customer_user_id);

CREATE INDEX ix_bookings_service_id ON bookings (service_id);

CREATE TABLE jobs (
    id UUID NOT NULL,
    business_id UUID NOT NULL,
    booking_id UUID NOT NULL,
    assigned_employee_user_id UUID NOT NULL,
    status VARCHAR(16) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT ck_job_status CHECK (status IN ('assigned', 'in_progress', 'completed', 'cancelled')),
    FOREIGN KEY(business_id) REFERENCES businesses (id) ON DELETE CASCADE,
    UNIQUE (booking_id),
    FOREIGN KEY(booking_id) REFERENCES bookings (id) ON DELETE CASCADE,
    FOREIGN KEY(assigned_employee_user_id) REFERENCES users (id)
);

CREATE INDEX ix_jobs_status ON jobs (status);

CREATE INDEX ix_jobs_business_id ON jobs (business_id);

CREATE INDEX ix_jobs_assigned_employee_user_id ON jobs (assigned_employee_user_id);

CREATE TABLE notification_outbox (
    id UUID NOT NULL,
    business_id UUID NOT NULL,
    booking_id UUID NOT NULL,
    provider VARCHAR(32) NOT NULL,
    state VARCHAR(16) NOT NULL,
    attempts INTEGER NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL,
    PRIMARY KEY (id),
    FOREIGN KEY(business_id) REFERENCES businesses (id) ON DELETE CASCADE,
    FOREIGN KEY(booking_id) REFERENCES bookings (id) ON DELETE CASCADE
);

CREATE INDEX ix_notification_outbox_booking_id ON notification_outbox (booking_id);

CREATE INDEX ix_notification_outbox_state ON notification_outbox (state);

CREATE INDEX ix_notification_outbox_business_id ON notification_outbox (business_id);
"""
