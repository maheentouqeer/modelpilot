import { Application, Model, TestPrompt, EvaluationRun, EvaluationResultDetail, MigrationProposal, ActivityLog, ChatResponse } from '../types';

const LIVE_BACKEND_URL = 'https://modelpilot-backend-23747347333.us-central1.run.app';
const rawApiBase = import.meta.env.VITE_API_BASE_URL;
const API_BASE = (!rawApiBase || rawApiBase.includes('13176392422') || (rawApiBase.includes('localhost') && import.meta.env.PROD) || (rawApiBase.includes('127.0.0.1') && import.meta.env.PROD))
  ? LIVE_BACKEND_URL
  : rawApiBase;

async function fetchJson<T>(endpoint: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${endpoint}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...options?.headers,
    },
  });
  if (!res.ok) {
    let errMessage = `Error ${res.status}: ${res.statusText}`;
    try {
      const errObj = await res.json();
      if (errObj.detail) errMessage = errObj.detail;
    } catch {}
    throw new Error(errMessage);
  }
  return res.json();
}

export const api = {
  // Status
  getStatus: () => fetchJson<{ backend: string; live_mode_available: boolean; gemini_vertex_available: boolean; database: string }>('/api/status'),

  // Applications
  getApplications: () => fetchJson<Application[]>('/api/applications'),
  getApplication: (id: string) => fetchJson<Application>(`/api/applications/${id}`),
  updateApplication: (id: string, data: Partial<Application>) =>
    fetchJson<Application>(`/api/applications/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(data),
    }),

  // Models
  getModels: () => fetchJson<Model[]>('/api/models'),
  refreshModels: (appId?: string) =>
    fetchJson<{ status: string; is_live: boolean; new_models: number; price_changes: number; total_updated: number }>(
      `/api/models/refresh${appId ? `?application_id=${appId}` : ''}`,
      { method: 'POST' }
    ),
  getModelHistory: (id: string) => fetchJson<any[]>(`/api/models/${id}/history`),

  // Prompts
  getPrompts: (appId: string) => fetchJson<TestPrompt[]>(`/api/applications/${appId}/prompts`),

  // Evaluation
  startEvaluation: (appId: string, candidateModelIds: string[], runMode: string = 'quick') =>
    fetchJson<{ run_id: string; status: string; proposals: MigrationProposal[] }>(
      `/api/applications/${appId}/evaluations`,
      {
        method: 'POST',
        body: JSON.stringify({
          candidate_model_ids: candidateModelIds,
          run_mode: runMode,
        }),
      }
    ),
  getEvaluationRun: (runId: string) => fetchJson<EvaluationRun>(`/api/evaluations/${runId}`),
  getEvaluationResults: (runId: string) => fetchJson<EvaluationResultDetail[]>(`/api/evaluations/${runId}/results`),
  getApplicationEvaluations: (appId: string) => fetchJson<EvaluationRun[]>(`/api/applications/${appId}/evaluations`),

  // Migration Proposals & Rollback
  getProposals: (appId: string) => fetchJson<MigrationProposal[]>(`/api/applications/${appId}/proposals`),
  approveProposal: (proposalId: string) =>
    fetchJson<{ status: string; message: string; active_model_id: string }>(`/api/proposals/${proposalId}/approve`, {
      method: 'POST',
    }),
  rejectProposal: (proposalId: string) =>
    fetchJson<{ status: string; message: string }>(`/api/proposals/${proposalId}/reject`, {
      method: 'POST',
    }),
  rollback: (appId: string) =>
    fetchJson<{ status: string; message: string; active_model_id: string }>(`/api/applications/${appId}/rollback`, {
      method: 'POST',
    }),

  // Activity Log
  getActivity: (appId: string) => fetchJson<ActivityLog[]>(`/api/applications/${appId}/activity`),

  // Playground Chat
  sendPlaygroundChat: (appId: string, prompt: string, modelId?: string) =>
    fetchJson<ChatResponse>(`/api/applications/${appId}/chat`, {
      method: 'POST',
      body: JSON.stringify({ prompt, model_id: modelId }),
    }),
};
