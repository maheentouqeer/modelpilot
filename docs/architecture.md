# ModelPilot Architecture & Technical Specification

## 1. System Overview

ModelPilot is an autonomous model migration and operations system designed to safely evaluate and migrate AI application workloads from expensive or legacy models to newer, cheaper, or higher-performing alternatives.

### Architectural Diagram

```
                               ┌────────────────────────────────────────────────────────┐
                               │                    Frontend (React 19)                 │
                               │  Vite + TypeScript + Tailwind CSS v4 + Lucide Icons   │
                               │  - Command Center Dashboard                            │
                               │  - Model Intelligence Catalogue                        │
                               │  - Evaluation Lab (Quick & Full Runner)               │
                               │  - Migration Approval & Governance Engine              │
                               │  - PixelForge AI Live Playground                       │
                               │  - Audit Activity Log                                  │
                               └───────────────────────────┬────────────────────────────┘
                                                           │ REST API (JSON)
                                                           ▼
                               ┌────────────────────────────────────────────────────────┐
                               │                 Backend (FastAPI Python)               │
                               │  - Health & Diagnostics (/health, /api/status)         │
                               │  - Application Workload Config (/api/applications)     │
                               │  - Model Catalogue Sync (/api/models/refresh)          │
                               │  - Multi-Agent Evaluation (/api/.../evaluations)       │
                               │  - Governance & 1-Click Rollback (/api/proposals)      │
                               │  - Deterministic Cost Engine & Python Validators       │
                               └───────────┬─────────────────────────────┬──────────────┘
                                           │                             │
                     ┌─────────────────────┴──────────┐   ┌──────────────┴──────────────┐
                     │   Google ADK Multi-Agent Team  │   │        Data Layer           │
                     │  - Supervisor Agent            │   │  - Supabase Postgres        │
                     │  - Watcher Agent (OpenRouter)  │   │    (9 relational tables,    │
                     │  - Evaluator Agent (Gemini)    │   │     RLS, audit history)     │
                     │  - Decision Agent (Python Bar) │   │  - In-Memory Fallback DB    │
                     └────────────────────────────────┘   └─────────────────────────────┘
```

## 2. Multi-Agent Team Dynamics

### A. Supervisor Agent (`app/agents/supervisor.py`)
- Coordinates the evaluation process.
- Coordinates prompt execution across baseline and candidate models.
- Generates structured run summaries and writes execution traces to the activity log.
- Never directly approves a migration or bypasses policy guardrails.

### B. Watcher Agent (`app/agents/watcher.py`)
- Ingests model metadata and pricing from OpenRouter models API.
- Stores historical snapshots (`model_price_snapshots`) with UTC timestamps.
- Flags price drops, price hikes, and new model introductions.
- Flags availability or deprecation status only when verified data is available.

### C. Evaluator Agent (`app/agents/evaluator.py`)
- Feeds test prompts from the target application's test suite to baseline and candidate models.
- Times request latency with millisecond precision and extracts token counts.
- Evaluates outputs using Vertex AI Gemini on a 100-point rubric.
- Executes deterministic Python validators to verify output format (valid JSON, balanced HTML tags, character/word length constraints).

### D. Decision Agent (`app/agents/decision.py`)
- Operates purely via deterministic Python logic (no LLM arithmetic).
- Blocks any candidate that fails the minimum quality threshold (e.g. < 90/100).
- Blocks any candidate that regresses beyond the max allowed tolerance (e.g. > 3 pts).
- Confirms verified positive cost savings before issuing a `MIGRATE` decision.

## 3. Data Integrity & Safety Guarantees
- **No LLM Math**: All prices, savings, regression deltas, and monthly volume extrapolations are computed deterministically.
- **Missing Data Handling**: Unmeasured or missing pricing data is never assumed to be zero; missing data causes migrations to be held pending manual verification.
- **Configuration Isolation**: Migration approvals strictly update the application's pointer in the database.
- **One-Click Instant Rollback**: Reverting a migration restores the previous baseline model configuration immediately with an audit log event.
