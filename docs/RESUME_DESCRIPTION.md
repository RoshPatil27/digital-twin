# Resume-ready description

**Personal Digital Twin — AI-powered productivity & habits modeling system**
*Python (FastAPI), React, XGBoost, SHAP, ChromaDB*

- Designed and built a full-stack system that models a user's own work
  habits from self-logged sessions, predicting productivity with an
  XGBoost regressor validated via 5-fold cross-validation (R² ≈ 0.68,
  RMSE ≈ 6.9 on held-out folds).
- Implemented per-prediction explainability using SHAP `TreeExplainer`,
  surfacing the top contributing factors (focus level, interruptions, time
  of day, task type) for every model output.
- Built a cold-start strategy that bootstraps the model on a documented
  synthetic dataset and progressively blends in real user data as it
  accumulates, tagging predictions with the data source used.
- Built a retrieval-augmented personal assistant (ChromaDB + Gemini) that
  answers questions strictly from a user's own logged history, with a
  fully functional offline fallback mode requiring no external API key.
- Implemented an NLP communication-style analyzer (sentiment + rule-based
  formality/style scoring) that aggregates repeated entries into a
  longitudinal writing-style profile.
- Designed a content-based recommendation engine that surfaces
  statistically-supported patterns from a user's own history rather than
  collaborative filtering, appropriate for a single-tenant, single-user
  context.
- Shipped a JWT-authenticated FastAPI backend (SQLAlchemy/SQLite) and a
  React (Vite) frontend with a custom SVG data visualization ("Daily
  Rhythm" 24-hour productivity ring).

**One-line version:** Built an AI system that predicts and explains a
user's own productivity from self-logged data, using a cross-validated
XGBoost model with SHAP explainability, a RAG-based personal assistant,
and NLP-based communication style analysis.
