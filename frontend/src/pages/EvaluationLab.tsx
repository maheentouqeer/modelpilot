import React, { useState, useEffect } from 'react';
import { useOutletContext, useNavigate } from 'react-router-dom';
import {
  FlaskConical,
  Play,
  CheckCircle,
  Clock,
  DollarSign,
  AlertCircle,
  HelpCircle,
  Layers,
  ChevronRight,
  ChevronDown,
} from 'lucide-react';
import { api } from '../services/api';
import { Application, Model, EvaluationRun, EvaluationResultDetail } from '../types';

export const EvaluationLab: React.FC = () => {
  const { app } = useOutletContext<{ app: Application | null }>();
  const navigate = useNavigate();

  const [models, setModels] = useState<Model[]>([]);
  const [selectedCandidates, setSelectedCandidates] = useState<string[]>([]);
  const [runMode, setRunMode] = useState<'quick' | 'full'>('quick');
  const [evaluating, setEvaluating] = useState(false);
  const [latestRun, setLatestRun] = useState<EvaluationRun | null>(null);
  const [results, setResults] = useState<EvaluationResultDetail[]>([]);
  const [expandedPromptId, setExpandedPromptId] = useState<string | null>(null);

  useEffect(() => {
    loadModelsAndRuns();
  }, [app?.id]);

  const loadModelsAndRuns = async () => {
    try {
      const mList = await api.getModels();
      setModels(mList);

      // Select default candidate if none selected
      if (app?.baseline_model_id) {
        const others = mList.filter((m) => m.id !== app.baseline_model_id);
        if (others.length > 0 && selectedCandidates.length === 0) {
          setSelectedCandidates([others[0].id]);
        }
      }

      if (app?.id) {
        const runs = await api.getApplicationEvaluations(app.id);
        if (runs.length > 0) {
          setLatestRun(runs[0]);
          const resDetails = await api.getEvaluationResults(runs[0].id);
          setResults(resDetails);
        }
      }
    } catch (e) {
      console.error(e);
    }
  };

  const toggleCandidate = (id: string) => {
    if (selectedCandidates.includes(id)) {
      setSelectedCandidates(selectedCandidates.filter((c) => c !== id));
    } else {
      if (selectedCandidates.length >= 2) {
        alert('Maximum 2 candidate models can be tested simultaneously in MVP.');
        return;
      }
      setSelectedCandidates([...selectedCandidates, id]);
    }
  };

  const handleStartEvaluation = async () => {
    if (!app?.id) return;
    if (selectedCandidates.length === 0) {
      alert('Please select at least 1 candidate model.');
      return;
    }

    try {
      setEvaluating(true);
      const evalRes = await api.startEvaluation(app.id, selectedCandidates, runMode);
      // Fetch latest run & results
      const run = await api.getEvaluationRun(evalRes.run_id);
      setLatestRun(run);
      const resDetails = await api.getEvaluationResults(evalRes.run_id);
      setResults(resDetails);
    } catch (e: any) {
      alert(`Evaluation failed: ${e.message}`);
    } finally {
      setEvaluating(false);
    }
  };

  // Group results by prompt
  const groupedResults: Record<string, EvaluationResultDetail[]> = {};
  results.forEach((r) => {
    if (!groupedResults[r.prompt_id]) {
      groupedResults[r.prompt_id] = [];
    }
    groupedResults[r.prompt_id].push(r);
  });

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      {/* Header */}
      <div>
        <div className="flex items-center gap-2 mb-1">
          <span className="px-2.5 py-0.5 rounded-full text-xs font-bold uppercase tracking-wider bg-indigo-500/20 text-indigo-300 border border-indigo-500/30">
            Supervisor & Evaluator Agents
          </span>
          <span className="text-xs text-slate-400">Deterministic Replay & Multi-Metric Scoring</span>
        </div>
        <h2 className="text-2xl font-bold tracking-tight text-white">Evaluation Lab</h2>
        <p className="text-xs text-slate-400 mt-1">
          Replays the application's actual workload on the baseline and candidate models side-by-side. Scores correctness, instruction following, format validity, completeness, and usefulness.
        </p>
      </div>

      {/* Configuration & Trigger Box */}
      <div className="bg-slate-900/60 border border-slate-800 rounded-2xl p-6 shadow-xl space-y-5">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {/* Baseline Display */}
          <div>
            <label className="text-xs font-semibold text-slate-400 block mb-2">Baseline Model</label>
            <div className="p-3.5 rounded-xl bg-slate-800/40 border border-slate-700/60">
              <div className="font-bold text-sm text-white">{app?.baseline_model_name || 'Loading...'}</div>
              <div className="text-xs text-cyan-400 mt-0.5">Application Default Reference</div>
            </div>
          </div>

          {/* Candidate Selection */}
          <div className="md:col-span-2">
            <label className="text-xs font-semibold text-slate-400 block mb-2">
              Select Candidate Models (Up to 2)
            </label>
            <div className="flex flex-wrap gap-2">
              {models
                .filter((m) => m.id !== app?.baseline_model_id)
                .map((m) => {
                  const isSelected = selectedCandidates.includes(m.id);
                  return (
                    <button
                      key={m.id}
                      onClick={() => toggleCandidate(m.id)}
                      className={`px-3 py-2 rounded-xl text-xs font-medium border transition-all cursor-pointer flex items-center gap-2 ${
                        isSelected
                          ? 'bg-indigo-600/20 border-indigo-500 text-indigo-300 font-bold shadow-md shadow-indigo-500/10'
                          : 'bg-slate-800/30 border-slate-700/60 text-slate-400 hover:text-slate-200 hover:bg-slate-800'
                      }`}
                    >
                      <span>{m.display_name}</span>
                      {m.input_price_per_million !== undefined && (
                        <span className="text-[10px] text-emerald-400">
                          ${m.input_price_per_million.toFixed(2)}/M
                        </span>
                      )}
                    </button>
                  );
                })}
            </div>
          </div>
        </div>

        {/* Evaluation Controls */}
        <div className="pt-4 border-t border-slate-800 flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="flex items-center gap-4">
            <span className="text-xs text-slate-400 font-medium">Evaluation Mode:</span>
            <div className="flex items-center gap-2 bg-slate-950 p-1 rounded-xl border border-slate-800">
              <button
                onClick={() => setRunMode('quick')}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-all cursor-pointer ${
                  runMode === 'quick' ? 'bg-indigo-600 text-white shadow-sm' : 'text-slate-400 hover:text-slate-200'
                }`}
              >
                Quick Eval (3 Prompts)
              </button>
              <button
                onClick={() => setRunMode('full')}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-all cursor-pointer ${
                  runMode === 'full' ? 'bg-indigo-600 text-white shadow-sm' : 'text-slate-400 hover:text-slate-200'
                }`}
              >
                Full Eval (30 Prompts)
              </button>
            </div>
          </div>

          <button
            disabled={evaluating}
            onClick={handleStartEvaluation}
            className="inline-flex items-center justify-center gap-2 px-6 py-2.5 rounded-xl bg-gradient-to-r from-indigo-500 to-cyan-500 text-white font-bold text-sm shadow-lg shadow-indigo-500/25 hover:from-indigo-600 hover:to-cyan-600 transition-all cursor-pointer"
          >
            <Play className={`w-4 h-4 ${evaluating ? 'animate-pulse' : ''}`} />
            {evaluating ? 'Supervisor Running Replay & Judgment...' : 'Run Evaluation'}
          </button>
        </div>
      </div>

      {/* Latest Run Results */}
      {latestRun && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-lg font-bold text-white flex items-center gap-2">
              <CheckCircle className="w-5 h-5 text-emerald-400" />
              Latest Run Results ({latestRun.run_mode.toUpperCase()} - {latestRun.prompt_count} Prompts)
            </h3>
            <button
              onClick={() => navigate('/proposals')}
              className="text-xs text-cyan-400 hover:underline cursor-pointer"
            >
              Review Migration Proposal &rarr;
            </button>
          </div>

          {/* Prompt Comparison List */}
          <div className="space-y-3">
            {Object.entries(groupedResults).map(([promptId, promptResults]) => {
              const pTitle = promptResults[0]?.prompt_title || 'Test Prompt';
              const pCategory = promptResults[0]?.prompt_category || 'General';
              const isExpanded = expandedPromptId === promptId;

              return (
                <div key={promptId} className="bg-slate-900/40 border border-slate-800 rounded-xl overflow-hidden">
                  <div
                    onClick={() => setExpandedPromptId(isExpanded ? null : promptId)}
                    className="p-4 flex items-center justify-between cursor-pointer hover:bg-slate-800/30 transition-colors"
                  >
                    <div className="flex items-center gap-3">
                      <span className="px-2.5 py-0.5 rounded text-[10px] font-semibold bg-slate-800 text-slate-300 border border-slate-700">
                        {pCategory}
                      </span>
                      <span className="text-sm font-semibold text-white">{pTitle}</span>
                    </div>

                    <div className="flex items-center gap-4">
                      <div className="flex items-center gap-2">
                        {promptResults.map((pr) => (
                          <div
                            key={pr.id}
                            className="px-2.5 py-1 rounded-lg bg-slate-950 border border-slate-800 text-xs flex items-center gap-1.5"
                          >
                            <span className="text-slate-400 truncate max-w-[100px]">{pr.model_name}:</span>
                            <span
                              className={`font-bold ${
                                (pr.quality_score || 0) >= 90 ? 'text-emerald-400' : 'text-amber-400'
                              }`}
                            >
                              {pr.quality_score}/100
                            </span>
                          </div>
                        ))}
                      </div>
                      {isExpanded ? (
                        <ChevronDown className="w-4 h-4 text-slate-400" />
                      ) : (
                        <ChevronRight className="w-4 h-4 text-slate-400" />
                      )}
                    </div>
                  </div>

                  {/* Expanded Prompt Details */}
                  {isExpanded && (
                    <div className="p-4 border-t border-slate-800/60 bg-slate-950/40 grid grid-cols-1 md:grid-cols-2 gap-4">
                      {promptResults.map((pr) => (
                        <div key={pr.id} className="p-4 rounded-xl bg-slate-900/80 border border-slate-800 space-y-3">
                          <div className="flex items-center justify-between">
                            <span className="font-bold text-xs text-cyan-300">{pr.model_name}</span>
                            <span className="text-xs font-semibold text-emerald-400">
                              Score: {pr.quality_score} / 100
                            </span>
                          </div>

                          <div className="text-xs text-slate-300 bg-slate-950 p-3 rounded-lg border border-slate-800/80 max-h-48 overflow-y-auto font-mono whitespace-pre-wrap">
                            {pr.response_text}
                          </div>

                          <div className="text-[11px] text-slate-400 bg-slate-950/60 p-2.5 rounded-lg border border-slate-800 space-y-1">
                            <div className="font-semibold text-slate-300">Judge Reason:</div>
                            <div className="text-slate-400">{pr.judge_reason || 'Standard automated validation passed.'}</div>
                          </div>

                          <div className="flex items-center justify-between text-[11px] text-slate-400 pt-1">
                            <span>Latency: {pr.latency_ms} ms</span>
                            <span>Tokens: {pr.input_tokens} in / {pr.output_tokens} out</span>
                            <span className="text-emerald-400 font-mono">
                              Cost: ${pr.measured_cost !== null && pr.measured_cost !== undefined ? pr.measured_cost.toFixed(6) : 'N/A'}
                            </span>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
};
