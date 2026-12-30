from __future__ import annotations

import json
import time
from itertools import product
from datetime import datetime, timedelta
from unittest.mock import Mock

import pandas as pd
import pytest
from fastapi.testclient import TestClient
from prometheus_client import CONTENT_TYPE_LATEST
from redis.exceptions import ConnectionError as RedisConnectionError

from src.serving import app as serving


def assert_ist_timestamp(timestamp):
    assert datetime.fromisoformat(timestamp).utcoffset() == timedelta(hours=5, minutes=30)


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(
        serving, "load_frame", lambda: pd.DataFrame({"region": ["us-east"]})
    )
    monkeypatch.setattr(serving, "MODEL_FILES", {})
    monkeypatch.setattr(serving, "_get_redis_client", lambda: None)
    with TestClient(serving.app) as test_client:
        yield test_client


def test_healthz_readyz_predict_and_metrics(client):
    health = client.get("/healthz")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert health.json()["rows_loaded"] == 1
    assert_ist_timestamp(health.json()["timestamp"])

    ready = client.get("/readyz")
    assert ready.status_code == 200
    assert ready.json()["status"] == "ready"
    assert_ist_timestamp(ready.json()["timestamp"])

    prediction = client.post(
        "/v1/predict",
        headers={"x-trace-id": "test-trace"},
        json={
            "user_id": "u_test",
            "features": {
                "feature_engagement": 0.5,
                "feature_purchase_propensity": 0.3,
                "feature_recency": 0.5,
            },
        },
    )
    assert prediction.status_code == 200
    assert prediction.json()["prediction_revenue_above_baseline"] == 0
    assert prediction.json()["estimated_revenue_usd"] == 1394.0
    assert prediction.json()["trace_id"] == "test-trace"
    assert_ist_timestamp(prediction.json()["timestamp"])

    metrics = client.get("/metrics")
    assert metrics.status_code == 200
    assert metrics.headers["content-type"].startswith(
        CONTENT_TYPE_LATEST.split(";")[0]
    )
    assert b"# HELP" in metrics.content


def test_dashboard_is_served_from_root_and_dashboard_route(client):
    for path in ("/", "/dashboard"):
        response = client.get(path)
        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]
        assert "Your serving overview" in response.text
        assert "/v1/dataset/summary" in response.text
        assert "/v1/dataset/analysis" in response.text
        assert "/v1/predict" in response.text


def test_dataset_summary_includes_region_breakdowns(client):
    serving._DATA["raw"] = pd.DataFrame({
        "region": ["us-east", "us-east", "ap-south"],
        "model": ["xgboost", "random_forest", "xgboost"],
        "task": ["classification", "classification", "regression"],
        "language": ["en", "en", "hi"],
    })

    response = client.get("/v1/dataset/summary")

    assert response.status_code == 200
    summary = response.json()
    assert summary["rows"] == 3
    assert summary["by_region"] == {
        "ap-south": {
            "records": 1,
            "models": {"xgboost": 1},
            "tasks": {"regression": 1},
            "languages": {"hi": 1},
        },
        "us-east": {
            "records": 2,
            "models": {"xgboost": 1, "random_forest": 1},
            "tasks": {"classification": 2},
            "languages": {"en": 2},
        },
    }


def test_dataset_analysis_links_dimensions_and_applies_filters(client):
    serving._DATA["raw"] = pd.DataFrame({
        "region": ["us-east", "us-east", "us-east", "ap-south", "ap-south"],
        "model": ["xgboost", "xgboost", "random_forest", "xgboost", "random_forest"],
        "task": ["classification", "regression", "classification", "regression", "classification"],
        "language": ["en", "fr", "en", "hi", "hi"],
    })

    response = client.get(
        "/v1/dataset/analysis",
        params={
            "region": "us-east",
            "group_by": "task",
            "split_by": "model",
        },
    )

    assert response.status_code == 200
    result = response.json()
    assert result["total_rows"] == 5
    assert result["rows"] == 3
    assert result["filters"] == {"region": "us-east"}
    assert result["group_by"] == "task"
    assert result["split_by"] == "model"
    assert {
        row["category"]: row["values"]
        for row in result["results"]
    } == {
        "classification": {"random_forest": 1, "xgboost": 1},
        "regression": {"xgboost": 1},
    }
    assert sum(row["total"] for row in result["results"]) == result["rows"]

    fully_filtered = client.get(
        "/v1/dataset/analysis",
        params={
            "region": "us-east",
            "model": "xgboost",
            "task": "classification",
            "language": "en",
            "group_by": "region",
            "split_by": "task",
        },
    )
    assert fully_filtered.status_code == 200
    assert fully_filtered.json()["rows"] == 1
    assert fully_filtered.json()["results"] == [
        {
            "category": "us-east",
            "values": {"classification": 1},
            "total": 1,
        }
    ]

    filtered = client.get(
        "/v1/dataset/analysis",
        params={"region": "ap-south", "group_by": "language"},
    )
    assert filtered.status_code == 200
    assert filtered.json()["results"] == [
        {"category": "hi", "values": {"Records": 2}, "total": 2}
    ]

    assert client.get(
        "/v1/dataset/analysis", params={"region": "moon-base"}
    ).status_code == 422
    assert client.get(
        "/v1/dataset/analysis",
        params={"group_by": "task", "split_by": "task"},
    ).status_code == 422


