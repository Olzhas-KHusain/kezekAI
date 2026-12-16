"""Join pricing and email notification histories without changing either schema."""

revision = "018_merge_pricing"
down_revision = ("016_pricing", "017_email_notifications")
branch_labels = None
depends_on = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
