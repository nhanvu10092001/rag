"""add ai_models and user_api_keys tables

Revision ID: f1a2b3c4d5e6
Revises: d4e5f6a7b8c9
Create Date: 2026-05-08
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.sql import table, column

# revision identifiers, used by Alembic.
revision = "f1a2b3c4d5e6"
down_revision = "d4e5f6a7b8c9"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── 1. Create ai_models table ──────────────────────────────────────────
    op.create_table(
        "ai_models",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("model_id", sa.String(100), nullable=False),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("provider", sa.String(50), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true")),
        sa.Column("is_chat", sa.Boolean(), server_default=sa.text("true")),
        sa.Column("is_vision", sa.Boolean(), server_default=sa.text("false")),
        sa.Column("context_window", sa.Integer(), server_default=sa.text("4096")),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("sort_order", sa.Integer(), server_default=sa.text("0")),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_ai_models_model_id", "ai_models", ["model_id"], unique=True)
    op.create_index("ix_ai_models_provider", "ai_models", ["provider"])

    # ── 2. Create user_api_keys table ──────────────────────────────────────
    op.create_table(
        "user_api_keys",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("provider", sa.String(50), nullable=False),
        sa.Column("encrypted_key", sa.Text(), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true")),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["user_id"], ["accounts.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("user_id", "provider", name="uq_user_provider"),
    )
    op.create_index("ix_user_api_keys_user_id", "user_api_keys", ["user_id"])

    # ── 3. Seed default models ─────────────────────────────────────────────
    ai_models = table(
        "ai_models",
        column("model_id", sa.String),
        column("name", sa.String),
        column("provider", sa.String),
        column("is_active", sa.Boolean),
        column("is_chat", sa.Boolean),
        column("is_vision", sa.Boolean),
        column("context_window", sa.Integer),
        column("description", sa.Text),
        column("sort_order", sa.Integer),
    )

    op.bulk_insert(
        ai_models,
        [
            # OpenAI models
            {"model_id": "gpt-4o-mini", "name": "GPT-4o Mini", "provider": "openai",
             "is_active": True, "is_chat": True, "is_vision": True, "context_window": 128000,
             "description": "Fast, affordable small model for lightweight tasks", "sort_order": 10},
            {"model_id": "gpt-4o", "name": "GPT-4o", "provider": "openai",
             "is_active": True, "is_chat": True, "is_vision": True, "context_window": 128000,
             "description": "High-intelligence flagship model for complex tasks", "sort_order": 20},
            {"model_id": "gpt-4.1-mini", "name": "GPT-4.1 Mini", "provider": "openai",
             "is_active": True, "is_chat": True, "is_vision": True, "context_window": 1000000,
             "description": "Fast, affordable model with 1M context", "sort_order": 30},
            {"model_id": "gpt-4.1", "name": "GPT-4.1", "provider": "openai",
             "is_active": True, "is_chat": True, "is_vision": True, "context_window": 1000000,
             "description": "Flagship model with 1M context window", "sort_order": 40},
            {"model_id": "o4-mini", "name": "o4 Mini", "provider": "openai",
             "is_active": True, "is_chat": True, "is_vision": True, "context_window": 200000,
             "description": "Reasoning model for STEM and coding", "sort_order": 50},
            # Google Gemini models
            {"model_id": "gemini-2.0-flash", "name": "Gemini 2.0 Flash", "provider": "google",
             "is_active": True, "is_chat": True, "is_vision": True, "context_window": 1000000,
             "description": "Fast, versatile Gemini model", "sort_order": 100},
            {"model_id": "gemini-2.5-flash-preview-04-17", "name": "Gemini 2.5 Flash", "provider": "google",
             "is_active": True, "is_chat": True, "is_vision": True, "context_window": 1000000,
             "description": "Latest Gemini thinking model", "sort_order": 110},
            {"model_id": "gemini-2.5-pro-preview-05-06", "name": "Gemini 2.5 Pro", "provider": "google",
             "is_active": True, "is_chat": True, "is_vision": True, "context_window": 1000000,
             "description": "Most capable Gemini model", "sort_order": 120},
            # Anthropic Claude models
            {"model_id": "claude-sonnet-4-20250514", "name": "Claude Sonnet 4", "provider": "anthropic",
             "is_active": True, "is_chat": True, "is_vision": True, "context_window": 200000,
             "description": "Balanced intelligence and speed", "sort_order": 200},
            {"model_id": "claude-3-5-haiku-20241022", "name": "Claude 3.5 Haiku", "provider": "anthropic",
             "is_active": True, "is_chat": True, "is_vision": False, "context_window": 200000,
             "description": "Fast and affordable Claude model", "sort_order": 210},
            # Qwen models (via DashScope OpenAI-compatible API)
            {"model_id": "qwen-plus", "name": "Qwen Plus", "provider": "qwen",
             "is_active": True, "is_chat": True, "is_vision": False, "context_window": 131072,
             "description": "Alibaba Qwen balanced model", "sort_order": 300},
            {"model_id": "qwen-turbo", "name": "Qwen Turbo", "provider": "qwen",
             "is_active": True, "is_chat": True, "is_vision": False, "context_window": 131072,
             "description": "Alibaba Qwen fast model", "sort_order": 310},
        ],
    )

    # ── 4. Migrate existing openai_api_key → user_api_keys ─────────────────
    # This raw SQL copies any non-null encrypted keys from accounts table
    op.execute("""
        INSERT INTO user_api_keys (user_id, provider, encrypted_key, is_active)
        SELECT id, 'openai', openai_api_key, true
        FROM accounts
        WHERE openai_api_key IS NOT NULL AND openai_api_key != ''
        ON CONFLICT (user_id, provider) DO NOTHING
    """)


def downgrade() -> None:
    op.drop_table("user_api_keys")
    op.drop_index("ix_ai_models_provider", table_name="ai_models")
    op.drop_index("ix_ai_models_model_id", table_name="ai_models")
    op.drop_table("ai_models")
