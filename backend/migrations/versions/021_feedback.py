"""Private product feedback for #136."""
from alembic import op

revision = "021_feedback"
down_revision = "020_client_profiles"


def upgrade():
    op.execute("""
        CREATE TABLE product_feedback (
          id uuid PRIMARY KEY,
          created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
          source text NOT NULL DEFAULT 'in_app' CHECK (source = 'in_app'),
          author_id uuid REFERENCES users(id) ON DELETE SET NULL,
          segment text NOT NULL CHECK (segment IN ('customer','admin','employee')),
          category text NOT NULL CHECK (category IN
            ('bug','feature','usability','booking','pricing','general')),
          description text NOT NULL CHECK (length(description) BETWEEN 5 AND 1500),
          severity text CHECK (severity IN ('critical','high','medium','low')),
          priority text CHECK (priority IN ('P0','P1','P2','P3')),
          owner text,
          issue_number integer CHECK (issue_number > 0),
          resolution text,
          evidence text,
          first_response_at timestamptz CHECK (first_response_at >= created_at),
          triaged_at timestamptz CHECK (triaged_at >= created_at),
          resolved_at timestamptz,
          verified_at timestamptz,
          closed_at timestamptz,
          dismissed_at timestamptz,
          status text GENERATED ALWAYS AS (CASE
            WHEN dismissed_at IS NOT NULL THEN 'dismissed'
            WHEN closed_at IS NOT NULL THEN 'closed'
            WHEN verified_at IS NOT NULL THEN 'verified'
            WHEN resolved_at IS NOT NULL THEN 'resolved'
            WHEN issue_number IS NOT NULL THEN 'linked'
            WHEN triaged_at IS NOT NULL THEN 'triaged'
            ELSE 'new' END) STORED,
          CHECK (triaged_at IS NULL OR (severity IS NOT NULL AND priority IS NOT NULL
            AND coalesce(trim(owner),'') <> '')),
          CHECK (issue_number IS NULL OR triaged_at IS NOT NULL),
          CHECK (resolved_at IS NULL OR (issue_number IS NOT NULL AND resolved_at >= triaged_at
            AND coalesce(trim(resolution),'') <> '')),
          CHECK (verified_at IS NULL OR (resolved_at IS NOT NULL AND verified_at >= resolved_at
            AND coalesce(trim(evidence),'') <> '')),
          CHECK (dismissed_at IS NULL OR (triaged_at IS NOT NULL AND dismissed_at >= triaged_at
            AND issue_number IS NULL AND coalesce(trim(resolution),'') <> ''
            AND first_response_at IS NOT NULL AND dismissed_at >= first_response_at)),
          CHECK (closed_at IS NULL OR (verified_at IS NOT NULL AND closed_at >= verified_at
            AND first_response_at IS NOT NULL AND closed_at >= first_response_at))
        )
    """)


def downgrade():
    op.drop_table("product_feedback")
