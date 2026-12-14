from alembic import op
from sqlalchemy import text
revision = "010_owner_cities"
down_revision = "009_flexible_addons"

# Frozen mapping of unambiguous old selections to the owner's CSV IDs.
MAPPING = {1526273: 1, 1526384: 2, 1518980: 3, 1519422: 4, 1525988: 5, 1520885: 6, 1519275: 7, 1524606: 11, 1524302: 12, 1521230: 15, 1518781: 16, 1519244: 18, 608679: 22, 609404: 24, 609924: 26, 1519948: 27, 1523741: 29, 1519931: 30, 1518518: 31, 13439738: 32, 609123: 33, 1520316: 34, 1517060: 36, 1521370: 37, 1519395: 38, 1519226: 39, 1516905: 40, 1516788: 41, 1518542: 44, 1519691: 46, 608668: 50, 1525798: 54, 1519934: 55, 1519725: 57, 1518262: 58, 1519327: 59, 1519928: 60, 1516601: 62, 1521315: 63, 1519843: 64, 1519922: 66, 1526265: 67, 12428727: 68, 607610: 71, 609906: 72, 1520240: 73, 1524325: 75, 1520172: 76, 1525014: 77, 1521153: 78, 1524385: 83, 1522751: 84, 1521379: 85, 1519673: 86, 1516589: 88, 1520692: 90}

def upgrade():
    op.execute("ALTER TABLE businesses ADD COLUMN legacy_city_id integer")
    op.execute("UPDATE businesses SET legacy_city_id=city_id, city_id=NULL")
    for old,new in MAPPING.items():
        op.get_bind().execute(text("UPDATE businesses SET city_id=:new WHERE legacy_city_id=:old"),{"old":old,"new":new})


def downgrade():
    # Restore the previous IDs: unmapped selections keep their saved legacy value,
    # mapped ones are translated back through the frozen mapping.
    op.execute("UPDATE businesses SET city_id=legacy_city_id WHERE city_id IS NULL")
    for old,new in MAPPING.items():
        op.get_bind().execute(text("UPDATE businesses SET city_id=:old WHERE city_id=:new"),{"old":old,"new":new})
    op.execute("ALTER TABLE businesses DROP COLUMN legacy_city_id")
