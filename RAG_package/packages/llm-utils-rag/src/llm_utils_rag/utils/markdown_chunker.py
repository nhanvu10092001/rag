"""Markdown header-aware chunker.

Splits Markdown documents by header hierarchy first, then applies
recursive splitting on large sections. Preserves header context in metadata.
"""

import copy
import logging
from typing import List, Optional

from langchain_core.documents import Document
from langchain_text_splitters import (
    MarkdownHeaderTextSplitter,
    RecursiveCharacterTextSplitter,
)

logger = logging.getLogger(__name__)

# Default header hierarchy for splitting
DEFAULT_HEADERS = [
    ("#", "header_1"),
    ("##", "header_2"),
    ("###", "header_3"),
    ("####", "header_4"),
]


class MarkdownChunkerWrapper:
    """Structure-aware chunker for Markdown documents.

    Splits by headers first, then applies recursive splitting on large sections.

    Usage:
        chunker = MarkdownChunkerWrapper(chunk_size=1000)
        chunks = chunker.split_documents(docs)
    """

    def __init__(
        self,
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
        strip_headers: bool = False,
        headers_to_split_on: Optional[list] = None,
    ):
        self._header_splitter = MarkdownHeaderTextSplitter(
            headers_to_split_on=headers_to_split_on or DEFAULT_HEADERS,
            strip_headers=strip_headers,
        )
        self._recursive_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )

    def split_documents(self, documents: List[Document]) -> List[Document]:
        """Split markdown documents by headers, then by size."""
        all_chunks = []

        for doc in documents:
            # Step 1: Split by headers
            header_splits = self._header_splitter.split_text(doc.page_content)

            # Step 2: Further split large sections
            for header_doc in header_splits:
                if len(header_doc.page_content) > self._recursive_splitter._chunk_size:
                    sub_chunks = self._recursive_splitter.split_documents([header_doc])
                else:
                    sub_chunks = [header_doc]

                # Enhance metadata
                for i, chunk in enumerate(sub_chunks):
                    enhanced_meta = copy.deepcopy(doc.metadata)
                    # Merge header metadata (header_1, header_2, etc.)
                    enhanced_meta.update(chunk.metadata)
                    enhanced_meta.update({
                        "chunk_id": len(all_chunks),
                        "chunk_method": "markdown",
                        "chunk_size": len(chunk.page_content),
                    })
                    chunk.metadata = enhanced_meta
                    all_chunks.append(chunk)

        return all_chunks

    async def asplit_documents(self, documents: List[Document]) -> List[Document]:
        """Async version — markdown splitting is CPU-bound, so same as sync."""
        return self.split_documents(documents)
