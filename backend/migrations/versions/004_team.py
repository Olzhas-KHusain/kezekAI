from alembic import op

revision = "004_team"
down_revision = "003_prices"


def upgrade():
    for statement in DDL.split(";"):
        if statement.strip():
            op.execute(statement)


DDL = """
CREATE TABLE employee_services (
 business_id uuid NOT NULL, employee_user_id uuid NOT NULL, service_id uuid NOT NULL,
 PRIMARY KEY(business_id,employee_user_id,service_id),
 FOREIGN KEY (business_id,employee_user_id) REFERENCES memberships(business_id,user_id),
 FOREIGN KEY (business_id,service_id) REFERENCES services(business_id,id)
);
"""
