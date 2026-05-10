"""Code language-aware chunker.

Uses LangChain's language-specific separators to split source code
by functions, classes, and logical blocks rather than arbitrary character counts.
"""

import copy
import logging
from typing import List

from langchain_core.documents import Document
from langchain_text_splitters import Language, RecursiveCharacterTextSplitter

logger = logging.getLogger(__name__)

# Map string names → LangChain Language enum
LANGUAGE_MAP = {
    "python": Language.PYTHON,
    "javascript": Language.JS,
    "js": Language.JS,
    "typescript": Language.TS,
    "ts": Language.TS,
    "java": Language.JAVA,
    "go": Language.GO,
    "rust": Language.RUST,
    "ruby": Language.RUBY,
    "c": Language.C,
    "cpp": Language.CPP,
    "csharp": Language.CSHARP,
    "scala": Language.SCALA,
    "swift": Language.SWIFT,
    "markdown": Language.MARKDOWN,
    "latex": Language.LATEX,
    "html": Language.HTML,
    "sol": Language.SOL,
    "php": Language.PHP,
    "haskell": Language.HASKELL,
    "elixir": Language.ELIXIR,
    "kotlin": Language.KOTLIN,
    "lua": Language.LUA,
    "perl": Language.PERL,
    "powershell": Language.POWERSHELL,
    "proto": Language.PROTO,
    "rst": Language.RST,
    "cobol": Language.COBOL,
}


class CodeChunkerWrapper:
    """Structure-aware chunker for source code.

    Usage:
        chunker = CodeChunkerWrapper(language="python", chunk_size=1500)
        chunks = chunker.split_documents(docs)
    """

    def __init__(
        self,
        language: str = "python",
        chunk_size: int = 1500,
        chunk_overlap: int = 200,
    ):
        lang_enum = LANGUAGE_MAP.get(language.lower())
        if lang_enum is None:
            logger.warning(
                "Language '%s' not supported, falling back to standard splitting.",
                language,
            )
            self._splitter = RecursiveCharacterTextSplitter(
                chunk_size=chunk_size,
                chunk_overlap=chunk_overlap,
            )
        else:
            self._splitter = RecursiveCharacterTextSplitter.from_language(
                language=lang_enum,
                chunk_size=chunk_size,
                chunk_overlap=chunk_overlap,
            )
        self._language = language

    def split_documents(self, documents: List[Document]) -> List[Document]:
        """Split code documents using language-aware separators."""
        all_chunks = []

        for doc in documents:
            chunks = self._splitter.split_documents([doc])

            for i, chunk in enumerate(chunks):
                enhanced_meta = copy.deepcopy(doc.metadata)
                enhanced_meta.update({
                    "chunk_id": i,
                    "chunk_method": "code",
                    "chunk_size": len(chunk.page_content),
                    "code_language": self._language,
                })
                chunk.metadata = enhanced_meta
                all_chunks.append(chunk)

        return all_chunks

    async def asplit_documents(self, documents: List[Document]) -> List[Document]:
        """Async version — code splitting is CPU-bound, so same as sync."""
        return self.split_documents(documents)
