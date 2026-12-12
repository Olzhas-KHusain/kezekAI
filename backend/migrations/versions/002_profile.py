from alembic import op

revision = "002_profile"
down_revision = "001_base"


def upgrade():
    for statement in DDL.split(";"):
        if statement.strip():
            op.execute(statement)


DDL = """
ALTER TABLE businesses ADD COLUMN mode varchar(20) CHECK (mode IN ('at_business','at_customer')),
    ADD COLUMN published boolean NOT NULL DEFAULT false;
ALTER TABLE businesses ADD CHECK (NOT published OR
    (mode IS NOT NULL AND (mode = 'at_customer' OR NULLIF(trim(address),'') IS NOT NULL)));
"""
