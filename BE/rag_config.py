"""
RAG configuration loader for .
Mirrors benchmark_be/app/llm_plugin_const.py, adapted to 's env vars.
"""

import os
import re
import yaml
from dotenv import load_dotenv
from logs import logger

load_dotenv()

RAG_CONFIG_PATH = os.getenv("RAG_CONFIG")

# ---------------------------------------------------------------------------
# Env-var placeholder resolver
# ---------------------------------------------------------------------------
_ENV_VAR_PATTERN = re.compile(r"\$\{(\w+)\}")


def _resolve_env_vars(obj):
    """Recursively walk a dict/list and replace '${VAR}' placeholders with
    the corresponding environment variable value.  If the env var is not set
    the placeholder string is left as-is so that downstream code can surface
    a clear error."""
    if isinstance(obj, dict):
        return {k: _resolve_env_vars(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_resolve_env_vars(item) for item in obj]
    if isinstance(obj, str):
        def _replacer(match):
            var_name = match.group(1)
            return os.getenv(var_name, match.group(0))  # keep placeholder if unset
        return _ENV_VAR_PATTERN.sub(_replacer, obj)
    return obj


def load_rag_config() -> dict:
    """Load RAG configuration from YAML file (RAG_CONFIG env var) or fall back to defaults."""

    if not RAG_CONFIG_PATH:
        logger.warning(
            "RAG_CONFIG env var is not set. "
            "Falling back to default config path './rag_config.yaml'."
        )
        config_path = os.path.join(os.path.dirname(__file__), "rag_config.yaml")
    else:
        config_path = RAG_CONFIG_PATH

    try:
        with open(config_path, "r") as f:
            config = yaml.safe_load(f)
    except FileNotFoundError:
        logger.error(f"RAG config file not found: {config_path}. Falling back to empty configuration.")
        config = {}

    # Resolve ${ENV_VAR} placeholders throughout the config tree
    config = _resolve_env_vars(config)

    logger.info(f"✓ Loaded RAG config from {config_path}")
    return config


llm_utils_rag_config = load_rag_config()
