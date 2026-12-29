from __future__ import annotations

import pytest

from src.rag.pipeline import DEFAULT_DOCS, Document, RAGPipeline


@pytest.fixture
def indexed_pipeline():
    pipeline = RAGPipeline()
    pipeline.index(DEFAULT_DOCS)
    return pipeline


def test_empty_query_returns_no_hits(indexed_pipeline):
    result = indexed_pipeline.answer("   ")

    assert result["answer"] == "I don't know."
    assert result["context"] == ""
    assert result["hits"] == []
    assert result["n_hits"] == 0


def test_unindexed_pipeline_returns_fallback():
    result = RAGPipeline().answer("RAG retrieval")

    assert result["answer"] == "I don't know."
    assert result["context"] == ""
    assert result["hits"] == []
    assert result["n_hits"] == 0


@pytest.mark.parametrize("k", [0, -1])
def test_nonpositive_k_is_rejected(indexed_pipeline, k):
    with pytest.raises(ValueError, match="k must be a positive integer"):
        indexed_pipeline.answer("RAG retrieval", k=k)


def test_k_larger_than_document_count_returns_all_documents(indexed_pipeline):
    docs = [
        Document(doc_id=str(index), text="retrieval example", metadata={})
        for index in range(2)
    ]
    indexed_pipeline.index(docs)
    result = indexed_pipeline.answer("retrieval", k=len(docs) + 10)

    assert result["n_hits"] == len(docs)
    assert len(result["hits"]) == len(docs)


def test_unrelated_query_returns_fallback_without_hits(indexed_pipeline):
    result = indexed_pipeline.answer("quantum entanglement astronomy")

    assert result["answer"] == "I don't know."
    assert result["context"] == ""
    assert result["hits"] == []
    assert result["n_hits"] == 0


def test_english_stop_words_do_not_retrieve_documents(indexed_pipeline):
    result = indexed_pipeline.answer("the and of")

    assert result["answer"] == "I don't know."
    assert result["hits"] == []


def test_retriever_rejects_nonpositive_k(indexed_pipeline):
    with pytest.raises(ValueError, match="k must be a positive integer"):
        indexed_pipeline.retriever.retrieve("RAG retrieval", k=0)

