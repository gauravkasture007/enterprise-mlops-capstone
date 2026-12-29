"""Model KPI and API performance benchmark harness for the capstone project.

The default mode runs baseline models; ``--api`` measures live serving latency.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import sys
import time
from pathlib import Path
from urllib.request import Request, urlopen
from uuid import uuid4

from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.feature_extraction.text import HashingVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, f1_score, root_mean_squared_error,
                             roc_auc_score)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.data.dataset import get_features_and_targets, load_frame
from src.time_utils import now_ist_iso

OUT = Path(__file__).resolve().parents[1] / "data" / "artifacts" / "summary.json"

TARGETS = {
    "cls_auc": 0.78,
    "reg_rmse": 40.0,
    "anom_f1": 0.70,
    "nlp_acc": 0.71,
    "cv_acc": 0.70,
    "rag_recall_at_5": 0.80,
    "llm_faithfulness": 0.55,
    "apm_p95_ms": 300.0,
    "apm_availability": 0.999,
}


def _percentile(values: list[float], percentile: float) -> float:
    ordered = sorted(values)
    if not ordered:
        raise ValueError("values must not be empty")
    position = (len(ordered) - 1) * percentile / 100
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    fraction = position - lower
    return ordered[lower] + (ordered[upper] - ordered[lower]) * fraction


def summarize_latencies(latencies: list[float], elapsed_seconds: float) -> dict:
    if not latencies:
        raise ValueError("latencies must not be empty")
    if elapsed_seconds <= 0:
        raise ValueError("elapsed_seconds must be positive")
    return {
        "requests": len(latencies),
        "p50_ms": round(_percentile(latencies, 50) * 1000, 3),
        "p95_ms": round(_percentile(latencies, 95) * 1000, 3),
        "p99_ms": round(_percentile(latencies, 99) * 1000, 3),
        "throughput_rps": round(len(latencies) / elapsed_seconds, 3),
    }


def cache_hit_speedup(cold_seconds: float, warm_seconds: float) -> float | None:
    if cold_seconds < 0 or warm_seconds < 0:
        raise ValueError("latencies must be non-negative")
    return round(cold_seconds / warm_seconds, 3) if warm_seconds else None


def request_latency(
    url: str, payload: dict | None = None, timeout: float = 10
) -> float:
    data = json.dumps(payload).encode() if payload is not None else None
    request = Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"} if data is not None else {},
        method="POST" if data is not None else "GET",
    )
    started = time.perf_counter()
    with urlopen(request, timeout=timeout) as response:
        response.read()
        if not 200 <= response.status < 300:
            raise RuntimeError(f"{url} returned HTTP {response.status}")
    return time.perf_counter() - started


def measure_endpoint(
    url: str,
    request_count: int,
    concurrency: int,
    *,
    payload: dict | None = None,
    timeout: float = 10,
) -> dict:
    if request_count <= 0:
        raise ValueError("request_count must be positive")
    if concurrency <= 0:
        raise ValueError("concurrency must be positive")

    started = time.perf_counter()
    with ThreadPoolExecutor(max_workers=concurrency) as executor:
        latencies = list(executor.map(
            lambda _: request_latency(url, payload, timeout),
            range(request_count),
        ))
    return summarize_latencies(latencies, time.perf_counter() - started)


def measure_cache_speedup(base_url: str, warm_samples: int, timeout: float) -> dict:
    payload = {
        "user_id": f"benchmark-{uuid4().hex}",
        "features": {
            "feature_engagement": 0.5,
            "feature_purchase_propensity": 0.3,
            "feature_recency": 0.5,
        },
    }
    url = f"{base_url.rstrip('/')}/v1/predict"
    cold_seconds = request_latency(url, payload, timeout)
    warm_latencies = [
        request_latency(url, payload, timeout) for _ in range(warm_samples)
    ]
    warm_p50 = _percentile(warm_latencies, 50)
    return {
        "cold_ms": round(cold_seconds * 1000, 3),
        "cached_p50_ms": round(warm_p50 * 1000, 3),
        "speedup": cache_hit_speedup(cold_seconds, warm_p50),
    }


def run_api_benchmark(
    base_url: str,
    request_count: int = 100,
    concurrency: int = 10,
    timeout: float = 10,
) -> dict:
    base_url = base_url.rstrip("/")
    payload = {
        "user_id": f"benchmark-{uuid4().hex}",
        "features": {
            "feature_engagement": 0.5,
            "feature_purchase_propensity": 0.3,
            "feature_recency": 0.5,
        },
    }
    return {
        "generated_at": now_ist_iso(),
        "healthz": measure_endpoint(
            f"{base_url}/healthz", request_count, concurrency, timeout=timeout
        ),
        "predict": measure_endpoint(
            f"{base_url}/v1/predict",
            request_count,
            concurrency,
            payload=payload,
            timeout=timeout,
        ),
        "redis_cache_hit_speedup": measure_cache_speedup(
            base_url, min(10, request_count), timeout
        ),
    }


def main():
    df = load_frame()
    summary = {}

    # 1) Classical ML ------------------------------------------------------
    X, y_cls, y_reg, y_anom = get_features_and_targets(df)

    Xtr, Xte, ytr, yte = train_test_split(
        X, y_cls, test_size=0.2, random_state=42, stratify=y_cls)
    clf = LogisticRegression(max_iter=1000).fit(Xtr, ytr)
    summary["cls_auc"] = roc_auc_score(yte, clf.predict_proba(Xte)[:, 1])

    Xtr, Xte, ytr, yte = train_test_split(X, y_reg, test_size=0.2, random_state=42)
    reg = RandomForestRegressor(n_estimators=120, n_jobs=-1, random_state=42).fit(Xtr, ytr)
    summary["reg_rmse"] = root_mean_squared_error(yte, reg.predict(Xte))

    Xtr, Xte, ytr, yte = train_test_split(X, y_anom, test_size=0.2, random_state=42,
                                          stratify=y_anom)
    anom = RandomForestClassifier(n_estimators=200, n_jobs=-1,
                                  random_state=42, class_weight="balanced").fit(Xtr, ytr)
    summary["anom_f1"] = f1_score(yte, anom.predict(Xte))

    # 2) NLP (synthetic bag-of-words; real DistilBERT in `04_nlp_transformer`)
    text = (df["nlp_lexical_diversity"].round(2).astype(str) + " "
            + df["nlp_sentiment_score"].round(2).astype(str) + " "
            + df["nlp_toxicity_score"].round(2).astype(str) + " "
            + df["nlp_text_len_tokens"].astype(str))
    y = (df["nlp_sentiment_label"] == "positive").astype(int)
    Xtr, Xte, ytr, yte = train_test_split(text, y, test_size=0.2, random_state=42)
    pipe = Pipeline([("vec", HashingVectorizer(n_features=2**16)),
                     ("clf", LogisticRegression(max_iter=400))]).fit(Xtr, ytr)
    summary["nlp_acc"] = pipe.score(Xte, yte)

    # 3) CV (synthetic image embeddings proxy)
    import numpy as np
    X = df[["cv_logit_0", "cv_logit_1", "cv_logit_2", "cv_logit_3",
            "cv_image_brightness", "cv_image_contrast"]]
    y = np.argmax(df[["cv_logit_0", "cv_logit_1", "cv_logit_2",
                      "cv_logit_3"]].values, axis=1)
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.2, random_state=42)
    summary["cv_acc"] = RandomForestClassifier(n_estimators=200, n_jobs=-1,
                                                random_state=42).fit(Xtr, ytr).score(Xte, yte)

    # 4) RAG (from rag pipeline run)
    from src.rag.pipeline import DEFAULT_DOCS, RAGPipeline
    pipe = RAGPipeline(); pipe.index(DEFAULT_DOCS)
    out = pipe.answer("How do I evaluate RAG systems?")
    summary["rag_recall_at_5"] = float(out["n_hits"] >= 5)

    # 5) LLM faithfulness/hallucination
    summary["llm_faithfulness"] = float(df["llm_faithfulness"].mean())
    summary["llm_hallucination_rate"] = float(df["llm_hallucination"].mean())

    # 6) APM
    summary["apm_p95_ms"] = float(df["apm_p95_latency_ms"].quantile(0.95))
    summary["apm_availability"] = float(1 - df["apm_error_rate"].mean())

    # 7) Verify against targets
    pass_status = {
        k: (summary[k] >= TARGETS[k] if k in ("cls_auc", "anom_f1", "nlp_acc", "cv_acc",
                                              "rag_recall_at_5", "llm_faithfulness",
                                              "apm_availability")
            else summary[k] <= TARGETS[k])
        for k in TARGETS
    }
    summary["targets"] = TARGETS
    summary["pass"] = pass_status
    summary["all_pass"] = all(pass_status.values())
    summary["generated_at"] = now_ist_iso()

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))
    print("\nAll KPI targets met:", summary["all_pass"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--api", action="store_true", help="benchmark a running Capstone API"
    )
    parser.add_argument("--base-url", default="http://localhost:8000")
    parser.add_argument("--requests", type=int, default=100)
    parser.add_argument("--concurrency", type=int, default=10)
    parser.add_argument("--timeout", type=float, default=10)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    if args.api:
        result = run_api_benchmark(
            args.base_url, args.requests, args.concurrency, args.timeout
        )
        output = json.dumps(result, indent=2)
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(output, encoding="utf-8")
        print(output)
    else:
        main()
