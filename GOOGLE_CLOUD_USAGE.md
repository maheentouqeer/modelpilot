# Google Cloud Architecture & Vertex AI Usage Guide
## ModelPilot — DevFest Pakistan 2026 Submission

This document details how ModelPilot leverages Google Cloud services, specifically **Google Vertex AI Gemini**, **Google Cloud Run**, and the **Google ADK (`google-adk`)**.

---

## 1. Google Cloud Services Used

| Service | Role in ModelPilot | Configuration Key |
| :--- | :--- | :--- |
| **Google Vertex AI** | Powers the Supervisor Agent and Evaluator Judge agent via Gemini (`gemini-2.5-flash` or `gemini-1.5-pro`) | `GOOGLE_GENAI_USE_VERTEXAI=true`, `GOOGLE_CLOUD_PROJECT`, `GOOGLE_CLOUD_LOCATION` |
| **Google Cloud Run** | Fully managed container runtime hosting the FastAPI backend | Cloud Run Service: `modelpilot-backend` |
| **Google Cloud Logging** | Centralized audit trail and diagnostic logs for agent decisions | Standard Cloud Run logging integration |
| **Google ADK (`google-adk`)** | Multi-agent coordination framework defining Supervisor and worker agent interactions | Built-in Python package |

---

## 2. Vertex AI Gemini Integration Details

ModelPilot utilizes the modern **Google GenAI SDK (`google-genai` v2.34)** with Google Vertex AI authentication:

- **SDK Package**: `google-genai>=2.34.0`
- **Agent Coordinator**: `google-adk>=2.15.1`
- **Target Models**:
  - `gemini-2.5-flash` (Fast, highly cost-effective evaluation judge)
  - `gemini-1.5-pro` (Deep architectural reasoning for supervisor summaries)

### Zero-Friction Fallback (Rule 24 Compliant)
If Vertex AI credentials or project IDs are not yet supplied in the environment, ModelPilot gracefully switches to a **deterministic simulated evaluation judge** and explicitly labels all responses with `DEMO` badges in both the API payloads and the frontend UI. It **never pretends an unconfigured real API succeeded**.

---

## 3. Google Cloud Run Deployment Guide

### A. Prerequisites
1. A Google Cloud project with billing enabled.
2. Enable Vertex AI and Cloud Run APIs:
   ```bash
   gcloud services enable run.googleapis.com aiplatform.googleapis.com
   ```

### B. Deploying Backend via Google Cloud Buildpacks (No local Docker needed)
```bash
cd backend
gcloud run deploy modelpilot-backend \
  --source . \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars="GOOGLE_GENAI_USE_VERTEXAI=true,GOOGLE_CLOUD_PROJECT=YOUR_PROJECT_ID,GOOGLE_CLOUD_LOCATION=us-central1,OPENROUTER_API_KEY=YOUR_KEY"
```

### C. IAM Permissions Required
Ensure the Cloud Run Service Account has the following role:
- **Vertex AI User** (`roles/aiplatform.user`): Allows invocation of Gemini models.

---

## 4. Cost & Credit Optimization
- Evaluator runs batch prompts using `gemini-2.5-flash`, which offers industry-leading low input/output token pricing on Vertex AI.
- Test suites default to a **Quick Run (3 prompts)** for demo/development purposes to conserve quota and minimize execution latency.
- Full evaluation runs (30 prompts) can be triggered on demand.
