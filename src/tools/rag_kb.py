"""Domain Knowledge RAG Retriever for Environmental Medicine & Air Quality Guidelines."""

from __future__ import annotations

import json
import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

DEFAULT_KB_PATH = Path(__file__).resolve().parents[2] / "data" / "kb" / "clinical_guidelines.json"


@dataclass
class KnowledgeDoc:
    id: str
    title: str
    source: str
    category: str
    target_groups: list[str]
    content: str
    score: float = 0.0


def _tokenize(text: str) -> list[str]:
    """Simple bilingual tokenizer (English words + Chinese character bigrams)."""
    text = text.lower()
    en_tokens = re.findall(r"[a-z0-9_]+", text)
    zh_chars = re.findall(r"[\u4e00-\u9fff]", text)
    zh_bigrams = [zh_chars[i] + zh_chars[i + 1] for i in range(len(zh_chars) - 1)]
    return en_tokens + zh_chars + zh_bigrams


class MedicalRAGRetriever:
    """Retrieves evidence-backed clinical and atmospheric guidelines with TF-IDF similarity."""

    def __init__(self, kb_path: Optional[Path] = None) -> None:
        self.kb_path = Path(kb_path) if kb_path else DEFAULT_KB_PATH
        with open(self.kb_path, "r", encoding="utf-8") as f:
            raw_docs = json.load(f)
        self.docs: list[KnowledgeDoc] = [KnowledgeDoc(**d) for d in raw_docs]
        self._build_index()

    def _build_index(self) -> None:
        self._doc_tokens = [
            Counter(_tokenize(f"{d.title} {d.category} {' '.join(d.target_groups)} {d.content}"))
            for d in self.docs
        ]
        n_docs = len(self.docs)
        df: Counter[str] = Counter()
        for tokens in self._doc_tokens:
            for term in tokens:
                df[term] += 1
        self._idf = {
            term: math.log((1 + n_docs) / (1 + freq)) + 1.0
            for term, freq in df.items()
        }
        self._doc_vecs = [self._to_tfidf(tokens) for tokens in self._doc_tokens]

    def _to_tfidf(self, tokens: Counter[str]) -> dict[str, float]:
        vec = {t: c * self._idf.get(t, 1.0) for t, c in tokens.items()}
        norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
        return {t: v / norm for t, v in vec.items()}

    def search(
        self,
        query: str,
        condition: str = "Healthy",
        risk_level: str = "低風險",
        top_k: int = 3,
    ) -> list[KnowledgeDoc]:
        q_tokens = Counter(_tokenize(f"{query} {condition} {risk_level}"))
        q_vec = self._to_tfidf(q_tokens)

        scored: list[KnowledgeDoc] = []
        for doc, d_vec in zip(self.docs, self._doc_vecs):
            sim = sum(q_vec.get(t, 0.0) * w for t, w in d_vec.items())
            # Boost documents explicitly targeting the user's medical condition
            if condition in doc.target_groups:
                sim += 0.25
            if risk_level in {"高風險", "極高風險"} and doc.category in {"clinical", "guideline"}:
                sim += 0.15
            scored.append(
                KnowledgeDoc(
                    id=doc.id,
                    title=doc.title,
                    source=doc.source,
                    category=doc.category,
                    target_groups=doc.target_groups,
                    content=doc.content,
                    score=round(sim, 4),
                )
            )

        scored.sort(key=lambda d: d.score, reverse=True)
        return scored[:top_k]