def test_dataset_analysis_all_filter_and_group_split_combinations(client):
    dimensions = {
        "region": ["us-east", "eu-west"],
        "model": ["xgboost", "random_forest"],
        "task": ["classification", "regression"],
        "language": ["en", "fr"],
    }
    serving._DATA["raw"] = pd.DataFrame(
        [
            dict(zip(dimensions, values))
            for values in product(*dimensions.values())
        ]
    )
    group_split_pairs = [
        (group_by, split_by)
        for group_by in dimensions
        for split_by in ("none", *(key for key in dimensions if key != group_by))
    ]
    filter_options = [
        ("all", *values) for values in dimensions.values()
    ]
    checked = 0

    for selected_values in product(*filter_options):
        filters = {
            key: value
            for key, value in zip(dimensions, selected_values)
            if value != "all"
        }
        filtered = serving._DATA["raw"]
        for column, value in filters.items():
            filtered = filtered[filtered[column] == value]

        for group_by, split_by in group_split_pairs:
            response = client.get(
                "/v1/dataset/analysis",
                params={
                    **filters,
                    "group_by": group_by,
                    "split_by": split_by,
                },
            )
            assert response.status_code == 200, (filters, group_by, split_by)
            result = response.json()
            assert result["rows"] == len(filtered), (filters, group_by, split_by)
            assert result["filters"] == filters

            expected = {}
            group_columns = [group_by]
            if split_by != "none":
                group_columns.append(split_by)
            for keys, count in filtered.groupby(
                group_columns, sort=True, observed=True
            ).size().items():
                key_values = keys if isinstance(keys, tuple) else (keys,)
                category = str(key_values[0])
                series = "Records" if split_by == "none" else str(key_values[1])
                expected.setdefault(category, {})[series] = int(count)

            actual = {
                row["category"]: row["values"]
                for row in result["results"]
            }
            assert actual == expected, (filters, group_by, split_by)
            assert sum(row["total"] for row in result["results"]) == len(filtered)
            checked += 1

    assert checked == 1296


def test_readyz_rejects_empty_dataset(monkeypatch):
    monkeypatch.setattr(serving, "load_frame", lambda: pd.DataFrame())
    monkeypatch.setattr(serving, "MODEL_FILES", {})
    with TestClient(serving.app) as client:
        response = client.get("/readyz")
    assert response.status_code == 503


def test_cors_origins_default_to_localhost_and_support_configuration(monkeypatch):
    monkeypatch.delenv("CORS_ORIGINS", raising=False)
    assert serving._cors_origins_from_env() == [
        "http://localhost",
        "http://127.0.0.1",
    ]

    monkeypatch.setenv("CORS_ORIGINS", "https://app.example, https://admin.example")
    assert serving._cors_origins_from_env() == [
        "https://app.example",
        "https://admin.example",
    ]


def test_cors_origins_reject_wildcard(monkeypatch):
    monkeypatch.setenv("CORS_ORIGINS", "*")
    with pytest.raises(ValueError, match="explicit origins"):
        serving._cors_origins_from_env()


def test_rate_limit_uses_first_forwarded_ip(client):
    serving._TOKENS.clear()
    serving._TOKENS["198.51.100.10"] = (0, time.time())

    response = client.post(
        "/v1/predict",
        headers={"x-forwarded-for": "198.51.100.10, 10.0.0.2"},
        json={"user_id": "u_test", "features": {}},
    )

    assert response.status_code == 429


def test_predict_uses_cached_response(client, monkeypatch):
    redis_client = Mock()
    redis_client.get.return_value = json.dumps({
        "prediction_revenue_above_baseline": 1,
        "estimated_revenue_usd": 123.45,
        "model_version": "v1.0.0",
    })
    monkeypatch.setattr(serving, "_get_redis_client", lambda: redis_client)

    response = client.post(
        "/v1/predict",
        headers={"x-trace-id": "cache-hit"},
        json={"user_id": "u_test", "features": {}},
    )

    assert response.status_code == 200
    response_body = response.json()
    assert response_body["prediction_revenue_above_baseline"] == 1
    assert response_body["estimated_revenue_usd"] == 123.45
    assert response_body["model_version"] == "v1.0.0"
    assert response_body["trace_id"] == "cache-hit"
    assert_ist_timestamp(response_body["timestamp"])
    redis_client.get.assert_called_once()
    redis_client.set.assert_not_called()


def test_predict_caches_inference_on_miss_with_sixty_second_ttl(
    client, monkeypatch
):
    redis_client = Mock()
    redis_client.get.return_value = None
    monkeypatch.setattr(serving, "_get_redis_client", lambda: redis_client)

    response = client.post(
        "/v1/predict",
        json={"user_id": "u_test", "features": {"feature_purchase_propensity": 0.3}},
    )

    assert response.status_code == 200
    assert response.json()["estimated_revenue_usd"] == 1394.0
    redis_client.set.assert_called_once()
    assert redis_client.set.call_args.kwargs["ex"] == 60
    cached_response = json.loads(redis_client.set.call_args.args[1])
    assert "trace_id" not in cached_response
    assert "timestamp" not in cached_response


def test_predict_falls_back_when_redis_connection_fails(client, monkeypatch):
    redis_client = Mock()
    redis_client.get.side_effect = RedisConnectionError("Redis unavailable")
    monkeypatch.setattr(serving, "_get_redis_client", lambda: redis_client)

    response = client.post(
        "/v1/predict",
        json={"user_id": "u_test", "features": {"feature_purchase_propensity": 0.3}},
    )

    assert response.status_code == 200
    assert response.json()["estimated_revenue_usd"] == 1394.0
    redis_client.set.assert_not_called()

