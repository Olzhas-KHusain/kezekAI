"""Direct user-to-user chat and Telegram notifications about new messages."""

from alembic import op

revision = "019_chat"
down_revision = "019_product_analytics"


def upgrade():
    op.execute(
        """
        CREATE TABLE chat_conversations (
            id uuid PRIMARY KEY,
            user_low_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            user_high_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            UNIQUE (user_low_id, user_high_id),
            CHECK (user_low_id < user_high_id)
        )
        """
    )
    op.execute(
        "CREATE INDEX ix_chat_conversations_low ON chat_conversations(user_low_id)"
    )
    op.execute(
        "CREATE INDEX ix_chat_conversations_high ON chat_conversations(user_high_id)"
    )
    op.execute(
        """
        CREATE TABLE chat_messages (
            id uuid PRIMARY KEY,
            conversation_id uuid NOT NULL REFERENCES chat_conversations(id) ON DELETE CASCADE,
            sender_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            body text NOT NULL CHECK (char_length(body) BETWEEN 1 AND 4000),
            created_at timestamptz NOT NULL DEFAULT now(),
            read_at timestamptz
        )
        """
    )
    op.execute(
        "CREATE INDEX ix_chat_messages_conversation ON chat_messages(conversation_id, created_at)"
    )
    op.execute(
        """
        CREATE TABLE chat_notifications (
            id uuid PRIMARY KEY,
            message_id uuid NOT NULL REFERENCES chat_messages(id) ON DELETE CASCADE,
            user_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            chat_id bigint NOT NULL,
            due_at timestamptz NOT NULL DEFAULT now(),
            status text NOT NULL DEFAULT 'pending',
            attempts integer NOT NULL DEFAULT 0,
            provider_id text,
            created_at timestamptz NOT NULL DEFAULT now(),
            UNIQUE (message_id, user_id)
        )
        """
    )
    op.execute(
        "CREATE INDEX ix_chat_notifications_due ON chat_notifications(due_at) WHERE status='pending'"
    )


def downgrade():
    op.execute("DROP TABLE chat_notifications")
    op.execute("DROP TABLE chat_messages")
    op.execute("DROP TABLE chat_conversations")
