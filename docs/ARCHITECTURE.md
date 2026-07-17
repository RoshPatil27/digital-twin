# Architecture

## Data flow

```
┌─────────────┐      log session / note       ┌──────────────┐
│   React SPA │ ─────────────────────────────▶ │   FastAPI    │
│  (Vite)     │ ◀───────────────────────────── │   backend    │
└─────────────┘      JSON over REST + JWT       └──────┬───────┘
                                                        │
                    ┌───────────────────────────────────┼────────────────────────┐
                    │                                    │                        │
              ┌─────▼─────┐                       ┌──────▼──────┐         ┌───────▼──────┐
              │  SQLite /  │                       │  ml_artifacts│         │  chroma_store │
              │  Postgres  │                       │ (joblib model│         │ (per-user     │
              │ (sessions, │                       │  + metrics)  │         │  vector index)│
              │  comm logs,│                       └──────────────┘         └───────────────┘
              │  predictions,
              │  recommendations)
              └────────────┘
```

## Request lifecycle: logging a session

1. `POST /api/sessions` validates the payload (Pydantic) against sane ranges
   (focus 1-10, hours 0-16, etc).
2. The row is written to `work_sessions`.
3. The same event is turned into a natural-language sentence and upserted
   into the user's personal Chroma collection (`user_{id}_history`), so the
   RAG assistant can retrieve it later.
4. Nothing is auto-triggered synchronously beyond that — prediction/model
   retraining and recommendation generation are on-demand, not
   background jobs, to keep the system's behavior transparent and
   debuggable in a portfolio context.

## ML pipeline (Productivity Prediction Engine)

```
seed_data.generate_seed_dataset()   # documented synthetic generative process
        │
        ▼
   (+ real WorkSession rows, once ≥ MIN_REAL_SAMPLES_TO_RETRAIN)
        │
        ▼
 ColumnTransformer (one-hot task_category) → XGBRegressor
        │
        ├─ 5-fold KFold cross-validation → RMSE / MAE / R² (reported, not hidden)
        │
        ▼
 joblib.dump → ml_artifacts/productivity_model.joblib
```

Prediction requests re-load the fitted pipeline, run `shap.TreeExplainer`
against the underlying `XGBRegressor` (after passing the input through the
same `ColumnTransformer`), and return the top 6 features by absolute SHAP
value — this is what powers the "why" panel in the Predictions page.

## Retraining strategy (cold-start handling)

A brand-new account has zero real sessions. Rather than either (a) refusing
to make predictions, or (b) silently pretending a hand-wavy default model is
"personalized," the system:

- Trains on a 400-row synthetic dataset with a documented, believable
  generative process (see `seed_data.py` docstring) so predictions work
  immediately.
- Tags every prediction with `model_version: "bootstrap-only"` until real
  data is used.
- On `/api/predictions/retrain`, once `MIN_REAL_SAMPLES_TO_RETRAIN` (default
  15) real sessions exist, blends real data with a shrinking synthetic
  anchor set and retags as `"real+bootstrap"`.

## RAG assistant

Retrieval-then-generation, scoped per user:

1. `vector_store.query()` embeds the question with a deterministic
   hashing-trick embedder (no external model download required — see
   `vector_store.py` docstring for why) and retrieves the top-k most similar
   entries from that user's Chroma collection only.
2. If `GEMINI_API_KEY` is configured, the retrieved context + question are
   sent to Gemini with a system instruction that restricts it to answering
   from the provided context.
3. If not configured, `assistant.py` falls back to directly surfacing the
   retrieved records — the feature still works end-to-end without any
   external API key, just without generative synthesis.

## Auth

Standard JWT bearer flow: bcrypt-hashed passwords, `python-jose` for token
signing/verification, a `get_current_user` FastAPI dependency injected into
every protected route. Not using Clerk (as the original brief listed) to
avoid a hard external dependency for a personal single-tenant tool — the
`app/auth/` module is small enough to swap out if multi-tenant SaaS auth is
ever actually needed.
