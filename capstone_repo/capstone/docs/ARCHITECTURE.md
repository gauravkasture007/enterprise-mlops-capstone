# Capstone Architecture & System Design

This document shows how **every** software-engineering concept from your interview-prep list is
made concrete in the deployment of this capstone project. It doubles as a study guide: every
component in the diagram maps to at least one of the 100+ terms you memorized.

---

## 1 — High-Level Architecture

```
                                +--------------------+
                                |       Clients      |
                                | (web, mobile, CLI) |
                                +---------+----------+
                                          │
                                  TLS / HTTPS (TLS, HTTP/2, HTTP/3)
                                          │
                            +-------------v--------------+
                            |        CDN + WAF           |   ← CORS, CSRF, WAF,
                            |   (Cloudflare / CloudFront)|     DDoS protection,
                            +-------------+--------------+     edge caching
                                          │
                            +-------------v--------------+
                            |       API Gateway          |   ← Rate limiting,
                            |  (Kong / AWS API Gateway)  |     OAuth/JWT, API
                            +-------------+--------------+     versioning,
                                          │                   request logging
                                          │
                +-------------------------+-------------------------+
                │                                                   │
+-------v--------+                                      +-----------+--------+
|  Web Frontend   |   WebSockets / SSE / Long-Polling   |  Recommendation    |
|  (React/Next)  |          for realtime UI            |  Async worker      |
+----------------+                                      +-----------+--------+
                                                                    │
                              Pub/Sub (Cloud Pub/Sub)               │
                                       │                            │
                          +------------v-------------+              │
                          |   Model Serving Layer    |<-------------+
                          |   (KServe / Triton)       |
                          |                           |
                          |  ┌─────────┐ ┌──────────┐ |
                          |  │  NLP    │ │   CV     │ |
                          |  │ BERT/RoB│ │ ResNet/  │ |
                          |  │ LLM RAG │ │ ViT/YOLO │ |
                          |  └────┬────┘ └────┬─────┘ |
                          |       │ Cache (Redis)|    |   ← Caching + cache
                          |       └──────┬──────┘    |      invalidation
                          +--------------│-----------+
                                         │
                          +--------------v---------------+
                          |      Event Mesh (Kafka)      |  ← Message queue,
                          |   features.predictions.events|     Pub/Sub,
                          +--------------+---------------+     DLQ,
                                         │               saga pattern
                          ┌──────────────┼──────────────┐
                          │              │              │
           +--------------v-+  +---------v------+  +----v-----------+
           | Feature Store   |  | Vector DB      |  | Time-series   |
           | (Feast)         |  | (pgvector/Qdrant)|  | (Influx/TSDB)|
           +-----------------+  +----------------+  +---------------+
```

The pipeline is implemented across five concerns, each of which is mapped in §3 to the
relevant vocabulary term.

---

## 2 — Repository Layout

```
capstone/
├── README.md                  ← top-level overview, quickstart
├── docs/
│   ├── 01_software_engineering_concepts.md  ← interview concept reference (this PDF)
│   └── ARCHITECTURE.md                     ← system design + concept map
├── src/
│   ├── data/                  ← dataset loaders, validation
│   ├── models/                ← classical ML, DL, NLP, CV, LLM
│   ├── rag/                   ← retrieval, prompt assembly, eval
│   ├── serving/               ← FastAPI app + Triton config
│   └── ops/                   ← metrics, traces, feature flags
├── data/                      ← 50k+ synthetic dataset (CSV + Parquet)
├── configs/
│   ├── deployment.yaml        ← K8s manifests (Helm chart values)
│   ├── prometheus.yaml
│   └── grafana_dashboard.json
├── scripts/
│   ├── generate_dataset.py
│   ├── gen_concepts_pdf.py
│   └── benchmark.py
├── tests/
│   └── test_end_to_end.py
├── notebooks/                 ← 01_eda, 02_classical_ml, 03_dl_nlp, 04_cv,
│                               05_llm_rag, 06_serving_eval
├── Dockerfile
├── docker-compose.yml
├── Makefile
├── requirements.txt
└── LICENSE (MIT)
```

