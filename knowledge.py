"""Knowledge base: loads company documents, splits them into chunks
and finds the chunks most relevant to a user's question (TF-IDF search).

No external services are needed for search, so it is fast and free.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

SUPPORTED_EXTENSIONS = {".md", ".txt"}


@dataclass
class Chunk:
    source: str  # file name the text came from
    text: str


def split_into_chunks(text: str, max_chars: int = 800) -> list[str]:
    """Split text by paragraphs, then merge small paragraphs up to max_chars."""
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    chunks: list[str] = []
    current = ""
    for paragraph in paragraphs:
        if current and len(current) + len(paragraph) + 2 > max_chars:
            chunks.append(current)
            current = paragraph
        else:
            current = f"{current}\n\n{paragraph}" if current else paragraph
    if current:
        chunks.append(current)
    return chunks


class KnowledgeBase:
    def __init__(self, chunks: list[Chunk]):
        if not chunks:
            raise ValueError("Knowledge base is empty: add .md or .txt files to the docs folder.")
        self.chunks = chunks
        self._vectorizer = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)
        self._matrix = self._vectorizer.fit_transform(c.text for c in chunks)

    @classmethod
    def from_folder(cls, folder: str | Path) -> "KnowledgeBase":
        folder = Path(folder)
        chunks: list[Chunk] = []
        for path in sorted(folder.rglob("*")):
            if path.suffix.lower() in SUPPORTED_EXTENSIONS and path.is_file():
                text = path.read_text(encoding="utf-8")
                chunks += [Chunk(path.name, part) for part in split_into_chunks(text)]
        return cls(chunks)

    def search(self, question: str, top_k: int = 3, min_score: float = 0.05) -> list[Chunk]:
        """Return up to top_k chunks that best match the question."""
        scores = cosine_similarity(self._vectorizer.transform([question]), self._matrix)[0]
        ranked = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)
        return [self.chunks[i] for i in ranked[:top_k] if scores[i] >= min_score]
