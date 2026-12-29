"""Dataset loading + validation utilities.

Pydantic schemas document the expected shape; ``load_frame`` returns a pandas
DataFrame ready for any model stream (classical ML, DL, NLP, CV, LLM, RAG).
"""
from __future__ import annotations

from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd

from src.time_utils import IST

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
DEFAULT_CSV = DATA_DIR / "capstone_dataset.csv"
DEFAULT_PARQUET = DATA_DIR / "capstone_dataset.parquet"
MIN_ROWS = 50_000
TARGET_BINARY_COLS = (
    "target_classification_revenue",
    "target_anomaly",
)

NUMERIC_COLS = [
    # classical ML
    "feature_engagement", "feature_session_duration_s", "feature_pages_viewed",
    "feature_purchase_propensity", "feature_prior_interactions",
    "feature_brand_affinity", "feature_fraud_flag", "feature_recency",
    "feature_rating", "feature_txn_amount_usd",
    # CV
    "cv_logit_0", "cv_logit_1", "cv_logit_2", "cv_logit_3",
    "cv_image_brightness", "cv_image_contrast",
    "cv_image_resolution", "cv_has_face",
    # NLP
    "nlp_text_len_chars", "nlp_text_len_tokens", "nlp_num_sentences",
    "nlp_lexical_diversity", "nlp_sentiment_score", "nlp_toxicity_score",
    "nlp_reading_ease",
    # Sequence
    "seq_len_tokens", "seq_entropy", "seq_repetition",
    # RAG / LLM
    "rag_context_chars", "rag_question_chars", "rag_n_retrieved_docs",
    "rag_retrieval_score", "llm_prompt_tokens", "llm_completion_tokens",
    "llm_bleu", "llm_rouge_l", "llm_faithfulness", "llm_hallucination",
    # APM / serving
    "apm_latency_ms", "apm_p95_latency_ms", "apm_throughput_rps",
    "apm_error_rate", "apm_cache_hit", "apm_retry_count",
    "apm_queue_depth", "apm_cold_start",
    # Targets
    "target_classification_revenue", "target_regression_revenue_usd",
    "target_anomaly",
]


def load_frame(path: Optional[Path] = None,
               prefer_parquet: bool = True) -> pd.DataFrame:
    """Load the capstone dataset.

    Parameters
    ----------
    path : explicit path to override ``DEFAULT_*``
    prefer_parquet : if True, load parquet when available (faster)
    """
    p = path or (DEFAULT_PARQUET if prefer_parquet and DEFAULT_PARQUET.exists()
                 else DEFAULT_CSV)
    if not p.exists():
        raise FileNotFoundError(
            f"Dataset not found at {p}. Run: python scripts/generate_dataset.py"
        )
    df = pd.read_parquet(p) if str(p).endswith(".parquet") else pd.read_csv(p)
    required_cols = ["record_id", "timestamp", *NUMERIC_COLS]
    missing = [c for c in required_cols if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    if len(df) < MIN_ROWS:
        raise ValueError(f"Dataset has {len(df)} rows; need >={MIN_ROWS:,}.")
    if df["record_id"].isna().any():
        raise ValueError("record_id contains null values")
    if df["record_id"].duplicated().any():
        raise ValueError("record_id contains duplicate values")

    null_cols = df[NUMERIC_COLS].columns[df[NUMERIC_COLS].isna().any()].tolist()
    if null_cols:
        raise ValueError(f"Null/NaN values in required columns: {null_cols}")

    for column in TARGET_BINARY_COLS:
        if not df[column].isin([0, 1]).all():
            raise ValueError(f"{column} must contain only binary 0/1 values")

    regression_target = df["target_regression_revenue_usd"]
    if (
        not pd.api.types.is_numeric_dtype(regression_target)
        or not np.isfinite(regression_target).all()
        or (regression_target < 0).any()
    ):
        raise ValueError(
            "target_regression_revenue_usd must contain finite non-negative values"
        )

    timestamps = pd.to_datetime(
        df["timestamp"], format="mixed", errors="coerce", utc=True
    )
    if timestamps.isna().any():
        raise ValueError("timestamp contains invalid values")
    df["timestamp"] = timestamps.dt.tz_convert(IST).map(
        lambda timestamp: timestamp.isoformat()
    )
    return df


def get_features_and_targets(df: pd.DataFrame):
    """Return (X, y_classification, y_regression, y_anomaly) for classical ML."""
    feature_cols = [c for c in df.columns if c.startswith("feature_")]
    X = df[feature_cols]
    y_cls = df["target_classification_revenue"]
    y_reg = df["target_regression_revenue_usd"]
    y_anom = df["target_anomaly"]
    return X, y_cls, y_reg, y_anom


if __name__ == "__main__":
    df = load_frame()
    print(f"Loaded {len(df)} rows, {len(df.columns)} cols")
