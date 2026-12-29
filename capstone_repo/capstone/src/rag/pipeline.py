"""RAG pipeline (Retrieval-Augmented Generation) scaffolding.

This is a runnable, lightweight reference. Replace the in-memory retriever with
Qdrant / pgvector and the lightweight generator with a fine-tuned model for
production.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import List

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


MIN_SIMILARITY = 0.1

@dataclass
class Document:
    doc_id: str
    text: str
    metadata: dict


@dataclass
class RetrievalHit:
    doc_id: str
    score: float
    text: str


def _hash(text: str) -> str:
    return hashlib.md5(text.encode("utf-8")).hexdigest()[:10]


class TfidfRetriever:
    """TF-IDF retriever with cosine similarity ranking."""

    def __init__(self, min_similarity: float = MIN_SIMILARITY) -> None:
        if not 0 <= min_similarity <= 1:
            raise ValueError("min_similarity must be between 0 and 1")
        self.docs: List[Document] = []
        self.min_similarity = min_similarity
        self.vectorizer = TfidfVectorizer(stop_words="english")
        self.doc_vectors = None

    def fit(self, docs: List[Document]) -> None:
        self.docs = list(docs)
        self.doc_vectors = (
            self.vectorizer.fit_transform([doc.text for doc in self.docs])
            if self.docs
            else None
        )

    def retrieve(self, query: str, k: int = 5) -> List[RetrievalHit]:
        if k <= 0:
            raise ValueError("k must be a positive integer")
        if not self.docs or self.doc_vectors is None:
            return []
        query_vector = self.vectorizer.transform([query])
        if query_vector.nnz == 0:
            return []

        scores = cosine_similarity(query_vector, self.doc_vectors).ravel()
        top = sorted(
            (
                (index, float(score))
                for index, score in enumerate(scores)
                if score >= self.min_similarity
            ),
            key=lambda item: item[1],
            reverse=True,
        )[:min(k, len(self.docs))]
        return [
            RetrievalHit(doc_id=self.docs[i].doc_id, score=score,
                         text=self.docs[i].text)
            for i, score in top
        ]


class RAGPipeline:
    def __init__(self, min_similarity: float = MIN_SIMILARITY) -> None:
        self.retriever = TfidfRetriever(min_similarity=min_similarity)
        self._loaded = False

    def index(self, docs: List[Document]) -> None:
        self.retriever.fit(docs)
        self._loaded = True

    def answer(self, question: str, k: int = 5) -> dict:
        if k <= 0:
            raise ValueError("k must be a positive integer")
        if not self._loaded:
            return {
                "answer": "I don't know.",
                "context": "",
                "hits": [],
                "n_hits": 0,
            }
        hits = self.retriever.retrieve(question, k=k)
        ctx = "\n\n".join(h.text for h in hits)
        # Naive extractive "answer": first relevant sentence
        answer = ""
        for h in hits:
            for sent in h.text.split("."):
                if any(w in sent.lower() for w in question.lower().split()):
                    answer = sent.strip() + "."
                    break
            if answer:
                break
        return {"answer": answer or "I don't know.",
                "context": ctx,
                "hits": [{"doc_id": h.doc_id, "score": h.score} for h in hits],
                "n_hits": len(hits)}


# Demo data for tests/CLI
DEFAULT_DOCS = [
    Document(_hash("rag intro"),
             "Retrieval-Augmented Generation (RAG) combines a retriever with a "
             "generator to ground answers in external knowledge.",
             {"src": "intro"}),
    Document(_hash("vector"),
             "Vector databases like Qdrant, pgvector, and Milvus store embeddings "
             "for fast nearest-neighbour retrieval.",
             {"src": "vectors"}),
    Document(_hash("eval"),
             "Evaluate RAG systems using Recall@5, BLEU, ROUGE-L and "
             "faithfulness. Faithfulness measures whether the answer is supported "
             "by the retrieved context.",
             {"src": "eval"}),
    Document(_hash("chunking"),
             "Chunking strategy matters: too small and retrieval loses context; "
             "too large and embeddings become noise. 256-512 tokens is a good default.",
             {"src": "chunking"}),
    Document(_hash("rerank"),
             "Re-ranking with a cross-encoder significantly improves Recall@5.",
             {"src": "rerank"}),
]


if __name__ == "__main__":
    pipe = RAGPipeline()
    pipe.index(DEFAULT_DOCS)
    out = pipe.answer("How do I evaluate a RAG system?")
    print(out)
