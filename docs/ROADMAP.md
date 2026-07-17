# Roadmap: what Phase 2 would add

Phase 1 (this repo) intentionally does not attempt the full original brief.
Here's what a Phase 2 would responsibly add, and why each is deferred:

## Personal Knowledge Graph + GraphQL
Skills, projects, goals, and their relationships, queryable via GraphQL.
Deferred because it needs real graph-worthy data (multiple related entities)
that a single `WorkSession` log doesn't yet provide — better to introduce
once there's a `Project` and `Skill` entity model to actually connect.

## Behavioral clustering (K-Means / DBSCAN)
Clustering session "types" is only meaningful with enough real sessions to
cluster — running it on synthetic bootstrap data would produce clusters that
say nothing true about the actual user. Add once a user has ~50+ real logs.

## Transformer-based communication analysis
Swap `communication_analyzer.analyze()` for a real DistilBERT/RoBERTa
sentiment + style model once deployed somewhere with Hugging Face hub
access. The function signature is already compatible — see the
`analyze_with_transformer` stub.

## Higher-quality semantic embeddings
Swap `HashingEmbeddingFunction` for `SentenceTransformerEmbeddingFunction`
in `app/rag/vector_store.py` in an environment with HF hub access — retrieval
quality over paraphrased questions will improve meaningfully.

## Docker + CI/CD
A `Dockerfile` per service + `docker-compose.yml`, GitHub Actions running
`pytest` + the frontend build on push. Straightforward to add once the
feature set stabilizes — added now it would just churn as endpoints change.

## Burnout risk / workload forecasting (LSTM/GRU)
Needs weeks of continuous real time-series data per user to be meaningfully
different from the tabular XGBoost model already in place. Worth doing once
there's an actual longitudinal dataset from real usage.

## Multi-channel auto-ingestion (calendar, email, app usage)
This is the biggest single addition and the biggest scope/privacy tradeoff —
deliberately out of Phase 1 so the whole system stays auditable: everything
the model knows is something the user explicitly typed in.