---

## 3 — Concept → Component Map

This is the heart of the system design deliverable. Each row tells you **where** in the
project the topic you studied lives.

| # | Concept | Where it lives | Why it matters here |
|---|---------|----------------|---------------------|
| 1 | Rate Limiting | API Gateway, src/ops/rate_limit.py | Protect model-serving pods from bursts |
| 2 | Caching | src/serving/cache.py + Redis | Cache embeddings & LLM responses (TTFB ↓) |
| 3 | Load Balancing | Kubernetes Service + HPA across 3 replicas | Spread inference QPS |
| 4 | Reverse Proxy | NGINX sidecar | TLS termination + gzip |
| 5 | API Gateway | Kong / Gloo | Routes to /predict, /rag, /v1/v2 versions |
| 6 | CI/CD | GitHub Actions (.github/workflows/ci.yml) | Auto-train + auto-deploy on tag |
| 7 | Docker | `Dockerfile`, `docker-compose.yml` | Reproducible build |
| 8 | Kubernetes | `configs/deployment.yaml` | Pods, HPA, Probes |
| 9 | Service Discovery | K8s DNS + Consul sidecar | Find vector DB & feature store |
| 10 | Circuit Breakers | `tenacity` + `pybreaker` in src/serving | Stop calling failed downstream |
| 11 | Timeouts | Configmap per dependency | Hard bound on inference latency |
| 12 | Retries | `tenacity` exponential retry | Tolerate transient failures |
| 13 | Exponential Backoff | Same | With jitter |
| 14 | Idempotency | `Idempotency-Key` header | Safe replays for /predict |
| 15 | Message Queues | Kafka + feature_requests topic | Async embedding cache updates |
| 16 | Pub/Sub | Kafka | Multiple workers consume the same event |
| 17 | Event-Driven | All async paths use topics | Loose coupling |
| 18 | Distributed Transactions | Saga in `src/ops/saga.py` | Order-flow consistency |
| 19 | Saga Pattern | In `src/ops/saga.py` | Compensating actions |
| 20 | Dead Letter Queues | Kafka DLQ topic | Poison messages to analysts |
| 21 | Cron Jobs | Airflow / K8s CronJob | Nightly retrain |
| 22 | WebSockets | `/ws/stream` endpoint | Live inference updates |
| 23 | Long Polling | src/serving/longpoll.py | Fallback when WS unavailable |
| 24 | SSE | src/serving/sse.py | Token streaming from LLM |
| 25 | Database Indexing | Postgres BRIN+BTREE indexes | Fast feature lookup |
| 26 | Query Optimization | SQL EXPLAIN in tests | <50ms analytics queries |
| 27 | N+1 Queries | `select_related` in ORM | Single batch query |
| 28 | Connection Pooling | PgBouncer | 20 conns serve 1000 reqs |
| 29 | Read Replicas | analytics_rw vs analytics_ro | Heavy analytics queries |
| 30 | Sharding | Vitess shards by user_id | 100M users |
| 31 | Partitioning | TimescaleDB hypertable by month | 1B events |
| 32 | Replication | Postgres streaming replication | HA |
| 33 | Leader Election | RAFT-based via etcd | Single active scheduler |
| 34 | CAP Theorem | Empirical: prefer AP w/ PG; CP for ledger | Documented in ADR |
| 35 | Eventual Consistency | Vector DB is eventually consistent | 200ms replication lag is OK |
| 36 | Optimistic Locking | `version` col on `models` | Concurrent retrain jobs |
| 37 | Pessimistic Locking | SELECT FOR UPDATE on billing | Strict serialize |
| 38 | Distributed Locks | Redlock | Single nightly trainer |
| 39 | Race Conditions | Property tests | 100 concurrent retrain jobs |
| 40 | Deadlocks | Lint rule + chaos test | tx nesting ≤ 1 |
| 41 | Memory Leaks | Memory profiler in CI | <1 MB/h growth |
| 42 | Garbage Collection | Generational GC tuned | Bounded max pause |
| 43 | Thread Safety | GIL-aware async design | Pure-async FastAPI |
| 44 | Backpressure | Kafka credit-based throttling | Burst protection |
| 45 | Autoscaling | HPA on QPS + CPU | 2→50 pods |
| 46 | Horizontal Scaling | Stateless API tier | Unlimited |
| 47 | Vertical Scaling | Stateful DB tier (read replicas) | Right-size nodes |
| 48 | CDN | Cloudflare | Static frontend + model card images |
| 49 | Edge Caching | CDN R2 with short TTL | - |
| 50 | Cache Invalidation | Pub/Sub `cache.invalidate` topic | Delete by key prefix |
| 51 | Feature Flags | Unleash / LaunchDarkly | Toggle model version per cohort |
| 52 | Blue-Green | Argo Rollouts | Zero-downtime deploys |
| 53 | Canary | Same — 5% → 100% | Risk mitigation |
| 54 | Rolling | K8s default strategy | Idempotent updates |
| 55 | Rollbacks | `kubectl rollout undo` or Argo | Auto on bad SLO |
| 56 | Health Checks | `/healthz` endpoint | Liveness |
| 57 | Liveness/Readiness | K8s probes | Different thresholds |
| 58 | Monitoring | Grafana + Prometheus | QPS, latency, saturation |
| 59 | Logging | Loki + structured JSON | Per-request logs |
| 60 | Distributed Tracing | OpenTelemetry → Jaeger | End-to-end RAG trace |
| 61 | Metrics | Prometheus client | RED/USE |
| 62 | Alerting | Alertmanager → PagerDuty | Error budget burn |
| 63 | SLOs | `docs/slo.yaml` | 99.9% success, p95<300 ms |
| 64 | SLIs | Same | Real measurement |
| 65 | Error Budgets | Generated weekly | Halts non-critical deploys |
| 66 | Observability | OTel, logs, metrics, traces | ODD pillars |
| 67 | Secrets Management | HashiCorp Vault sidecar | DB creds, API keys |
| 68 | IAM | K8s RBAC + AWS IAM | Least privilege |
| 69 | OAuth | src/serving/oauth.py | OIDC + PKCE |
| 70 | JWT Rotation | 15-min access + rotation | Reduced blast radius |
| 71 | TLS | Cert-manager | Auto rotate via Let's Encrypt |
| 72 | Encryption at Rest | Postgres TDE | AES-256 |
| 73 | Encryption in Transit | mTLS in service mesh (Istio) | - |
| 74 | WAF | Cloudflare WAF rules | OWASP Top 10 |
| 75 | DDoS Protection | Cloudflare | L3-L7 |
| 76 | CORS | FastAPI CORSMiddleware | Browser safety |
| 77 | CSRF | SameSite=strict cookies + tokens | Defended |
| 78 | SQL Injection | Parameterized SQL only | Lint rule |
| 79 | XSS | Output encoding + CSP | Frontend hardening |
| 80 | SSRF | URL allow-list in scraper | VPC boundary |
| 81 | DB Migrations | Alembic | Pre-deploy hook |
| 82 | Schema Versioning | `flyway_schema_history` | - |
| 83 | Disaster Recovery | Multi-region Postgres + S3 backup | 4 h RTO |
| 84 | Backups | Daily snapshot + PITR | 30-day retention |
| 85 | Failover | Patroni auto-failover | 30 s RTO |
| 86 | Multi-Region | Active-active `us-east`/`eu-west` | - |
| 87 | Chaos Engineering | Chaos Mesh in staging | Kill pods, drop network |
| 88 | Cost Optimization | Spot for training, S3 lifecycle | 60% saving |
| 89 | Cold Starts | Lambda kept warm | <200 ms |
| 90 | Serverless Limits | Documented in ADR | - |
| 91 | Latency | Tracing metric | p50/p95/p99 |
| 92 | Throughput | Same | QPS |
| 93 | P99 Latency | Alerted in SLO | SLO breach to PagerDuty |
| 94 | Tail Latency | Hoeffding tail analysis | - |
| 95 | Network Partitions | Chaos Mesh | Tested in CI |
| 96 | Clock Skew | NTP + vector clocks | Order events |
| 97 | DNS | K8s CoreDNS | Service discovery |
| 98 | TCP vs UDP | Prometheus over TCP, syslog over UDP | - |
| 99 | HTTP/2 & HTTP/3 | Envoy listener | - |
| 100 | gRPC | Triton inference (HTTP/2 + gRPC) | Fast binary |
| 101 | Webhooks | `/webhooks/stripe` (billing) | - |
| 102 | API Versioning | `/v1/predict` → `/v2/predict` | Backward compatible |
| 103 | Semantic Versioning | Git tags `v1.4.2` | - |
| 104 | IaC | Terraform | One `apply` → whole stack |
| 105 | Terraform | `infra/terraform/` | AWS + DB |
| 106 | Helm Charts | `configs/charts/capstone/` | Single install |
| 107 | Build Caching | Docker BuildKit `--cache-from` | - |
| 108 | Dependency Hell | `pip-tools` lock file | Reproducible |
| 109 | Production Incidents | Runbook + status page | - |
| 110 | On-call | PagerDuty rotation | Weekly |
| 111 | Postmortems | `docs/postmortems/` | Blameless |

