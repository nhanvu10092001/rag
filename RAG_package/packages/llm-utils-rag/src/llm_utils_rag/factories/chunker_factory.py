"""Factory for creating semantic chunker instances for RAG applications."""

from typing import Any, Dict, Optional

from langchain_core.embeddings import Embeddings
from langchain_core.language_models import BaseLLM


class ChunkerFactory:
    """Factory for creating semantic chunker instances for RAG applications."""

    _providers = {}

    @classmethod
    def register_provider(cls, name: str, factory_func):
        """Register a new chunker provider factory function."""
        cls._providers[name.lower()] = factory_func

    @classmethod
    def create_chunker(
        cls,
        config: Dict[str, Any],
        embeddings: Embeddings,
        llm: Optional[BaseLLM] = None,
        **kwargs: Any,
    ):
        """Create a chunker instance based on configuration."""
        provider = config.get("provider", "standard").lower()
        provider_config = config.get(provider, {})

        if provider not in cls._providers:
            # Try to import common providers
            cls._try_register_common_providers()

        if provider not in cls._providers:
            raise ValueError(f"Unsupported chunker provider: {provider}")

        # Pass common arguments and provider-specific config as kwargs
        return cls._providers[provider](
            embeddings=embeddings,
            llm=llm,
            config=provider_config,
            **kwargs,
        )

    @classmethod
    def _try_register_common_providers(cls):
        """Register common chunker providers."""

        # Try Semantic Chunker
        try:
            from ..utils.chunk_utils import SemanticChunkerCustom

            def create_semantic_chunker(
                embeddings: Embeddings,
                llm: Optional[BaseLLM] = None,
                config: Optional[Dict[str, Any]] = None,
                **kwargs,
            ):
                config = config or {}
                return SemanticChunkerCustom(
                    embeddings=embeddings,
                    llm=llm,
                    breakpoint_threshold_type=config.get("breakpoint_threshold_type", "percentile"),
                    breakpoint_threshold_amount=config.get("breakpoint_threshold_amount", None),
                    number_of_chunks=config.get("number_of_chunks", None),
                    enable_category_detection=config.get("enable_category_detection", True),
                    embedding_batch_size=config.get("embedding_batch_size", 20),
                    **kwargs
                )

            cls.register_provider("semantic", create_semantic_chunker)

        except ImportError:
            pass




        # Try Standard RecursiveCharacterTextSplitter
        try:
            from langchain_text_splitters import RecursiveCharacterTextSplitter

            def create_standard_chunker(
                embeddings: Embeddings = None,
                llm: Optional[BaseLLM] = None,
                config: Optional[Dict[str, Any]] = None,
                **kwargs,
            ):
                config = config or {}
                return RecursiveCharacterTextSplitter(
                    chunk_size=config.get("chunk_size", 1000),
                    chunk_overlap=config.get("chunk_overlap", 200),
                    **kwargs
                )

            cls.register_provider("standard", create_standard_chunker)

        except ImportError:
            pass

        # ── Phase 4: Contextual Chunker (Late Chunking) ────────────────

        try:
            from langchain_text_splitters import RecursiveCharacterTextSplitter

            def create_contextual_chunker(
                embeddings: Embeddings = None,
                llm: Optional[BaseLLM] = None,
                config: Optional[Dict[str, Any]] = None,
                **kwargs,
            ):
                """Chunker that prepends a document-level summary to each chunk.

                This improves retrieval by giving each chunk awareness of its
                broader document context — a technique known as "late chunking"
                or "contextual chunking".

                Config options (under chunking.contextual):
                    chunk_size: int (default 1000)
                    chunk_overlap: int (default 200)
                    context_prompt: str (custom prompt for summary generation)
                """
                from ..utils.contextual_chunker import ContextualChunkerWrapper

                config = config or {}
                return ContextualChunkerWrapper(
                    llm=llm,
                    chunk_size=config.get("chunk_size", 1000),
                    chunk_overlap=config.get("chunk_overlap", 200),
                    context_prompt=config.get("context_prompt", None),
                )

            cls.register_provider("contextual", create_contextual_chunker)

        except ImportError:
            pass

        # ── Phase 4: Markdown Header-Aware Chunker ─────────────────────

        try:
            from langchain_text_splitters import (
                MarkdownHeaderTextSplitter,
                RecursiveCharacterTextSplitter,
            )

            def create_markdown_chunker(
                embeddings: Embeddings = None,
                llm: Optional[BaseLLM] = None,
                config: Optional[Dict[str, Any]] = None,
                **kwargs,
            ):
                """Structure-aware chunker for Markdown documents.

                Splits by headers first, then applies recursive splitting
                on large sections. Preserves header hierarchy in metadata.

                Config options (under chunking.markdown):
                    chunk_size: int (default 1000)
                    chunk_overlap: int (default 200)
                    strip_headers: bool (default False)
                """
                from ..utils.markdown_chunker import MarkdownChunkerWrapper

                config = config or {}
                return MarkdownChunkerWrapper(
                    chunk_size=config.get("chunk_size", 1000),
                    chunk_overlap=config.get("chunk_overlap", 200),
                    strip_headers=config.get("strip_headers", False),
                )

            cls.register_provider("markdown", create_markdown_chunker)

        except ImportError:
            pass

        # ── Phase 4: Code Language-Aware Chunker ───────────────────────

        try:
            from langchain_text_splitters import Language, RecursiveCharacterTextSplitter

            def create_code_chunker(
                embeddings: Embeddings = None,
                llm: Optional[BaseLLM] = None,
                config: Optional[Dict[str, Any]] = None,
                **kwargs,
            ):
                """Structure-aware chunker for source code files.

                Uses language-specific separators (functions, classes, etc.)
                for more meaningful code chunks.

                Config options (under chunking.code):
                    language: str (default "python") — programming language
                    chunk_size: int (default 1500)
                    chunk_overlap: int (default 200)
                """
                from ..utils.code_chunker import CodeChunkerWrapper

                config = config or {}
                return CodeChunkerWrapper(
                    language=config.get("language", "python"),
                    chunk_size=config.get("chunk_size", 1500),
                    chunk_overlap=config.get("chunk_overlap", 200),
                )

            cls.register_provider("code", create_code_chunker)

        except ImportError:
            pass