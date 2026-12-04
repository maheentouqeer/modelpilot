import React, { useState, useEffect } from 'react';
import { useOutletContext } from 'react-router-dom';
import { 
  GitBranch, CheckCircle2, XCircle, AlertTriangle, ArrowRight, DollarSign, 
  Award, ShieldAlert, Clock, RefreshCw, FileText, Check, Ban
} from 'lucide-react';
import { api } from '../services/api';
import { Application, MigrationProposal } from '../types';
import { checkMigrationEligibility } from '../utils/policy';

export const MigrationApproval: React.FC = () => {
  const { app: contextApp, refreshApp } = useOutletContext<{ app: Application | null; refreshApp: () => void }>();
  const [app, setApp] = useState<Application | null>(null);
  const [proposals, setProposals] = useState<MigrationProposal[]>([]);
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<'pending' | 'approved' | 'rejected'>('pending');

  const [confirmModal, setConfirmModal] = useState<{
    proposal: MigrationProposal;
    action: 'approve' | 'reject';
  } | null>(null);

  const loadData = async () => {
    try {
      setLoading(true);
      const targetAppId = contextApp?.id;
      if (targetAppId) {
        setApp(contextApp);
        const proposalsData = await api.getProposals(targetAppId);
        setProposals(proposalsData);
      } else {
        const appsData = await api.getApplications();
        if (appsData.length > 0) {
          const firstApp = appsData[0];
          setApp(firstApp);
          const proposalsData = await api.getProposals(firstApp.id);
          setProposals(proposalsData);
        }
      }
      setError(null);
    } catch (err: any) {
      setError(err.message || 'Failed to load migration proposals');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [contextApp?.id]);

  const handleAction = async (proposalId: string, action: 'approve' | 'reject') => {
    try {
      setActionLoading(proposalId);
      if (action === 'approve') {
        await api.approveProposal(proposalId);
      } else {
        await api.rejectProposal(proposalId);
      }
      setConfirmModal(null);
      if (refreshApp) refreshApp();
      await loadData();
    } catch (err: any) {
      alert(`Action failed: ${err.message}`);
    } finally {
      setActionLoading(null);
    }
  };

  const filteredProposals = proposals.filter(p => {
    if (activeTab === 'pending') return p.approval_status === 'pending';
    if (activeTab === 'approved') return p.approval_status === 'approved';
    return p.approval_status === 'rejected';
  });

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-white flex items-center gap-2">
            <GitBranch className="h-6 w-6 text-cyan-400" />
            Migration Approval Engine
          </h1>
          <p className="text-sm text-slate-400 mt-1">
            Human-in-the-loop governance for AI model migrations with verified cost and quality proof
          </p>
        </div>

        <button
          onClick={loadData}
          disabled={loading}
          className="inline-flex items-center gap-2 px-3.5 py-2 text-sm font-medium text-slate-300 bg-slate-800 border border-slate-700 rounded-lg hover:bg-slate-700 shadow-xs transition-colors cursor-pointer"
        >
          <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
          Refresh Proposals
        </button>
      </div>

      {/* Tabs */}
      <div className="flex border-b border-slate-800">
        <button
          onClick={() => setActiveTab('pending')}
          className={`pb-3 px-4 text-sm font-medium border-b-2 flex items-center gap-2 transition-colors cursor-pointer ${
            activeTab === 'pending'
              ? 'border-cyan-400 text-cyan-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          Pending Review
          <span className="bg-amber-500/20 text-amber-300 text-xs px-2 py-0.5 rounded-full font-semibold border border-amber-500/30">
            {proposals.filter(p => p.approval_status === 'pending').length}
          </span>
        </button>
        <button
          onClick={() => setActiveTab('approved')}
          className={`pb-3 px-4 text-sm font-medium border-b-2 flex items-center gap-2 transition-colors cursor-pointer ${
            activeTab === 'approved'
              ? 'border-emerald-400 text-emerald-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          Approved & Active
          <span className="bg-emerald-500/20 text-emerald-300 text-xs px-2 py-0.5 rounded-full font-semibold border border-emerald-500/30">
            {proposals.filter(p => p.approval_status === 'approved').length}
          </span>
        </button>
        <button
          onClick={() => setActiveTab('rejected')}
          className={`pb-3 px-4 text-sm font-medium border-b-2 flex items-center gap-2 transition-colors cursor-pointer ${
            activeTab === 'rejected'
              ? 'border-rose-400 text-rose-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          Rejected
          <span className="bg-slate-800 text-slate-400 text-xs px-2 py-0.5 rounded-full font-semibold border border-slate-700">
            {proposals.filter(p => p.approval_status === 'rejected').length}
          </span>
        </button>
      </div>

      {/* Proposals list */}
      {loading ? (
        <div className="p-12 text-center bg-slate-900/50 rounded-xl border border-slate-800">
          <RefreshCw className="h-8 w-8 animate-spin mx-auto text-cyan-400 mb-3" />
          <p className="text-slate-400 text-sm">Loading proposals and evaluation results...</p>
        </div>
      ) : filteredProposals.length === 0 ? (
        <div className="p-12 text-center bg-slate-900/50 rounded-xl border border-slate-800">
          <CheckCircle2 className="h-12 w-12 text-slate-600 mx-auto mb-3" />
          <h3 className="text-base font-semibold text-slate-200">No {activeTab} proposals found</h3>
          <p className="text-sm text-slate-400 max-w-sm mx-auto mt-1">
            {activeTab === 'pending'
              ? 'Run an evaluation in the Evaluation Lab to generate a model migration proposal.'
              : `No proposals currently marked as ${activeTab}.`}
          </p>
        </div>
      ) : (
        <div className="space-y-6">
          {filteredProposals.map((proposal) => {
            const currentApp = contextApp || app;
            const eligibility = checkMigrationEligibility(proposal, currentApp);
            const isEligible = eligibility.isEligible;
            const qualityDelta = proposal.quality_delta;

            return (
              <div 
                key={proposal.id}
                className="bg-slate-900/60 border border-slate-800 rounded-xl overflow-hidden hover:border-slate-700 transition-colors shadow-lg"
              >
                {/* Header Banner */}
                <div className="p-5 border-b border-slate-800/80 flex flex-col sm:flex-row sm:items-center justify-between gap-3 bg-slate-950/40">
                  <div className="flex items-center gap-3">
                    <span className={`px-2.5 py-1 rounded-full text-xs font-semibold uppercase tracking-wider ${
                      proposal.approval_status === 'pending' ? 'bg-amber-500/20 text-amber-300 border border-amber-500/30' :
                      proposal.approval_status === 'approved' ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/30' :
                      'bg-slate-800 text-slate-400 border border-slate-700'
                    }`}>
                      {proposal.approval_status}
                    </span>
                    <span className="text-xs text-slate-400">
                      Generated: {new Date(proposal.created_at).toLocaleString()}
                    </span>
                  </div>

                  <div className="flex items-center gap-2">
                    <span className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-xs font-semibold ${
                      isEligible ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/30' : 'bg-amber-500/20 text-amber-300 border border-amber-500/30'
                    }`}>
                      {isEligible ? <CheckCircle2 className="h-3.5 w-3.5" /> : <ShieldAlert className="h-3.5 w-3.5" />}
                      {isEligible ? 'Recommendation: Migrate' : 'Recommendation: Stay on Baseline'}
                    </span>
                  </div>
                </div>

                {/* Main Content */}
                <div className="p-6">
                  {/* Model Migration Route */}
                  <div className="flex flex-col md:flex-row md:items-center justify-between p-4 rounded-xl bg-slate-950/60 border border-slate-800 mb-6 gap-4">
                    <div className="flex-1">
                      <div className="text-xs uppercase font-semibold text-slate-400 tracking-wider mb-1">
                        Current Baseline
                      </div>
                      <div className="font-semibold text-slate-100 text-base">
                        {proposal.previous_model_name || proposal.previous_model_id}
                      </div>
                      <div className="text-xs text-slate-400 mt-0.5">
                        Baseline Quality: <span className="font-medium text-slate-300">{proposal.baseline_quality?.toFixed(1) || 'N/A'} / 100</span>
                      </div>
                    </div>

                    <div className="flex items-center justify-center">
                      <div className="p-2 rounded-full bg-cyan-950/40 border border-cyan-500/30 text-cyan-400">
                        <ArrowRight className="h-5 w-5" />
                      </div>
                    </div>

                    <div className="flex-1 md:text-right">
                      <div className="text-xs uppercase font-semibold text-cyan-400 tracking-wider mb-1">
                        Proposed Candidate
                      </div>
                      <div className="font-semibold text-cyan-300 text-base">
                        {proposal.proposed_model_name || proposal.proposed_model_id}
                      </div>
                      <div className="text-xs text-cyan-400/90 mt-0.5">
                        Candidate Quality: <span className="font-bold text-white">{proposal.candidate_quality?.toFixed(1) || 'N/A'} / 100</span>
                        <span className={`ml-1 font-semibold ${qualityDelta >= 0 ? 'text-emerald-400' : 'text-amber-400'}`}>
                          ({qualityDelta >= 0 ? `+${qualityDelta.toFixed(1)}` : qualityDelta.toFixed(1)})
                        </span>
                      </div>
                    </div>
                  </div>

                  {/* Financial & Quality Metrics Grid */}
                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-6">
                    <div className="p-4 rounded-xl border border-slate-800 bg-slate-950/40">
                      <div className="text-xs font-medium text-slate-400 mb-1 flex items-center gap-1.5">
                        <DollarSign className="h-4 w-4 text-emerald-400" />
                        Projected Monthly Savings
                      </div>
                      <div className="text-2xl font-bold text-emerald-400">
                        ${proposal.estimated_monthly_savings?.toFixed(2) || '0.00'}
                      </div>
                      <div className="text-xs text-slate-400 mt-1">
                        Candidate est. ${proposal.estimated_candidate_monthly_cost?.toFixed(2) || '0.00'}/mo
                      </div>
                    </div>

                    <div className="p-4 rounded-xl border border-slate-800 bg-slate-950/40">
                      <div className="text-xs font-medium text-slate-400 mb-1 flex items-center gap-1.5">
                        <Award className="h-4 w-4 text-cyan-400" />
                        Baseline Monthly Cost
                      </div>
                      <div className="text-2xl font-bold text-slate-200">
                        ${proposal.estimated_baseline_monthly_cost?.toFixed(2) || '0.00'}
                      </div>
                      <div className="text-xs text-slate-400 mt-1">
                        Based on {app?.monthly_request_volume?.toLocaleString() || '10,000'} reqs/mo
                      </div>
                    </div>

                    <div className="p-4 rounded-xl border border-slate-800 bg-slate-950/40">
                      <div className="text-xs font-medium text-slate-400 mb-1 flex items-center gap-1.5">
                        <Clock className="h-4 w-4 text-amber-400" />
                        Test Run Total Cost
                      </div>
                      <div className="text-2xl font-bold text-slate-200">
                        ${proposal.candidate_test_cost?.toFixed(6) || '0.000000'}
                      </div>
                      <div className="text-xs text-slate-400 mt-1">
                        vs Baseline ${proposal.baseline_test_cost?.toFixed(6) || '0.000000'}
                      </div>
                    </div>
                  </div>

                  {/* Reasoning & Evidence Summary */}
                  <div className="space-y-4 mb-6">
                    <div>
                      <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-1.5 flex items-center gap-1.5">
                        <FileText className="h-3.5 w-3.5" />
                        Decision Agent Analysis & Proof
                      </h4>
                      <p className="text-sm text-slate-200 bg-slate-950/50 p-4 rounded-xl border border-slate-800 leading-relaxed">
                        {proposal.decision_reason}
                      </p>
                    </div>
                  </div>

                  {/* Actions */}
                  {proposal.approval_status === 'pending' && (
                    <div className="pt-4 border-t border-slate-800">
                      {isEligible ? (
                        <div className="flex flex-col sm:flex-row items-center justify-between gap-3">
                          <div className="text-xs text-emerald-400 flex items-center gap-1.5 font-medium">
                            <CheckCircle2 className="h-4 w-4 shrink-0" />
                            Meets quality bar and verified savings policy. Ready for human authorization.
                          </div>
                          <div className="flex items-center gap-3 w-full sm:w-auto">
                            <button
                              onClick={() => setConfirmModal({ proposal, action: 'reject' })}
                              disabled={actionLoading === proposal.id}
                              className="w-full sm:w-auto px-4 py-2 text-sm font-medium text-slate-300 bg-slate-800 border border-slate-700 rounded-lg hover:bg-slate-700 transition-colors cursor-pointer"
                            >
                              Reject Proposal
                            </button>

                            <button
                              onClick={() => setConfirmModal({ proposal, action: 'approve' })}
                              disabled={actionLoading === proposal.id}
                              className="w-full sm:w-auto inline-flex items-center justify-center gap-2 px-5 py-2 text-sm font-bold text-slate-950 bg-emerald-400 rounded-lg hover:bg-emerald-300 shadow-md transition-colors cursor-pointer"
                            >
                              <Check className="h-4 w-4" />
                              Approve & Apply Migration
                            </button>
                          </div>
                        </div>
                      ) : (
                        <div className="flex flex-col sm:flex-row items-center justify-between gap-3 bg-amber-500/10 border border-amber-500/30 p-3.5 rounded-xl">
                          <div className="flex items-start gap-2.5">
                            <ShieldAlert className="h-5 w-5 text-amber-400 shrink-0 mt-0.5" />
                            <div>
                              <div className="text-xs font-bold uppercase tracking-wider text-amber-300">
                                Stay on Current Model
                              </div>
                              <div className="text-xs text-slate-300 mt-0.5">
                                {proposal.decision_reason || eligibility.blockReason || 'Candidate did not meet policy threshold criteria. Migration is blocked.'}
                              </div>
                            </div>
                          </div>
                          <button
                            onClick={() => setConfirmModal({ proposal, action: 'reject' })}
                            disabled={actionLoading === proposal.id}
                            className="w-full sm:w-auto px-4 py-2 text-xs font-medium text-slate-300 bg-slate-800 hover:bg-slate-700 border border-slate-700 rounded-lg transition-colors cursor-pointer shrink-0"
                          >
                            Dismiss Proposal
                          </button>
                        </div>
                      )}
                    </div>
                  )}

                  {proposal.approval_status === 'approved' && (
                    <div className="p-3 bg-emerald-500/10 border border-emerald-500/30 rounded-lg text-xs text-emerald-300 flex items-center justify-between">
                      <span className="flex items-center gap-2">
                        <CheckCircle2 className="h-4 w-4 text-emerald-400" />
                        Approved at {proposal.approved_at ? new Date(proposal.approved_at).toLocaleString() : 'recently'}. Configuration updated in application database.
                      </span>
                    </div>
                  )}

                  {proposal.approval_status === 'rejected' && (
                    <div className="p-3 bg-rose-500/10 border border-rose-500/30 rounded-lg text-xs text-rose-300 flex items-center gap-2">
                      <Ban className="h-4 w-4 text-rose-400" />
                      Rejected at {proposal.rejected_at ? new Date(proposal.rejected_at).toLocaleString() : 'recently'}.
                    </div>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Confirmation Modal */}
      {confirmModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-xs">
          <div className="bg-slate-900 rounded-2xl shadow-2xl max-w-md w-full p-6 border border-slate-800">
            <h3 className="text-lg font-bold text-white mb-2">
              {confirmModal.action === 'approve' ? 'Approve Model Migration?' : 'Reject Migration Proposal?'}
            </h3>
            
            <p className="text-sm text-slate-300 mb-6">
              {confirmModal.action === 'approve' ? (
                <>
                  This will update the active model for <strong>PixelForge AI</strong> from{' '}
                  <span className="font-mono text-xs bg-slate-800 px-1 py-0.5 rounded text-slate-200">{confirmModal.proposal.previous_model_id}</span> to{' '}
                  <span className="font-mono text-xs bg-cyan-950 text-cyan-300 px-1 py-0.5 rounded font-bold">{confirmModal.proposal.proposed_model_id}</span>.
                  The change takes effect immediately for all live playground requests. You can roll back anytime with one click.
                </>
              ) : (
                'Are you sure you want to reject this migration proposal? PixelForge AI will continue using its baseline model.'
              )}
            </p>

            <div className="flex items-center justify-end gap-3">
              <button
                onClick={() => setConfirmModal(null)}
                className="px-4 py-2 text-sm font-medium text-slate-300 bg-slate-800 border border-slate-700 rounded-lg hover:bg-slate-700 cursor-pointer"
              >
                Cancel
              </button>
              <button
                onClick={() => handleAction(confirmModal.proposal.id, confirmModal.action)}
                disabled={actionLoading !== null}
                className={`px-4 py-2 text-sm font-bold text-white rounded-lg transition-colors cursor-pointer ${
                  confirmModal.action === 'approve'
                    ? 'bg-emerald-500 hover:bg-emerald-400 text-slate-950'
                    : 'bg-rose-600 hover:bg-rose-500 text-white'
                }`}
              >
                {actionLoading !== null ? 'Processing...' : confirmModal.action === 'approve' ? 'Confirm Migration' : 'Confirm Rejection'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
