# Personal Digital Twin

An AI system that learns your own work habits from sessions you log yourself,
predicts productivity for planned work, explains every prediction, analyzes
your writing style, and answers questions about your own history — grounded
only in what you've actually logged.

This is **Phase 1** of a larger brief (see [`docs/ROADMAP.md`](docs/ROADMAP.md)
for what a Phase 2 — knowledge graph, clustering, Docker/CI-CD — would add).
Phase 1 was scoped deliberately: one rigorously-evaluated ML model instead of
six shallow ones, no invented data sources, no unused tech for its own sake.

## What it actually does

| Feature | How |
|---|---|
| **Productivity prediction** | XGBoost regressor, 5-fold cross-validated, trained on a documented synthetic bootstrap dataset that gets progressively replaced by your real logged sessions |
| **Explainability** | SHAP `TreeExplainer` on every prediction — you see exactly which factors pushed the score up or down, and by how much |
| **Communication analysis** | Sentiment (VADER) + rule-based formality/style scoring + keyword extraction on text you paste in; aggregates into a personal "communication style" profile over time |
| **Recommendations** | Content-based (not collaborative — there's no cohort of other users to collaborate across), built from statistically-supported patterns in *your own* history, each with a stated reason |
| **RAG assistant** | Retrieves your own logged sessions/notes from a personal vector store and answers questions grounded in that context; runs in a fully offline template mode if no `GEMINI_API_KEY` is set |
| **Digital Twin profile** | Aggregated dashboard: preferred work type, average focus, completion rate, productivity trend, and a 24-hour "Daily Rhythm" chart |

## Why manual logging, not auto-tracked data

There's no calendar/task-tracker integration here on purpose — wiring one up
convincingly would mean simulating a fake data source, which defeats the
point of a "digital twin" that's actually yours. You log a session in under
a minute through the app; the model is honest about running on synthetic
bootstrap data until you've logged enough real ones (15+, configurable) to
retrain on.

## Stack

- **Backend**: FastAPI, SQLAlchemy (SQLite by default), XGBoost, scikit-learn, SHAP, VADER, ChromaDB
- **Frontend**: React (Vite), react-router, recharts, a hand-built SVG "Daily Rhythm" ring
- **Auth**: JWT (python-jose) + bcrypt password hashing

## Running it locally

### Backend
```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env   # edit JWT_SECRET at minimum
uvicorn app.main:app --reload --port 8000
```
API docs at `http://localhost:8000/docs` (FastAPI's built-in Swagger UI).

### Frontend
```bash
cd frontend
npm install
copy .env.example .env   # points at the backend above by default
npm run dev
```
Open `http://localhost:5173`.

## Project structure

```
backend/
  app/
    auth/            JWT auth, password hashing
    models/           SQLAlchemy ORM + Pydantic schemas
    ml/               productivity model, communication analyzer, recommender
    rag/              vector store + assistant
    routers/          FastAPI route modules
    main.py           app entrypoint
frontend/
  src/
    api/              axios client
    context/          auth context
    components/        Layout, DailyRhythmRing, StatCard
    pages/            Dashboard, LogSession, Predictions, Communication,
                       Recommendations, Assistant, Login/Register
docs/
  ARCHITECTURE.md
  ROADMAP.md
```

## A note on the model choices vs. the original brief

The original brief listed BERT/RoBERTa/DistilBERT for communication analysis
and a sentence-transformer for the vector store. Both require downloading
weights from the Hugging Face hub at runtime. This build doesn't assume that
network access is guaranteed, so it ships with dependency-free defaults
(VADER + rule-based style scoring; a deterministic hashing-based embedding
function) and documents exactly where to swap in the transformer-based
version — see the docstrings in `app/ml/communication_analyzer.py` and
`app/rag/vector_store.py`.
