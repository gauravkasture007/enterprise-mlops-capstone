# Capstone Project: ML × System Design

A production-grade, end-to-end capstone covering **Machine Learning, Deep Learning, NLP, Computer Vision, LLMs and RAG**, deployed on a stack that exercises **every** core system-design concept (caching, load balancing, K8s, event-driven, observability, rate limiting, …).

> Built as a portfolio + interview-prep project for data-scientist roles.

---

## 🎯 Why this project exists

Most ML tutorials stop at `model.fit()`. Real-world data-scientists must also know how a model is **packaged**, **served**, **secured**, **monitored**, **retrained** and **rolled back** — without breaking users. This repo is the smallest faithful production design that does all of those things on one laptop (`docker-compose up`) and scales to AWS/GCP/Azure with one Terraform command.

---

## 📚 Repository contents

| Path | What it is |
|------|------------|
| `docs/01_software_engineering_concepts.md` | The 111 interview concepts (was turned into the PDF) |
| `docs/ARCHITECTURE.md` | System design + concept-to-component map |
| `data/capstone_dataset.csv` | **50,000+ rows × 60+ columns** synthetic dataset |
| `data/capstone_dataset.parquet` | Same, columnar Parquet format |
| `notebooks/` | 6 walk-through notebooks (EDA → classical ML → DL → NLP → CV → RAG → serving) |
| `src/` | All training & serving code (data, models, rag, serving, ops) |
| `configs/` | K8s manifests, Prometheus, Grafana dashboard, Helm chart |
| `scripts/` | Dataset generator, PDF renderer, benchmark harness |
| `tests/` | Unit + property + chaos tests |
| `Dockerfile`, `docker-compose.yml` | One-line local stack |
| `Makefile` | `make data | train | serve | test | chaos` |
| `requirements.txt` | Locked training and notebook dependencies |
| `requirements-api.txt` | CPU-only dependencies used by the API container |
| `.github/workflows/ci.yml` | CI: lint → test → build → scan → push |
| `infra/terraform/` | IaC: AWS stack in 1 `apply` |
| `LICENSE` | MIT |

---

## 🚀 Quickstart

```bash
# 1.  Clone
git clone https://github.com/<YOU>/capstone.git
cd capstone

# 2.  Generate the 50K+ synthetic dataset (deterministic, no internet needed)
make data

# 3.  Train all models (or stream notebooks individually)
make train

# 4.  Spin up the local production stack
docker compose up -d --build
# API  → http://localhost:8000
# UI   → http://localhost:8000/dashboard
# Graf → http://localhost:3001

# 5.  Run the test + chaos suite
make test
```

The API container installs only its serving dependencies from
`requirements-api.txt`; the full `requirements.txt` remains available for
training and notebooks. This keeps optional CUDA-dependent ML packages out of
the Docker API image.

The dashboard's linked data explorer filters by region, model, task, and
language. Group and split the filtered records, switch between bar, column,
doughnut, or table views, and export the current analysis as CSV.

---

## 🧠 What the 50k dataset lets you do

Every row contains **classical ML features + CV embeddings + NLP signals + sequence stats + RAG/LLM metrics + serving logs**.

That means **one DataFrame** powers every model branch:

| Stream | Columns used | Tasks |
|--------|--------------|-------|
| **Classical ML** | `feature_*` | classification + regression (XGBoost, LightGBM) |
| **Deep Learning** | `seq_*`, `cv_*` | LSTM, GRU, Transformer, ResNet-50, ViT |
| **NLP** | `nlp_*` | sentiment + toxicity (DistilBERT, RoBERTa) |
| **Computer Vision** | `cv_*` | image classifier on synthetic embeddings |
| **LLM** | `llm_*` | instruction tuning, faithfulness, hallucination |
| **RAG** | `rag_*` | retrieval at Recall@5, faithfulness eval |
| **Production / APM** | `apm_*` | anomaly detection, SLO burn-down |

The same 50k rows are also used to evaluate **observability** (latency, throughput) and **autoscaling**.

---

## 🏗️ Architecture

(see [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for the full concept-to-component map)

```
clients ─► CDN+WAF ─► API Gateway ─► FastAPI ─► Triton / KServe
            │              │             │           │
        rate limit    OAuth+JWT     circuit    feature store
        cors, csrf    JWT rotation   breakers  vector DB
        DDoS shield   API versions  timeouts   Postgres
                      retries       retries    Kafka
                      idempotency   cache      DLQ
```

---

## 📊 KPIs (the harness in `scripts/benchmark.py` measures them)

| Stream | KPI | Target |
|--------|-----|--------|
| Classification (revenue) | ROC-AUC | ≥ 0.78 |
| Regression (revenue $) | RMSE | ≤ $40 |
| Sequence model | Accuracy | ≥ 0.72 |
| CV classifier | top-1 | ≥ 0.75 |
| NLP sentiment | macro-F1 | ≥ 0.71 |
| RAG retrieval | Recall@5 | ≥ 0.80 |
| RAG end-to-end | Correctness | ≥ 0.65 |
| LLM faithfulness | Faithfulness score | ≥ 0.55 |
| LLM hallucination | 1 - hallucination | ≥ 0.94 |
| Serving p95 latency | P95 | ≤ 300 ms |
| Serving availability | SLO | ≥ 99.9% |
| Anomaly detection | F1 | ≥ 0.70 |

### API latency benchmark

Start the API (and Redis for cache measurements), then run:

```bash
python scripts/benchmark.py --api --base-url http://localhost:8000 \
  --requests 100 --concurrency 10
```

The API mode reports p50/p95/p99 latency and throughput for `/healthz` and
`/v1/predict`. It also reports prediction cache speedup by comparing a unique
initial request with repeated requests for that same payload; Redis must be
available for the repeated requests to measure cache hits. Use `--output
results.json` to save the report. API timestamps and generated dataset
timestamps use ISO-8601 with the `Asia/Kolkata` (`+05:30`) offset.

---

## ✅ Interview-prep mode

Every software-engineering concept from the original "Who's gonna tell vibe coders" list is
mapped to a concrete file or piece of code in this repo. The full table is in
[`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md). Use it as a study guide:

1. Open the concept list
2. Jump to the file in the map
3. Read the actual implementation
4. Now you can talk about it in an interview with a real example

---

## 🛡️ License

MIT. See [`LICENSE`](LICENSE).

---

## 🙌 Acknowledgements

- Dataset is 100% synthetic (Faker + NumPy), so it is safe to publish/host anywhere
- Models used: scikit-learn, XGBoost, LightGBM, PyTorch, HuggingFace Transformers
- Inspired by "System Design Interview" by Alex Xu, "Designing Data-Intensive Applications"
  by Martin Kleppmann and "ML Systems" by Matei Zaharia
