import React, { useState, useEffect } from 'react';
import { useOutletContext, useNavigate } from 'react-router-dom';
import {
  TrendingDown,
  DollarSign,
  Activity,
  Layers,
  ArrowRight,
  Sparkles,
  ShieldAlert,
  CheckCircle,
  Play,
  RotateCcw,
  Cpu,
} from 'lucide-react';
import { api } from '../services/api';
import { Application, MigrationProposal, Model } from '../types';
import { checkMigrationEligibility } from '../utils/policy';

export const CommandCenter: React.FC = () => {
  const { app, refreshApp } = useOutletContext<{ app: Application | null; refreshApp: () => void }>();
  const navigate = useNavigate();

  const [proposals, setProposals] = useState<MigrationProposal[]>([]);
  const [models, setModels] = useState<Model[]>([]);
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(false);

  useEffect(() => {
    if (app?.id) {
      loadData(app.id);
    }
  }, [app?.id]);

  const loadData = async (appId: string) => {
    try {
      setLoading(true);
      const [props, mList] = await Promise.all([
        api.getProposals(appId),
        api.getModels(),
      ]);
      setProposals(props);
      setModels(mList);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const activeProposal = proposals.find((p) => p.approval_status === 'pending') || (proposals.length > 0 ? proposals[0] : null);
  const eligibility = checkMigrationEligibility(activeProposal, app);

  const handleApprove = async (propId: string) => {
    try {
      setActionLoading(true);
      await api.approveProposal(propId);
      refreshApp();
      if (app?.id) await loadData(app.id);
    } catch (e: any) {
      alert(`Approval failed: ${e.message}`);
    } finally {
      setActionLoading(false);
    }
  };

  const handleRollback = async () => {
    if (!app?.id) return;
    if (!confirm('Are you sure you want to roll back to the previous baseline model?')) return;
    try {
      setActionLoading(true);
      await api.rollback(app.id);
      refreshApp();
      await loadData(app.id);
    } catch (e: any) {
      alert(`Rollback failed: ${e.message}`);
    } finally {
      setActionLoading(false);
    }
  };

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      {/* Top Banner / Hero Pitch */}
      <div className="bg-gradient-to-r from-indigo-950/60 via-slate-900 to-slate-900 border border-indigo-500/20 rounded-2xl p-6 relative overflow-hidden">
        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div>
            <div className="flex items-center gap-2 mb-2">
              <span className="px-2.5 py-0.5 rounded-full text-xs font-bold uppercase tracking-wider bg-indigo-500/20 text-indigo-300 border border-indigo-500/30">
                Supervisor Status: Active
              </span>
              <span className="text-xs text-slate-400">
                Multi-Agent Continuous Verification
              </span>
            </div>
            <h2 className="text-2xl font-bold tracking-tight text-white mb-1">
              Autonomous Model Operations
            </h2>
            <p className="text-slate-300 text-sm max-w-xl">
              "Routers choose a model for the next request. ModelPilot proves when your entire AI application can safely move to a better model—and manages that migration."
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <button
              onClick={() => navigate('/evaluations')}
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-gradient-to-r from-indigo-500 to-cyan-500 text-white font-semibold text-sm shadow-lg shadow-indigo-500/25 hover:from-indigo-600 hover:to-cyan-600 transition-all cursor-pointer"
            >
              <Play className="w-4 h-4" />
              Start New Evaluation
            </button>
            <button
              onClick={() => navigate('/playground')}
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 font-semibold text-sm border border-slate-700 transition-all cursor-pointer"
            >
              Test Active Model
            </button>
          </div>
        </div>
      </div>

      {/* Metrics Row */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        {/* Metric 1 */}
        <div className="bg-slate-900/50 border border-slate-800 rounded-xl p-5">
          <div className="flex items-center justify-between text-xs text-slate-400 mb-2">
            <span>Monthly Budget</span>
            <DollarSign className="w-4 h-4 text-emerald-400" />
          </div>
          <div className="text-2xl font-bold text-white">
            ${app?.monthly_budget?.toFixed(2) || '300.00'}
          </div>
          <div className="text-xs text-slate-400 mt-1">
            Target Request Volume: {app?.monthly_request_volume?.toLocaleString() || '10,000'} reqs/mo
          </div>
        </div>

        {/* Metric 2 */}
        <div className="bg-slate-900/50 border border-slate-800 rounded-xl p-5">
          <div className="flex items-center justify-between text-xs text-slate-400 mb-2">
            <span>Active Model</span>
            <Cpu className="w-4 h-4 text-cyan-400" />
          </div>
          <div className="text-xl font-bold text-cyan-300 truncate">
            {app?.active_model_name || 'Loading...'}
          </div>
          <div className="text-xs text-slate-400 mt-1 flex items-center justify-between">
            <span>Status:</span>
            <span className="text-emerald-400 font-semibold">Active in App</span>
          </div>
        </div>

        {/* Metric 3 */}
        <div className="bg-slate-900/50 border border-slate-800 rounded-xl p-5">
          <div className="flex items-center justify-between text-xs text-slate-400 mb-2">
            <span>Policy Thresholds</span>
            <Activity className="w-4 h-4 text-indigo-400" />
          </div>
          <div className="text-2xl font-bold text-white">
            &ge; {app?.minimum_quality_score || 90}%
          </div>
          <div className="text-xs text-slate-400 mt-1">
            Max Regression: &le; {app?.maximum_quality_regression || 3} pts
          </div>
        </div>

        {/* Metric 4 */}
        <div className="bg-slate-900/50 border border-slate-800 rounded-xl p-5">
          <div className="flex items-center justify-between text-xs text-slate-400 mb-2">
            <span>Catalogue Models</span>
            <Layers className="w-4 h-4 text-purple-400" />
          </div>
          <div className="text-2xl font-bold text-white">
            {models.length} Discovered
          </div>
          <div className="text-xs text-cyan-400 mt-1 hover:underline cursor-pointer" onClick={() => navigate('/models')}>
            View price snapshots &rarr;
          </div>
        </div>
      </div>

      {/* Migration / Policy Decision Card */}
      {activeProposal && activeProposal.approval_status === 'pending' && (
        eligibility.isEligible ? (
          <div className="bg-gradient-to-r from-emerald-950/40 via-slate-900 to-slate-900 border border-emerald-500/30 rounded-2xl p-6 shadow-xl">
            <div className="flex flex-col md:flex-row items-start justify-between gap-6">
              <div className="flex-1">
                <div className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-bold bg-emerald-500/20 text-emerald-300 border border-emerald-500/30 mb-2">
                  <Sparkles className="w-3.5 h-3.5" />
                  MIGRATION CANDIDATE ELIGIBLE
                </div>
                <h3 className="text-lg font-bold text-white">
                  Recommendation: Migrate to {activeProposal.proposed_model_name || activeProposal.proposed_model_id}
                </h3>
                <p className="text-sm text-slate-300 mt-1 max-w-2xl leading-relaxed">
                  {activeProposal.decision_reason}
                </p>

                <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mt-4 bg-slate-950/50 p-4 rounded-xl border border-slate-800">
                  <div>
                    <div className="text-xs text-slate-400">Baseline Score</div>
                    <div className="text-base font-bold text-white">{activeProposal.baseline_quality?.toFixed(1) || '0.0'} / 100</div>
                  </div>
                  <div>
                    <div className="text-xs text-slate-400">Candidate Score</div>
                    <div className="text-base font-bold text-emerald-400">{activeProposal.candidate_quality?.toFixed(1) || '0.0'} / 100</div>
                  </div>
                  <div>
                    <div className="text-xs text-slate-400">Quality Delta</div>
                    <div className="text-base font-bold text-cyan-300">
                      {activeProposal.quality_delta > 0 ? `+${activeProposal.quality_delta.toFixed(1)}` : activeProposal.quality_delta?.toFixed(1) || '0.0'} pts
                    </div>
                  </div>
                  <div>
                    <div className="text-xs text-slate-400">Est. Monthly Savings</div>
                    <div className="text-base font-bold text-emerald-300">
                      ${activeProposal.estimated_monthly_savings?.toFixed(2) || '0.00'} / mo
                    </div>
                  </div>
                </div>
              </div>

              <div className="flex flex-col gap-2 min-w-[160px] w-full md:w-auto">
                <button
                  disabled={actionLoading}
                  onClick={() => handleApprove(activeProposal.id)}
                  className="w-full py-2.5 px-4 rounded-xl bg-emerald-500 hover:bg-emerald-600 text-slate-950 font-bold text-sm shadow-lg shadow-emerald-500/20 transition-all cursor-pointer text-center"
                >
                  Approve & Migrate
                </button>
                <button
                  onClick={() => navigate('/proposals')}
                  className="w-full py-2.5 px-4 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 font-medium text-xs border border-slate-700 transition-all cursor-pointer text-center"
                >
                  Inspect Evidence
                </button>
              </div>
            </div>
          </div>
        ) : (
          <div className="bg-gradient-to-r from-amber-950/40 via-slate-900 to-slate-900 border border-amber-500/30 rounded-2xl p-6 shadow-xl">
            <div className="flex flex-col md:flex-row items-start justify-between gap-6">
              <div className="flex-1">
                <div className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-bold bg-amber-500/20 text-amber-300 border border-amber-500/30 mb-2">
                  <ShieldAlert className="w-3.5 h-3.5" />
                  POLICY VERDICT: STAY ON CURRENT MODEL
                </div>
                <h3 className="text-lg font-bold text-white">
                  Stay on Current Model: {activeProposal.previous_model_name || 'Baseline Model'}
                </h3>
                <div className="mt-2 p-3 bg-amber-500/10 border border-amber-500/30 rounded-xl">
                  <div className="text-xs font-semibold text-amber-300 uppercase tracking-wider mb-0.5">
                    Policy Enforcement Reason
                  </div>
                  <p className="text-sm text-slate-200">
                    {activeProposal.decision_reason || eligibility.blockReason}
                  </p>
                </div>

                <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mt-4 bg-slate-950/50 p-4 rounded-xl border border-slate-800">
                  <div>
                    <div className="text-xs text-slate-400">Baseline Score</div>
                    <div className="text-base font-bold text-white">{activeProposal.baseline_quality?.toFixed(1) || '0.0'} / 100</div>
                  </div>
                  <div>
                    <div className="text-xs text-slate-400">Candidate Score</div>
                    <div className={`text-base font-bold ${activeProposal.candidate_quality < (app?.minimum_quality_score ?? 90.0) ? 'text-rose-400' : 'text-slate-200'}`}>
                      {activeProposal.candidate_quality?.toFixed(1) || '0.0'} / 100
                    </div>
                  </div>
                  <div>
                    <div className="text-xs text-slate-400">Quality Delta</div>
                    <div className={`text-base font-bold ${activeProposal.quality_delta < 0 ? 'text-amber-400' : 'text-cyan-300'}`}>
                      {activeProposal.quality_delta > 0 ? `+${activeProposal.quality_delta.toFixed(1)}` : activeProposal.quality_delta?.toFixed(1) || '0.0'} pts
                    </div>
                  </div>
                  <div>
                    <div className="text-xs text-slate-400">Cost Impact</div>
                    <div className={`text-base font-bold ${(activeProposal.estimated_monthly_savings ?? 0) < 0 ? 'text-rose-400' : 'text-slate-300'}`}>
                      {(activeProposal.estimated_monthly_savings ?? 0) < 0
                        ? `-$${Math.abs(activeProposal.estimated_monthly_savings!).toFixed(2)} / mo`
                        : `$${activeProposal.estimated_monthly_savings?.toFixed(2) || '0.00'} / mo`}
                    </div>
                  </div>
                </div>
              </div>

              <div className="flex flex-col gap-2 min-w-[160px] w-full md:w-auto">
                <button
                  onClick={() => navigate('/proposals')}
                  className="w-full py-2.5 px-4 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 font-semibold text-xs border border-slate-700 transition-all cursor-pointer text-center"
                >
                  Inspect Evaluation Evidence &rarr;
                </button>
              </div>
            </div>
          </div>
        )
      )}

      {/* Rollback & Configuration Control Section */}
      <div className="bg-slate-900/40 border border-slate-800 rounded-2xl p-6">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <h3 className="text-base font-bold text-white flex items-center gap-2">
              <RotateCcw className="w-4 h-4 text-cyan-400" />
              Safety Guarantee & Instant Rollback
            </h3>
            <p className="text-xs text-slate-400 mt-1 max-w-xl">
              ModelPilot maintains an immutable audit trail of configurations. If you ever observe regressions after approving a migration, you can restore your original baseline with one click.
            </p>
          </div>
          <button
            disabled={actionLoading}
            onClick={handleRollback}
            className="px-4 py-2.5 rounded-xl bg-slate-800 hover:bg-rose-950/40 hover:text-rose-300 hover:border-rose-500/40 border border-slate-700 text-slate-300 font-semibold text-xs transition-all cursor-pointer"
          >
            Roll Back to Baseline
          </button>
        </div>
      </div>
    </div>
  );
};
