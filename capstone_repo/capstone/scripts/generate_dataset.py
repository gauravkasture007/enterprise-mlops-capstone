"""Generate a 50,000+ row synthetic dataset covering NLP, CV, LLM/RAG, classic ML and DL.

The dataset unifies five learning streams into a single labeled table that a data-scientist
student can use end-to-end: classical ML (tabular regression/classification), deep learning
(images), NLP (texts & sequences), LLM/RAG (context-question-answer triples) and a
recommender/serving side (interaction logs).

The schema is intentionally feature-rich so it supports the capstone project's:
  - supervised classifiers + regressors
  - CNN/ViT training on synthetic image feature vectors
  - RNN/Transformer training on synthetic sequences
  - RAG retrieval evaluation
  - LLM evaluation (BLEU-style scoring)
  - recommender system / production serving-logs analysis

Deterministic (random_state fixed) so results are reproducible.
"""
from __future__ import annotations

import json
import math
import os
import random
import sys
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
from faker import Faker

SEED = 42
N_ROWS = 52_000       # > 50,000 requirement
OUT_DIR = Path(__file__).resolve().parents[1] / "data"
OUT_DIR.mkdir(parents=True, exist_ok=True)
IST = ZoneInfo("Asia/Kolkata")

fake = Faker("en_US")
Faker.seed(SEED)
np.random.seed(SEED)
random.seed(SEED)


# ----------------------------------------------------------------------------
# Helper distributions
# ----------------------------------------------------------------------------
def truncnorm(mean, sd, low, high, size):
    a = (low - mean) / sd
    b = (high - mean) / sd
    return np.clip(np.random.normal(mean, sd, size), low, high)


start = datetime(2024, 1, 1, tzinfo=IST)
timestamps = [start + timedelta(seconds=int(s)) for s in
              np.random.randint(0, 60 * 60 * 24 * 365, size=N_ROWS)]

regions = ["us-east", "us-west", "eu-west", "eu-central", "ap-south", "ap-northeast", "sa-east"]
region_w = [0.30, 0.20, 0.15, 0.10, 0.15, 0.07, 0.03]

languages = ["en", "es", "fr", "de", "hi", "zh", "pt", "ja", "ar", "ru"]
language_w = [0.55, 0.10, 0.07, 0.06, 0.06, 0.05, 0.04, 0.03, 0.02, 0.02]

ml_tasks = ["classification", "regression", "ranking", "anomaly_detection",
            "ner", "summarization", "translation", "qa", "retrieval", "generation"]
task_w = [0.18, 0.14, 0.10, 0.08, 0.07, 0.07, 0.06, 0.10, 0.10, 0.10]

models = ["logreg", "random_forest", "xgboost", "lightgbm", "mlp",
          "cnn_resnet50", "vit_b16", "lstm", "gru", "bert_base",
          "distilbert", "roberta", "t5_small", "llama3_8b", "mistral_7b",
          "openai_gpt4o", "clip_vit_l14", "yolov8", "whisper_large", "sentence_t5"]
model_w_uniform = [1 / len(models)] * len(models)

domains = ["ecommerce", "finance", "healthcare", "education", "media",
           "technology", "travel", "social", "manufacturing", "legal"]
domain_w = [0.18, 0.12, 0.10, 0.10, 0.10, 0.12, 0.08, 0.10, 0.05, 0.05]


