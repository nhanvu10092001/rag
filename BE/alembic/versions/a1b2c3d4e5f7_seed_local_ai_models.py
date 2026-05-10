"""seed local AI models (Ollama, HuggingFace TGI, vLLM, LM Studio)

Revision ID: a1b2c3d4e5f7
Revises: b7e0a9729d40
Create Date: 2026-05-10
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.sql import table, column

# revision identifiers, used by Alembic.
revision = "a1b2c3d4e5f7"
down_revision = "b7e0a9729d40"
branch_labels = None
depends_on = None


def upgrade() -> None:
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
            # ── Ollama models (local, no API key needed) ──────────────────
            {"model_id": "llama3.2", "name": "Llama 3.2 (Ollama)", "provider": "ollama",
             "is_active": True, "is_chat": True, "is_vision": False, "context_window": 128000,
             "description": "Meta Llama 3.2 — fast, open-source general model", "sort_order": 400},
            {"model_id": "llama3.2:1b", "name": "Llama 3.2 1B (Ollama)", "provider": "ollama",
             "is_active": True, "is_chat": True, "is_vision": False, "context_window": 128000,
             "description": "Llama 3.2 ultra-lightweight 1B model", "sort_order": 401},
            {"model_id": "codellama", "name": "Code Llama (Ollama)", "provider": "ollama",
             "is_active": True, "is_chat": True, "is_vision": False, "context_window": 16384,
             "description": "Meta Code Llama — optimized for code generation", "sort_order": 410},
            {"model_id": "gemma2", "name": "Gemma 2 (Ollama)", "provider": "ollama",
             "is_active": True, "is_chat": True, "is_vision": False, "context_window": 8192,
             "description": "Google Gemma 2 — lightweight open model", "sort_order": 420},
            {"model_id": "mistral", "name": "Mistral 7B (Ollama)", "provider": "ollama",
             "is_active": True, "is_chat": True, "is_vision": False, "context_window": 32768,
             "description": "Mistral AI 7B — efficient open model", "sort_order": 430},
            {"model_id": "phi3", "name": "Phi-3 Mini (Ollama)", "provider": "ollama",
             "is_active": True, "is_chat": True, "is_vision": False, "context_window": 128000,
             "description": "Microsoft Phi-3 — small but capable", "sort_order": 440},
            {"model_id": "qwen2.5", "name": "Qwen 2.5 (Ollama)", "provider": "ollama",
             "is_active": True, "is_chat": True, "is_vision": False, "context_window": 131072,
             "description": "Alibaba Qwen 2.5 — multilingual open model", "sort_order": 450},
            {"model_id": "deepseek-r1", "name": "DeepSeek R1 (Ollama)", "provider": "ollama",
             "is_active": True, "is_chat": True, "is_vision": False, "context_window": 65536,
             "description": "DeepSeek R1 — reasoning model", "sort_order": 460},
            {"model_id": "llava", "name": "LLaVA (Ollama)", "provider": "ollama",
             "is_active": True, "is_chat": True, "is_vision": True, "context_window": 4096,
             "description": "LLaVA — open-source vision-language model", "sort_order": 470},

            # ── HuggingFace TGI (self-hosted, no key) ─────────────────────
            {"model_id": "tgi-default", "name": "HuggingFace TGI", "provider": "huggingface",
             "is_active": True, "is_chat": True, "is_vision": False, "context_window": 4096,
             "description": "Self-hosted HuggingFace Text Generation Inference server", "sort_order": 500},

            # ── vLLM (self-hosted, no key) ────────────────────────────────
            {"model_id": "vllm-default", "name": "vLLM Server", "provider": "vllm",
             "is_active": True, "is_chat": True, "is_vision": False, "context_window": 4096,
             "description": "Self-hosted vLLM high-throughput inference server", "sort_order": 510},

            # ── LM Studio (local desktop, no key) ────────────────────────
            {"model_id": "lmstudio-default", "name": "LM Studio Local", "provider": "lmstudio",
             "is_active": True, "is_chat": True, "is_vision": False, "context_window": 4096,
             "description": "LM Studio local desktop LLM server", "sort_order": 520},
        ],
    )


def downgrade() -> None:
    # Remove seeded local models
    op.execute("""
        DELETE FROM ai_models
        WHERE provider IN ('ollama', 'huggingface', 'vllm', 'lmstudio')
        AND model_id IN (
            'llama3.2', 'llama3.2:1b', 'codellama', 'gemma2', 'mistral',
            'phi3', 'qwen2.5', 'deepseek-r1', 'llava',
            'tgi-default', 'vllm-default', 'lmstudio-default'
        )
    """)
