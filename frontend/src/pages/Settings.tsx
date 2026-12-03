import React, { useState, useEffect } from 'react';
import { 
  Settings as SettingsIcon, Sliders, Shield, DollarSign, Database,
  CheckCircle2, Save, Cpu, Layers, HardDrive, KeyRound, AlertCircle
} from 'lucide-react';
import { api } from '../services/api';
import { Application, Model } from '../types';

export const Settings: React.FC = () => {
  const [app, setApp] = useState<Application | null>(null);
  const [models, setModels] = useState<Model[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [saveSuccess, setSaveSuccess] = useState(false);

  // Form states
  const [baselineModelId, setBaselineModelId] = useState('');
  const [monthlyBudget, setMonthlyBudget] = useState(1500);
  const [monthlyVolume, setMonthlyVolume] = useState(100000);
  const [minQualityScore, setMinQualityScore] = useState(90);
  const [maxQualityRegression, setMaxQualityRegression] = useState(3.0);

  useEffect(() => {
    const load = async () => {
      try {
        setLoading(true);
        const [appsData, modelsData] = await Promise.all([
          api.getApplications(),
          api.getModels()
        ]);
        if (appsData.length > 0) {
          const firstApp = appsData[0];
          setApp(firstApp);
          setBaselineModelId(firstApp.baseline_model_id || '');
          setMonthlyBudget(firstApp.monthly_budget);
          setMonthlyVolume(firstApp.monthly_request_volume);
          setMinQualityScore(firstApp.minimum_quality_score);
          setMaxQualityRegression(firstApp.maximum_quality_regression);
        }
        setModels(modelsData);
      } catch (err) {
        console.error('Failed to load settings:', err);
      } finally {
        setLoading(false);
      }
    };
    load();
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!app) return;

    try {
      setSaving(true);
      const updated = await api.updateApplication(app.id, {
        baseline_model_id: baselineModelId,
        monthly_budget: Number(monthlyBudget),
        monthly_request_volume: Number(monthlyVolume),
        minimum_quality_score: Number(minQualityScore),
        maximum_quality_regression: Number(maxQualityRegression),
      });
      setApp(updated);
      setSaveSuccess(true);
      setTimeout(() => setSaveSuccess(false), 3000);
    } catch (err: any) {
      alert(`Failed to save settings: ${err.message}`);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6 max-w-4xl">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-white flex items-center gap-2">
          <SettingsIcon className="h-6 w-6 text-cyan-400" />
          Application & Policy Settings
        </h1>
        <p className="text-sm text-slate-400 mt-1">
          Configure workload volume, migration quality boundaries, and autonomous governance thresholds
        </p>
      </div>

      {saveSuccess && (
        <div className="p-4 bg-emerald-500/10 border border-emerald-500/30 rounded-xl text-emerald-300 text-sm flex items-center gap-2">
          <CheckCircle2 className="h-5 w-5 text-emerald-400" />
          Settings updated successfully! Policy thresholds and baseline configuration saved.
        </div>
      )}

      {loading ? (
        <div className="p-12 text-center bg-slate-900/50 rounded-xl border border-slate-800">
          <p className="text-slate-400 text-sm">Loading configuration...</p>
        </div>
      ) : (
        <form onSubmit={handleSave} className="space-y-6">
          {/* Target App Info */}
          <div className="bg-slate-900/50 border border-slate-800 rounded-xl p-6 shadow-xs">
            <h2 className="text-base font-bold text-white mb-1 flex items-center gap-2">
              <Layers className="h-5 w-5 text-cyan-400" />
              Target Application
            </h2>
            <p className="text-xs text-slate-400 mb-6">
              The managed workload monitored and optimized by ModelPilot
            </p>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1">
                  Application Name
                </label>
                <input
                  type="text"
                  disabled
                  value={app?.name || 'PixelForge AI'}
                  className="w-full px-3 py-2 text-sm bg-slate-950 border border-slate-800 rounded-lg text-slate-400 font-medium"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1">
                  Baseline Model
                </label>
                <select
                  value={baselineModelId}
                  onChange={(e) => setBaselineModelId(e.target.value)}
                  className="w-full px-3 py-2 text-sm bg-slate-950 border border-slate-800 rounded-lg text-slate-200 font-mono focus:ring-2 focus:ring-cyan-500 focus:outline-hidden"
                >
                  {models.map(m => (
                    <option key={m.id} value={m.id}>
                      {m.display_name} ({m.id})
                    </option>
                  ))}
                </select>
              </div>
            </div>
          </div>

          {/* Budget & Workload Volume */}
          <div className="bg-slate-900/50 border border-slate-800 rounded-xl p-6 shadow-xs">
            <h2 className="text-base font-bold text-white mb-1 flex items-center gap-2">
              <DollarSign className="h-5 w-5 text-emerald-400" />
              Cost & Workload Parameters
            </h2>
            <p className="text-xs text-slate-400 mb-6">
              Used by the deterministic Cost Engine to calculate monthly projected savings
            </p>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1">
                  Monthly Budget Cap (USD)
                </label>
                <div className="relative">
                  <span className="absolute inset-y-0 left-0 pl-3 flex items-center text-slate-500 text-sm">$</span>
                  <input
                    type="number"
                    min="10"
                    step="10"
                    value={monthlyBudget}
                    onChange={(e) => setMonthlyBudget(Number(e.target.value))}
                    className="w-full pl-7 pr-3 py-2 text-sm bg-slate-950 border border-slate-800 rounded-lg text-white focus:ring-2 focus:ring-cyan-500 focus:outline-hidden font-medium"
                  />
                </div>
                <p className="text-[11px] text-slate-500 mt-1">Total permissible monthly AI spend</p>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1">
                  Estimated Monthly Request Volume
                </label>
                <input
                  type="number"
                  min="100"
                  step="1000"
                  value={monthlyVolume}
                  onChange={(e) => setMonthlyVolume(Number(e.target.value))}
                  className="w-full px-3 py-2 text-sm bg-slate-950 border border-slate-800 rounded-lg text-white focus:ring-2 focus:ring-cyan-500 focus:outline-hidden font-medium"
                />
                <p className="text-[11px] text-slate-500 mt-1">Projected production prompt count per month</p>
              </div>
            </div>
          </div>

          {/* Migration Policy & Quality Guardrails */}
          <div className="bg-slate-900/50 border border-slate-800 rounded-xl p-6 shadow-xs">
            <h2 className="text-base font-bold text-white mb-1 flex items-center gap-2">
              <Shield className="h-5 w-5 text-cyan-400" />
              Autonomous Decision Policy Guardrails
            </h2>
            <p className="text-xs text-slate-400 mb-6">
              Deterministic constraints enforced by the Decision Agent before any proposal can be recommended
            </p>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1">
                  Minimum Quality Threshold Score (0 - 100)
                </label>
                <input
                  type="number"
                  min="50"
                  max="100"
                  step="1"
                  value={minQualityScore}
                  onChange={(e) => setMinQualityScore(Number(e.target.value))}
                  className="w-full px-3 py-2 text-sm bg-slate-950 border border-slate-800 rounded-lg text-white focus:ring-2 focus:ring-cyan-500 focus:outline-hidden font-medium"
                />
                <p className="text-[11px] text-slate-500 mt-1">Candidates scoring below this score are strictly blocked</p>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1">
                  Max Allowed Quality Regression (Points)
                </label>
                <input
                  type="number"
                  min="0"
                  max="15"
                  step="0.5"
                  value={maxQualityRegression}
                  onChange={(e) => setMaxQualityRegression(Number(e.target.value))}
                  className="w-full px-3 py-2 text-sm bg-slate-950 border border-slate-800 rounded-lg text-white focus:ring-2 focus:ring-cyan-500 focus:outline-hidden font-medium"
                />
                <p className="text-[11px] text-slate-500 mt-1">Strict limit on how much lower candidate may score than baseline</p>
              </div>
            </div>
          </div>

          {/* Save Button */}
          <div className="flex justify-end pt-2">
            <button
              type="submit"
              disabled={saving}
              className="inline-flex items-center gap-2 px-6 py-2.5 bg-cyan-500 hover:bg-cyan-400 text-slate-950 rounded-lg font-bold text-sm shadow-xs transition-colors disabled:opacity-50 cursor-pointer"
            >
              <Save className="h-4 w-4" />
              <span>{saving ? 'Saving...' : 'Save Configuration'}</span>
            </button>
          </div>
        </form>
      )}
    </div>
  );
};