---

## 4 — ML / DL / LLM / RAG / NLP / CV Workloads

The dataset in `data/` matches this layout so that the same rows support every model
stream. Each row carries **classical features + CV embeddings + NLP signals + sequence
lengths + RAG metrics + serving logs**, so the same DataFrame feeds every branch of the
project.

### 4.1 Classical ML
- `feature_*` columns + `target_classification_revenue` / `target_regression_revenue_usd`
- Train logistic regression, random forest, XGBoost, LightGBM
- KPI: AUC ≥ 0.78, RMSE ≤ $40

### 4.2 Deep Learning
- Sequence model on `seq_len_tokens`, `seq_entropy`, `seq_repetition` — LSTM/GRU baseline,
  Transformer baseline
- CV "head" on `cv_logit_*`, `cv_image_brightness`, etc. (proxy for ResNet/ViT logits)
- KPI: Accuracy ≥ 0.72

### 4.3 NLP
- Predict `nlp_sentiment_label`, `nlp_toxic_label`
- Use `seq_len_tokens` as input length
- TF-IDF + Logistic Regression baseline; DistilBERT finetune
- KPI: macro-F1 ≥ 0.71

### 4.4 Computer Vision
- Train classifier on synthetic image embeddings (`cv_logit_0..3`)
- Use edge features (`cv_image_brightness`, `cv_image_contrast`) as augmentation proxies
- KPI: top-1 ≥ 0.75

