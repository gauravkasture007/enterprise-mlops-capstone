"""End-to-end tests covering: dataset shape, prediction endpoint, RAG pipeline,
anomaly classifier, and the resilience helpers.
"""
from __future__ import annotations

import importlib

import numpy as np
import pandas as pd
import pytest

from src.data.dataset import load_frame
from src.rag.pipeline import DEFAULT_DOCS, RAGPipeline
from src.ops.observability import jitter_ms, retry_with_backoff


def test_dataset_minimum_rows():
    df = load_frame()
    assert len(df) >= 50_000, f"only {len(df)} rows"
    assert "target_anomaly" in df.columns
    assert df["region"].nunique() >= 5


def test_rag_basics():
    p = RAGPipeline()
    p.index(DEFAULT_DOCS)
    out = p.answer("How do I evaluate RAG?")
    assert out["n_hits"] > 0
    assert "Recall@5" in out["context"] or "faithfulness" in out["context"].lower()


def test_retry_with_backoff_succeeds():
    calls = {"n": 0}

    def flaky():
        calls["n"] += 1
        if calls["n"] < 3:
            raise RuntimeError("transient")
        return "ok"

    assert retry_with_backoff(flaky, attempts=5) == "ok"
    assert calls["n"] == 3


def test_jitter_ms():
    v = jitter_ms(100, spread=0.5)
    assert 50 <= v <= 150


def test_cv_target_is_noisy_and_not_direct_logit_argmax():
    from src.models.train_all import _make_cv_target

    rng = np.random.default_rng(7)
    features = pd.DataFrame({
        **{f"cv_logit_{i}": rng.normal(size=100) for i in range(4)},
        "cv_image_brightness": rng.random(100),
        "cv_image_contrast": rng.random(100),
    })
    target = _make_cv_target(features)
    direct_argmax = features[
        ["cv_logit_0", "cv_logit_1", "cv_logit_2", "cv_logit_3"]
    ].to_numpy().argmax(axis=1)

    assert np.array_equal(target, _make_cv_target(features))
    assert set(target) == {0, 1, 2, 3}
    assert not np.array_equal(target, direct_argmax)


def test_nlp_training_reports_macro_f1():
    from src.models.train_all import train_nlp

    df = pd.DataFrame({
        "nlp_lexical_diversity": np.linspace(0.1, 0.9, 40),
        "nlp_sentiment_score": np.linspace(-0.9, 0.9, 40),
        "nlp_toxicity_score": np.linspace(0.0, 0.4, 40),
        "nlp_text_len_tokens": np.arange(40) + 10,
        "nlp_sentiment_label": ["positive", "neutral"] * 20,
    })
    metrics = train_nlp(df)

    assert 0 <= metrics["nlp_acc"] <= 1
    assert 0 <= metrics["nlp_macro_f1"] <= 1


def test_models_training_runs():
    """Sanity test that train_all runs on the full dataset."""
    from src.models import train_all
    importlib.reload(train_all)
    df = load_frame()
    summary = train_all.train_classical(df)
    assert summary["cls_auc"] > 0.5
    assert summary["reg_rmse"] > 0
    assert 0 <= summary["anom_f1"] <= 1
