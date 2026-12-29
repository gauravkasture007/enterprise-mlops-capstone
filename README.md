# Capstone: ML and System Design

This workspace contains the capstone project in [`capstone_repo/capstone/`](./capstone_repo/capstone/). It demonstrates a synthetic-data ML pipeline alongside a FastAPI serving layer and a local Docker Compose infrastructure stack.

## Architecture

```text
scripts/generate_dataset.py
            |
            v
data/capstone_dataset.csv + data/capstone_dataset.parquet
            |
            v
src/data/dataset.py ---> src/models/train_all.py ---> data/artifacts/
            |                    |
            +--------------------+----> src/serving/app.py (FastAPI)
                                           |
                               Prometheus metrics at /metrics

Docker Compose: API + Redis + PostgreSQL + Kafka/Zookeeper
                + Prometheus + Grafana
```

- **Dataset:** `scripts/generate_dataset.py` creates a deterministic, 52,000-row synthetic dataset with classical ML, CV, NLP, sequence, RAG/LLM, and serving metrics.
- **Loading and validation:** `src/data/dataset.py` prefers Parquet when present and validates required columns and minimum row count.
- **Training:** `src/models/train_all.py` trains classical, NLP, and CV baselines. Classical models are saved under `data/artifacts/`; the training summary is written to `data/artifacts/summary.json`.
- **RAG:** `src/rag/pipeline.py` contains a small in-memory TF-IDF retrieval demo.
- **Serving and operations:** `src/serving/app.py` exposes health/readiness checks, `/v1/predict`, a dataset summary, and Prometheus metrics. It loads trained classification/regression artifacts when available and uses fallback formulas otherwise.
- **Local infrastructure:** `docker-compose.yml` runs the API with Redis, PostgreSQL, Kafka/Zookeeper, Prometheus, and Grafana. The API currently provides its own in-process behavior; the listed supporting services are available in the Compose stack.

## Run with Docker Compose

From the capstone directory:

```powershell
cd D:\project\capstone_repo\capstone
docker compose up --build
```

Services:

| Service | Local address |
|---|---|
| FastAPI | <http://localhost:8000> |
| Health | <http://localhost:8000/healthz> |
| Readiness | <http://localhost:8000/readyz> |
| Prometheus metrics | <http://localhost:8000/metrics> |
| Prometheus | <http://localhost:9090> |
| Grafana | <http://localhost:3001> |

Stop the stack with `docker compose down`.

## Generate, train, and test locally

Run these commands from `D:\project\capstone_repo\capstone`:

```powershell
python scripts/generate_dataset.py
python -m src.models.train_all
python -m pytest -q tests
```

The repository includes generated CSV and Parquet data under `capstone_repo/capstone/data/`, so generation is optional when using the checked-in dataset.