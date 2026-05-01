"""
Document chunker — paragraph-aware splitting with configurable overlap.
"""

import re
from typing import List


class DocumentChunker:
    """Splits text into overlapping chunks preserving paragraph boundaries."""

    def __init__(self, chunk_size: int = 500, overlap: int = 50):
        self.chunk_size = chunk_size
        self.overlap = overlap

    def chunk_text(self, text: str, metadata: dict = None) -> List[dict]:
        """Split text into chunks with metadata tracking."""
        text = re.sub(r"\n{3,}", "\n\n", text)
        paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]

        chunks = []
        current_chunk = ""
        chunk_id = 0
        source = (metadata or {}).get("source", "unknown")

        for para in paragraphs:
            if len(current_chunk) + len(para) + 2 <= self.chunk_size:
                current_chunk += para + "\n\n"
            else:
                if current_chunk:
                    chunks.append(self._make_chunk(current_chunk, source, chunk_id, metadata))
                    chunk_id += 1
                    overlap_text = current_chunk[-self.overlap :] if len(current_chunk) > self.overlap else ""
                    current_chunk = overlap_text + para + "\n\n"
                else:
                    # Paragraph bigger than chunk_size — split by sentences
                    sentences = re.split(r"(?<=[.!?])\s+", para)
                    for sent in sentences:
                        if len(current_chunk) + len(sent) + 1 <= self.chunk_size:
                            current_chunk += sent + " "
                        else:
                            if current_chunk:
                                chunks.append(self._make_chunk(current_chunk, source, chunk_id, metadata))
                                chunk_id += 1
                            current_chunk = sent + " "

        if current_chunk.strip():
            chunks.append(self._make_chunk(current_chunk, source, chunk_id, metadata))

        return chunks

    def _make_chunk(self, text: str, source: str, idx: int, metadata: dict = None) -> dict:
        return {
            "id": f"{source}_chunk_{idx}",
            "text": text.strip(),
            "metadata": {**(metadata or {}), "chunk_index": idx},
        }
