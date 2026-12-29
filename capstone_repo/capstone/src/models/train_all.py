"""Train baseline models for every stream on the 50k synthetic dataset.

This is the entrypoint suggested by the Makefile: ``make train``.
"""
from __future__ import annotations

import time
from pathlib import Path

import joblib
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score, f1_score, root_mean_squared_error, roc_auc_score,
)
from sklearn.model_selection import train_test_split

from src.data.dataset import get_features_and_targets, load_frame

ARTIFACTS = Path(__file__).resolve().parents[2] / "data" / "artifacts"
ARTIFACTS.mkdir(parents=True, exist_ok=True)


def train_classical(df):
    X, y_cls, y_reg, y_anom = get_features_and_targets(df)

    # ----- 1) Classification (revenue above baseline) ---------------------
    Xtr, Xte, ytr, yte = train_test_split(
        X, y_cls, test_size=0.2, random_state=42, stratify=y_cls
    )
    t0 = time.perf_counter()
    clf = LogisticRegression(max_iter=1000).fit(Xtr, ytr)
    proba = clf.predict_proba(Xte)[:, 1]
    auc = roc_auc_score(yte, proba)
    acc = accuracy_score(yte, clf.predict(Xte))
    print(f"[classical] classification   AUC={auc:.4f}  Acc={acc:.4f}  "
          f"({time.perf_counter()-t0:.1f}s)")

    # ----- 2) Regression (revenue $) --------------------------------------
    Xtr, Xte, ytr, yte = train_test_split(
        X, y_reg, test_size=0.2, random_state=42
    )
    t0 = time.perf_counter()
    reg = RandomForestRegressor(n_estimators=120, n_jobs=-1, random_state=42).fit(
        Xtr, ytr
    )
    rmse = root_mean_squared_error(yte, reg.predict(Xte))
    print(f"[classical] regression      RMSE=${rmse:.2f}  "
          f"({time.perf_counter()-t0:.1f}s)")

    # ----- 3) Anomaly detection (F1) --------------------------------------
    Xtr, Xte, ytr, yte = train_test_split(
        X, y_anom, test_size=0.2, random_state=42, stratify=y_anom
    )
    t0 = time.perf_counter()
    anom = RandomForestClassifier(n_estimators=240, n_jobs=-1,
                                  random_state=42, class_weight="balanced").fit(
        Xtr, ytr
    )
    anom_pred = anom.predict(Xte)
    f1 = f1_score(yte, anom_pred)
    print(f"[classical] anomaly_f1      F1={f1:.4f}  "
          f"({time.perf_counter()-t0:.1f}s)")

    joblib.dump(clf, ARTIFACTS / "revenue_classifier.joblib")
    joblib.dump(reg, ARTIFACTS / "revenue_regressor.joblib")
    joblib.dump(anom, ARTIFACTS / "anomaly_classifier.joblib")

    return {"cls_auc": auc, "reg_rmse": rmse, "anom_f1": f1}


def train_nlp(df):
    from sklearn.pipeline import Pipeline
    from sklearn.feature_extraction.text import HashingVectorizer
    # Synthetic: convert a numeric fingerprint into a "text" bag-of-words
    text = (
        df["nlp_lexical_diversity"].round(2).astype(str) + " "
        + df["nlp_sentiment_score"].round(2).astype(str) + " "
        + df["nlp_toxicity_score"].round(2).astype(str) + " "
        + df["nlp_text_len_tokens"].astype(str)
    )
    y = (df["nlp_sentiment_label"] == "positive").astype(int)
    Xtr, Xte, ytr, yte = train_test_split(
        text, y, test_size=0.2, random_state=42, stratify=y
    )
    t0 = time.perf_counter()
    pipe = Pipeline([
        ("vec", HashingVectorizer(n_features=2**16)),
        ("clf", LogisticRegression(max_iter=400)),
    ]).fit(Xtr, ytr)
    predictions = pipe.predict(Xte)
    acc = accuracy_score(yte, predictions)
    macro_f1 = f1_score(yte, predictions, average="macro")
    print(f"[nlp]      sentiment       Acc={acc:.4f}  Macro-F1={macro_f1:.4f}  "
          f"({time.perf_counter()-t0:.1f}s)")
    return {"nlp_acc": acc, "nlp_macro_f1": macro_f1}


def _make_cv_target(features):
    import numpy as np

    logits = features[["cv_logit_0", "cv_logit_1", "cv_logit_2",
                       "cv_logit_3"]].to_numpy()
    brightness = features["cv_image_brightness"].to_numpy()
    contrast = features["cv_image_contrast"].to_numpy()

    scores = np.column_stack([
        logits[:, 0] + brightness * contrast - 0.2 * logits[:, 1] ** 2,
        logits[:, 1] + np.sin(np.pi * brightness)
        - 0.2 * logits[:, 2] * logits[:, 3],
        logits[:, 2] + contrast ** 2 - 0.2 * logits[:, 0] * logits[:, 3],
        logits[:, 3] + brightness ** 2 - 0.2 * logits[:, 0] * logits[:, 1],
    ])
    noise = np.random.default_rng(42).normal(0, 0.5, size=scores.shape)
    return np.argmax(scores + noise, axis=1)


def train_cv(df):
    X = df[["cv_logit_0", "cv_logit_1", "cv_logit_2", "cv_logit_3",
            "cv_image_brightness", "cv_image_contrast"]]
    y = _make_cv_target(X)
    Xtr, Xte, ytr, yte = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    t0 = time.perf_counter()
    rf = RandomForestClassifier(n_estimators=200, n_jobs=-1,
                                random_state=42).fit(Xtr, ytr)
    acc = rf.score(Xte, yte)
    print(f"[cv]       classifier      Acc={acc:.4f}  ({time.perf_counter()-t0:.1f}s)")
    return {"cv_acc": acc}


def main():
    print("Loading dataset ...")
    df = load_frame()
    print(f"{len(df)} rows loaded.")

    summary = {}
    print("\n=== Classical ML ===")
    summary.update(train_classical(df))
    print("\n=== NLP ===")
    summary.update(train_nlp(df))
    print("\n=== CV ===")
    summary.update(train_cv(df))

    import json
    out = ARTIFACTS / "summary.json"
    out.write_text(json.dumps(summary, indent=2))
    print(f"\nWrote {out}")


if __name__ == "__main__":
    main()