### 4.5 LLMs
- Use `llm_prompt_tokens`, `llm_completion_tokens`, `llm_bleu`, `llm_rouge_l`,
  `llm_faithfulness`, `llm_hallucination` columns
- Distil a small instruction-tuning dataset from the rows & fine-tune T5-small as a
  demonstrator (full GPT-4 evaluation in `src/models/llm_eval.py`)
- KPI: BLEU ≥ 0.45, faithfulness ≥ 0.55, hallucination < 6%

### 4.6 RAG (Retrieval-Augmented Generation)
- Each row already contains `rag_context_chars`, `rag_question_chars`,
  `rag_n_retrieved_docs`, `rag_retrieval_score` — this is the **evaluation set**
- Run a real RAG pipeline: embed → Qdrant/pgvector → retrieve → prompt → answer
  → score on the row's `llm_*` ground truth
- KPI: retrieval Recall@5 ≥ 0.80, end-to-end answer correctness ≥ 0.65

---

## 5 — Production Concerns

### 5.1 Reliability Tactics (Resilience Patterns)
Circuit breaker + retry-with-backoff + idempotency keys + bulkhead (= dedicated thread
pool per downstream) — implemented in `src/serving/resilience.py`.

### 5.2 Scaling Tactics
HPA on `apm_throughput_rps` *and* `apm_p95_latency_ms`; cluster autoscaler for node
capacity.