# ----------------------------------------------------------------------------
# Per-row generation
# ----------------------------------------------------------------------------
rows = []
for i in range(N_ROWS):
    rid = str(uuid.uuid4())
    ts = timestamps[i]

    # Demographics / metadata
    user_id = f"u_{np.random.randint(1, 25_000):06d}"
    session_id = f"s_{np.random.randint(1, 90_000):07d}"
    region = np.random.choice(regions, p=region_w)
    language = np.random.choice(languages, p=language_w)
    domain = np.random.choice(domains, p=domain_w)

    # 1.  Classical ML features (tabular)
    f1 = truncnorm(0.5, 0.2, 0, 1, 1)[0]                  # engagement score
    f2 = truncnorm(50, 20, 0, 200, 1)[0]                  # session duration s
    f3 = truncnorm(5, 3, 0, 30, 1)[0]                     # pages viewed
    f4 = truncnorm(0.3, 0.25, 0, 1, 1)[0]                 # purchase propensity
    f5 = np.random.poisson(2)                             # prior interactions
    f6 = truncnorm(0.6, 0.3, 0, 1, 1)[0]                  # brand affinity
    f7 = int(np.random.choice([0, 1], p=[0.97, 0.03]))    # fraud flag (rare)
    f8 = truncnorm(0.5, 0.15, 0, 1, 1)[0]                 # recency score
    f9 = truncnorm(7, 2, 1, 10, 1)[0]                     # rating 1-10
    f10 = np.random.exponential(15)                       # txn amount USD

    # 2.  CV features (synthetic embeddings as if image passed through ResNet/ViT)
    cv1 = truncnorm(0.0, 1.0, -3, 3, 1)[0]                # logits dim 0
    cv2 = truncnorm(0.0, 1.0, -3, 3, 1)[0]
    cv3 = truncnorm(0.0, 1.0, -3, 3, 1)[0]
    cv4 = truncnorm(0.0, 1.0, -3, 3, 1)[0]
    img_brightness = truncnorm(0.5, 0.2, 0, 1, 1)[0]
    img_contrast = truncnorm(0.5, 0.2, 0, 1, 1)[0]
    img_resolution = int(np.random.choice([224, 256, 384, 512]))
    has_face = int(np.random.choice([0, 1], p=[0.55, 0.45]))

    # 3.  NLP features
    text_len_chars = int(truncnorm(450, 240, 5, 3000, 1)[0])
    text_len_tokens = int(text_len_chars / 4)
    num_sentences = max(1, int(text_len_tokens / 18))
    lexical_diversity = truncnorm(0.55, 0.18, 0, 1, 1)[0]
    sentiment_score = truncnorm(0.0, 0.6, -1, 1, 1)[0]
    toxicity_score = truncnorm(0.05, 0.10, 0, 1, 1)[0]
    reading_ease = truncnorm(60, 15, 0, 100, 1)[0]

    # 4.  Sequence features (DL)
    seq_len = int(truncnorm(64, 30, 4, 512, 1)[0])
    seq_entropy = truncnorm(4.0, 0.7, 0, 8, 1)[0]
    seq_repetition = truncnorm(0.05, 0.05, 0, 0.5, 1)[0]

    # 5.  RAG / LLM features
    ctx_chars = int(truncnorm(2200, 900, 100, 6000, 1)[0])
    question_chars = int(truncnorm(80, 40, 5, 400, 1)[0])
    n_retrieved_docs = int(np.random.choice([1, 2, 3, 4, 5, 6, 8, 10],
                                             p=[0.10, 0.20, 0.25, 0.20, 0.10, 0.08, 0.05, 0.02]))
    retrieval_score = truncnorm(0.65, 0.20, 0, 1, 1)[0]
    prompt_tokens = int(ctx_chars / 4 + question_chars / 4)
    completion_tokens = int(truncnorm(180, 90, 5, 1500, 1)[0])
    bleu = truncnorm(0.45, 0.22, 0, 1, 1)[0]
    rouge_l = truncnorm(0.42, 0.20, 0, 1, 1)[0]
    faithfulness = truncnorm(0.55, 0.20, 0, 1, 1)[0]
    hallucination = int(bleu < 0.20 or faithfulness < 0.30)

    # 6.  Reliability / serving features
    latency_ms = int(truncnorm(220, 110, 5, 4000, 1)[0])
    p95_latency_ms = latency_ms + int(truncnorm(40, 30, 0, 400, 1)[0])
    throughput_rps = truncnorm(45, 25, 1, 250, 1)[0]
    error_rate = truncnorm(0.02, 0.03, 0, Ol := 0.5, 1)[0]  # noqa
    cache_hit = int(np.random.choice([0, 1], p=[0.35, 0.65]))
    retry_count = int(np.random.choice([0, 1, 2, 3], p=[0.70, 0.20, 0.07, 0.03]))
    queue_depth = int(truncnorm(50, 60, 0, 800, 1)[0])
    cold_start = int(np.random.choice([0, 1], p=[0.85, 0.15]))

    # Task & model
    task = np.random.choice(ml_tasks, p=task_w)
    model = np.random.choice(models, p=model_w_uniform)

    # Targets
    # classification = revenue_above_baseline
    cls_target = int((f1 * 0.4 + f4 * 0.6 + 0.05 * f8) > 0.5)
    # regression = predicted revenue
    reg_target = float(round(10 + 80 * f4 + 20 * f2 + 50 * f9 + 5 * f5 + np.random.normal(0, 12), 2))
    # sentiment label 3-class
    if sentiment_score > 0.2:
        sent_label = "positive"
    elif sentiment_score < -0.2:
        sent_label = "negative"
    else:
        sent_label = "neutral"
    # toxicity label
    tox_label = int(toxicity_score > 0.30)
    # anomaly label
    anomaly_label = int((error_rate > 0.20) or (latency_ms > 2500) or (f7 == 1))

    rows.append({
        # identifiers & metadata
        "record_id": rid,
        "timestamp": ts.isoformat(),
        "user_id": user_id,
        "session_id": session_id,
        "region": region,
        "language": language,
        "domain": domain,
        "task": task,
        "model": model,

        # classical ML features
        "feature_engagement": round(float(f1), 4),
        "feature_session_duration_s": round(float(f2), 2),
        "feature_pages_viewed": int(f3),
        "feature_purchase_propensity": round(float(f4), 4),
        "feature_prior_interactions": int(f5),
        "feature_brand_affinity": round(float(f6), 4),
        "feature_fraud_flag": int(f7),
        "feature_recency": round(float(f8), 4),
        "feature_rating": round(float(f9), 2),
        "feature_txn_amount_usd": round(float(f10), 2),

        # CV features
        "cv_logit_0": round(float(cv1), 4),
        "cv_logit_1": round(float(cv2), 4),
        "cv_logit_2": round(float(cv3), 4),
        "cv_logit_3": round(float(cv4), 4),
        "cv_image_brightness": round(float(img_brightness), 4),
        "cv_image_contrast": round(float(img_contrast), 4),
        "cv_image_resolution": img_resolution,
        "cv_has_face": has_face,

        # NLP features
        "nlp_text_len_chars": text_len_chars,
        "nlp_text_len_tokens": text_len_tokens,
        "nlp_num_sentences": num_sentences,
        "nlp_lexical_diversity": round(float(lexical_diversity), 4),
        "nlp_sentiment_score": round(float(sentiment_score), 4),
        "nlp_toxicity_score": round(float(toxicity_score), 4),
        "nlp_reading_ease": round(float(reading_ease), 2),
        "nlp_sentiment_label": sent_label,
        "nlp_toxic_label": tox_label,

        # Sequence (DL) features
        "seq_len_tokens": seq_len,
        "seq_entropy": round(float(seq_entropy), 4),
        "seq_repetition": round(float(seq_repetition), 4),

        # RAG / LLM features
        "rag_context_chars": ctx_chars,
        "rag_question_chars": question_chars,
        "rag_n_retrieved_docs": n_retrieved_docs,
        "rag_retrieval_score": round(float(retrieval_score), 4),
        "llm_prompt_tokens": prompt_tokens,
        "llm_completion_tokens": completion_tokens,
        "llm_bleu": round(float(bleu), 4),
        "llm_rouge_l": round(float(rouge_l), 4),
        "llm_faithfulness": round(float(faithfulness), 4),
        "llm_hallucination": hallucination,

        # Serving / observability
        "apm_latency_ms": int(latency_ms),
        "apm_p95_latency_ms": int(p95_latency_ms),
        "apm_throughput_rps": round(float(throughput_rps), 2),
        "apm_error_rate": round(float(error_rate), 4),
        "apm_cache_hit": cache_hit,
        "apm_retry_count": retry_count,
        "apm_queue_depth": queue_depth,
        "apm_cold_start": cold_start,

        # Targets
        "target_classification_revenue": cls_target,
        "target_regression_revenue_usd": reg_target,
        "target_anomaly": anomaly_label,
    })

df = pd.DataFrame(rows)
# Sanity asserts
assert len(df) >= 50_000, f"only {len(df)} rows"

csv_path = OUT_DIR / "capstone_dataset.csv"
df.to_csv(csv_path, index=False)
parquet_path = OUT_DIR / "capstone_dataset.parquet"
df.to_parquet(parquet_path, index=False)

print(f"rows={len(df)}  cols={len(df.columns)}")
print(f"csv  -> {csv_path}  ({os.path.getsize(csv_path)/1e6:.1f} MB)")
print(f"pq   -> {parquet_path} ({os.path.getsize(parquet_path)/1e6:.1f} MB)")
print(df.head(3).to_string())
print("--- distribution snapshot ---")
print(df[["task", "model", "region", "language", "nlp_sentiment_label"]].describe(include="all"))
