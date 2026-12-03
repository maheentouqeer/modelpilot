# ModelPilot Deployment Guide

## 1. Frontend Deployment (Vercel)

The frontend is a lightweight Vite + React + TypeScript single-page application built for modern CDN edge hosting.

### Deploy Steps
1. Push your repository to GitHub or GitLab.
2. Import the repository in [Vercel](https://vercel.com).
3. Set the **Root Directory** to `frontend`.
4. Configure Build & Development Settings:
   - **Framework Preset**: Vite
   - **Build Command**: `npm run build`
   - **Output Directory**: `dist`
5. Configure Environment Variables:
   - `VITE_API_BASE_URL`: URL of your deployed Cloud Run backend (e.g. `https://modelpilot-backend-xxx-uc.a.run.app`).
6. Click **Deploy**.

---

## 2. Backend Deployment (Google Cloud Run)

The backend is built with FastAPI and runs on Google Cloud Run with automatic scaling, concurrency management, and Cloud Logging.

### Deploy Steps using Google Cloud CLI
```bash
# 1. Authenticate with Google Cloud
gcloud auth login
gcloud config set project YOUR_PROJECT_ID

# 2. Deploy directly from backend source code
cd backend
gcloud run deploy modelpilot-backend \
  --source . \
  --region us-central1 \
  --allow-unauthenticated \
  --min-instances 0 \
  --max-instances 5 \
  --memory 1Gi \
  --set-env-vars="GOOGLE_GENAI_USE_VERTEXAI=true,GOOGLE_CLOUD_PROJECT=YOUR_PROJECT_ID,GOOGLE_CLOUD_LOCATION=us-central1,OPENROUTER_API_KEY=YOUR_OPENROUTER_KEY,SUPABASE_URL=YOUR_SUPABASE_URL,SUPABASE_SERVICE_ROLE_KEY=YOUR_SUPABASE_KEY"
```

---

## 3. Database Setup (Supabase Postgres)

1. Create a project at [supabase.com](https://supabase.com).
2. Open the **SQL Editor** in the Supabase Dashboard.
3. Open `supabase/schema.sql` from this repository, paste its contents into the editor, and click **Run**.
4. All 9 tables, indexes, and Row Level Security policies will be provisioned.
5. Copy your Project URL and `service_role` secret into Cloud Run environment variables (`SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY`).
