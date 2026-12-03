# ModelPilot 🚀
### Autonomous AI Model Migration & Operations Platform
**DevFest Pakistan 2026 — Agents of Change Buildathon**

> *"Routers choose a model for the next request. ModelPilot proves when your entire AI application can safely move to a better model — and manages that migration."*

---

## 🌟 Overview & Product Boundary

AI-native applications frequently face model deprecations, new releases, and steep pricing differences across providers. Manually discovering models, writing ad-hoc evaluation scripts, parsing tokens, and modifying production configurations is error-prone, subjective, and slow.

**ModelPilot** automates this entire lifecycle using a **Google ADK multi-agent workflow** with Vertex AI Gemini and OpenRouter.

### Core Value Proposition
1. **Automated Discovery**: Tracks candidate models, published context windows, and real-time token pricing snapshots.
2. **Standardized Replay**: Evaluates production prompt suites side-by-side on baseline and candidate models.
3. **Deterministic Governance**: Replaces fragile LLM math with strict Python cost formulas and quality regression tolerances.
4. **Human-in-the-Loop Safe Migration**: Proposes migrations backed by empirical evidence; upon human approval, updates the application's active model in the database with **1-click rollback**.

> **Product Boundary**: ModelPilot manages the active model configuration of connected AI applications in its database (demonstrated live with **PixelForge AI**, an AI Website Builder demo app). It does not alter unrelated third-party production source code or external cloud infrastructure.

---

## 🏗️ Architecture: Supervisor & Three Workers

ModelPilot implements a four-agent architecture powered by **Google ADK (`google-adk`)** and **Vertex AI Gemini**:

```
                  ┌──────────────────────────────────────────────┐
                  │          Google ADK Supervisor Agent         │
                  │  Coordinates workflow, manages state, emits  │
                  │  run summaries, logs audit trail to database │
                  └──────┬──────────────────┬──────────────────┬─┘
                         │                  │                  │
                         ▼                  ▼                  ▼
              ┌──────────────────┐ ┌──────────────────┐ ┌──────────────────┐
              │  Watcher Agent   │ │ Evaluator Agent  │ │  Decision Agent  │
              │  OpenRouter sync │ │ Gemini 100-pt    │ │ Deterministic    │
              │  Price snapshots │ │ Rubric + Python  │ │ Python Policy    │
              │  Change tracking │ │ Validators       │ │ & Cost Engine    │
              └──────────────────┘ └──────────────────┘ └──────────────────┘
```

1. **Supervisor Agent (`google-adk` + Vertex AI Gemini)**: Orchestrates evaluation runs, delegates tasks, monitors worker completion, records run summaries, and writes immutable audit logs.
2. **Watcher Agent**: Pulls live model metadata from OpenRouter API, stores timestamped snapshots, and detects pricing shifts.
3. **Evaluator Agent**: Replays saved prompts against baseline and candidate models, measures latency, captures token counts, and grades responses across a 100-point 5-criteria rubric using Gemini with Python deterministic validators.
4. **Decision Agent**: Enforces strict mathematical policy checks (quality threshold $\ge 90$, regression tolerance $\le 3$ pts, verified non-zero cost savings). Never uses LLM arithmetic for decisions or costs.

---

## 💻 Tech Stack

- **Frontend**: React 19, TypeScript, Vite, Tailwind CSS v4, Lucide React, React Router v7.
- **Backend**: Python 3.12, FastAPI, Pydantic v2, Uvicorn, HTTPX.
- **AI / Multi-Agent**: Google ADK (`google-adk` v2.15), Google GenAI SDK (`google-genai` v2.34), Vertex AI Gemini.
- **Model Ingestion & Inference**: OpenRouter API.
- **Database**: Supabase Postgres (with full SQL schema at `supabase/schema.sql`) and a zero-dependency in-memory database fallback (`app/database/client.py`) for offline/local evaluation.

---

## 🚀 Quickstart & Local Setup

### Prerequisites
- Node.js 18+ and npm
- Python 3.10+
- Linux / macOS / WSL

### 1. Clone & Set Up Backend

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Configure your `.env` (optional for demo mode):
```ini
OPENROUTER_API_KEY=your_key_here
GOOGLE_GENAI_USE_VERTEXAI=true
GOOGLE_CLOUD_PROJECT=your_project_id
GOOGLE_CLOUD_LOCATION=us-central1
```

Start the backend:
```bash
uvicorn app.main:app --reload --port 8000
```
API Documentation will be live at `http://localhost:8000/docs`.

### 2. Set Up Frontend

```bash
cd ../frontend
npm install
cp .env.example .env
npm run dev
```
Open `http://localhost:5173` in your browser.

---

## 🧪 Running Automated Tests

Run the full pytest suite (21 unit and integration tests):
```bash
cd backend
PYTHONPATH=. ./venv/bin/pytest tests
```

To run the complete 12-stage end-to-end ASGI demo workflow:
```bash
PYTHONPATH=. ./venv/bin/python verify_workflow.py
```

---

## 📋 The 100-Point Evaluation Rubric

Every candidate model output is graded across five deterministic 20-point categories:
1. **Task Correctness (0 - 20)**: Does the model accurately solve the core problem?
2. **Instruction Following (0 - 20)**: Adherence to constraints, negative constraints, and formatting rules.
3. **Completeness (0 - 20)**: Are all required sections and parameters present?
4. **Format & Code Validity (0 - 20)**: Valid syntax (JSON, HTML tags, function signatures) checked with Python AST/regex.
5. **Real-world Usefulness (0 - 20)**: Production readiness and domain tone.

---

## 🛡️ Production Deployment

- **Backend (Google Cloud Run)**: See instructions in [GOOGLE_CLOUD_USAGE.md](GOOGLE_CLOUD_USAGE.md).
- **Frontend (Vercel)**: Connect Git repository, set root directory to `frontend`, and configure `VITE_API_BASE_URL`.
- **Database (Supabase)**: Run `supabase/schema.sql` in the Supabase SQL Editor and supply connection strings in Cloud Run environment variables.

---

## 👥 DevFest Pakistan 2026 Submission

- **Track**: Agents of Change (Autonomous AI Multi-Agent Workflows)
- **Author**: Solo Student Developer
- **Target Deadline**: 4 December 2026, 11:59 PM PST