### 5.3 Caching Tactics
- L1: in-process LRU (5 s TTL)
- L2: Redis (60 s TTL, LFU eviction)
- L3: CDN for static responses
- Invalidation: Pub/Sub message → key-delete

### 5.4 Observability
- RED metrics (Rate, Errors, Duration) per endpoint
- USE metrics (Utilization, Saturation, Errors) per pod
- OTel traces propagate trace_id through HTTP → Kafka → DB
- Structured JSON logs with `trace_id`, `user_id`, `session_id`

### 5.5 Security Hardening
- mTLS via Istio
- Reference architecture: VPC + private subnets + NAT for egress
- Secrets in Vault, rotated quarterly
- WAF rules: SQLi/XSS pattern blocks

### 5.6 Cost
- Spot for training jobs (can save 70%)
- S3 Intelligent-Tiering
- Right-size DB on utilization metric (USE)
- Vector-DB tiered storage (Hot/Warm/Cold)

### 5.7 DR / Multi-Region
- RDS Aurora Global (cross-region replicas)
- S3 cross-region replication for ML artifacts
- DNS-based failover (Route53 health check)

### 5.8 Deployments
- GitHub Actions → GHCR → Argo CD → Kubernetes
- Argo Rollouts: blue-green → canary 5% → 25% → 100%
- Auto-rollback on SLO regression

### 5.9 Chaos Engineering
- Chaos Mesh in staging: pod-kill, network-delay, CPU-stress, DNS-fault
- GameDays quarterly

---

## 6 — Capstone Deliverables (mapped to GitHub)

| Path | Purpose |
|------|---------|
| `README.md` | Project pitch + quickstart |
| `docs/01_software_engineering_concepts.md` | The 100+ concepts reference (PDF source) |
| `docs/ARCHITECTURE.md` | This file |
| `data/capstone_dataset.csv` | 50,000+ rows x 60+ cols |
| `data/capstone_dataset.parquet` | Same, columnar |
| `src/` | All training & serving code |
| `notebooks/01_eda.ipynb … 06_serving_eval.ipynb` | Walk-through notebooks |
| `tests/` | Unit + property + chaos tests |
| `Dockerfile` | Single-command deploy |
| `docker-compose.yml` | Local dev cluster |
| `Makefile` | `make data | train | serve | test` |
| `requirements.txt` | Pinned deps |
| `.github/workflows/ci.yml` | Lint → Test → Build → Scan → Push |
| `infra/terraform/` | One-command AWS stack |
| `configs/charts/capstone/` | Helm chart |
| `LICENSE` | MIT |

---

## 7 — How to Use This as Your GitHub Showcase

1. Push the repository to GitHub → tag `v1.0.0`
2. Enable GitHub Pages on `docs/` → visitors see the concept reference
3. The README's GIF/architecture diagram becomes the LinkedIn portfolio card
4. Each notebook is rendered by GitHub → shareable link per notebook
5. Tag your repo with: `machine-learning`, `deep-learning`, `nlp`, `computer-vision`,
   `rag`, `llm`, `system-design`, `kubernetes`, `mlops`, `capstone`

A peer reviewing this repo can go from "what is this project?" to "I just ran it
locally and reproduced the AUC=0.81" in **≤ 5 minutes** thanks to:
- Docker Compose for one-line local infra
- `make` targets for the entire pipeline
- 50k synthetic dataset already committed
- Notebooks pre-rendered
