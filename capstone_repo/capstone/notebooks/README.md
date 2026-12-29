# `notebooks/`

Run with:
```bash
jupyter lab notebooks/
```

| Notebook                          | Stream                  |
|-----------------------------------|-------------------------|
| `01_eda.ipynb`                    | Exploratory analysis    |
| `02_classical_ml.ipynb`           | Classification + Regression |
| `03_dl_sequence.ipynb`            | LSTM/GRU baseline       |
| `04_nlp_transformer.ipynb`        | DistilBERT sentiment    |
| `05_cv_embeddings.ipynb`          | ResNet/ViT proxy        |
| `06_llm_rag.ipynb`                | RAG end-to-end eval     |
| `07_serving_observability.ipynb`  | p95/p99 latency, SLO burn |
| `08_capstone_kpis.ipynb`          | Final dashboard         |

Each notebook reads `data/capstone_dataset.csv` (or `.parquet`) and produces
metrics + plots that map to KPIs in `README.md`.
