# `scripts/` — operational helpers

| Script                | Purpose |
|-----------------------|---------|
| `generate_dataset.py` | Deterministic synthetic 50k+ row dataset |
| `gen_concepts_pdf.py` | Render the concept reference to PDF |
| `benchmark.py`        | End-to-end KPI benchmark → `data/artifacts/*.json` |
| `chaos.py`            | Inject latency/errors to validate resilience |

## Benchmark targets

| Branch | Stream | Metric | Target |
|--------|--------|--------|--------|
| classical | classification | ROC-AUC | ≥ 0.78 |
| classical | regression | RMSE | ≤ $40 |
| classical | anomaly | F1 | ≥ 0.70 |
| dl | sequence | Acc | ≥ 0.72 |
| cv | embeddings | top-1 | ≥ 0.75 |
| nlp | sentiment | F1-macro | ≥ 0.71 |
| rag | retrieval@5 | Recall | ≥ 0.80 |
| llm | faithfulness | score | ≥ 0.55 |
| llm | hallucination | 1-rate | ≥ 0.94 |
| apm | p95 latency | ms | ≤ 300 |
| apm | availability | % | ≥ 99.9 |
