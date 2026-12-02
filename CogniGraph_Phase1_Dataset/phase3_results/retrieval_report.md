# CogniGraph Phase 3 — Retrieval Evaluation Report

- Run date (UTC): 2026-11-27T07:40:47.779045+00:00
- Dataset: CogniGraph Non-AI Cross-Domain RAG Evaluation Dataset v1.0
- Course: Universal Study (ID 1)
- Questions: 50
- Top-k: 5
- Embedding model: BAAI/bge-m3
- Relevance threshold: 0.550

## Document-level baseline

These metrics count any retrieved chunk from the expected PDF as relevant. They are coarse document-level scores, not proof that the exact passage was retrieved.

| Metric | Score |
|---|---:|
| Hit Rate@5 | 1.0000 |
| Precision@5 | 0.9680 |
| MRR | 1.0000 |

## Page-level baseline (verify page offsets before publishing)

| Metric | Score |
|---|---:|
| Hit Rate@5 | 0.0600 |
| Precision@5 | 0.0160 |
| Recall@5 | 0.0408 |
| MRR | 0.0300 |
| Production-context Hit Rate@5 | 0.0600 |

**Important:** The answer key uses printed page numbers; Chroma stores 1-based PDF page indexes. This run used offsets: {'IPCC_AR6_SPM_2023': 0, 'WHO_WHS_2024': 0, 'WORLD_BANK_WDR_2024': 0}. Confirm the mapping for every source before reporting page-level values publicly.

## Method

Each blind question was embedded with the configured local embedding model and submitted to the existing course-specific Chroma collection. The top-5 nearest chunks were saved before the production relevance-threshold filter. The report also records which results would survive the existing threshold/fallback logic.

No LLM generation or hosted API request was made in this retrieval-only phase.

## Files

- `retrieval_results.csv`: one row per retrieved chunk, including source, page, similarity and chunk text.
- `per_question_metrics.csv`: one row per question.
- `retrieval_results.json`: complete machine-readable retrieval output.
- `retrieval_metrics.json`: machine-readable aggregate scores and limitations.

## Limitations

- Page-level scores depend on correct PDF-to-printed-page offsets.
- Matching a cited page is a practical relevance proxy. A human review of borderline chunks is still recommended.
- Raw top-k scores and production-filtered context are reported separately.
