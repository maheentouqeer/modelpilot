import React, { useState, useEffect } from 'react';
import { 
  History, Clock, RefreshCw, Shield, Bot, GitBranch, ArrowLeftRight, CheckCircle2,
  AlertTriangle, Terminal, Filter, Eye
} from 'lucide-react';
import { api } from '../services/api';
import { ActivityLog as ActivityLogType, Application } from '../types';

export const ActivityLog: React.FC = () => {
  const [app, setApp] = useState<Application | null>(null);
  const [logs, setLogs] = useState<ActivityLogType[]>([]);
  const [loading, setLoading] = useState(true);
  const [filterAction, setFilterAction] = useState<string>('all');
  const [filterAgent, setFilterAgent] = useState<string>('all');

  const loadLogs = async () => {
    try {
      setLoading(true);
      const apps = await api.getApplications();
      if (apps.length > 0) {
        setApp(apps[0]);
        const data = await api.getActivity(apps[0].id);
        setLogs(data);
      }
    } catch (err) {
      console.error('Failed to load activity logs:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadLogs();
  }, []);

  const filteredLogs = logs.filter(log => {
    if (filterAction !== 'all' && log.event_type !== filterAction) return false;
    if (filterAgent !== 'all' && log.agent_name !== filterAgent) return false;
    return true;
  });

  const getActionBadge = (action: string) => {
    switch (action) {
      case 'model_sync':
      case 'models_refreshed':
        return <span className="bg-sky-500/20 text-sky-300 border border-sky-500/30 px-2 py-0.5 rounded text-[11px] font-semibold">Model Sync</span>;
      case 'evaluation_run':
      case 'evaluation_started':
      case 'evaluation_completed':
        return <span className="bg-indigo-500/20 text-indigo-300 border border-indigo-500/30 px-2 py-0.5 rounded text-[11px] font-semibold">Evaluation Run</span>;
      case 'proposal_created':
        return <span className="bg-purple-500/20 text-purple-300 border border-purple-500/30 px-2 py-0.5 rounded text-[11px] font-semibold">Proposal Created</span>;
      case 'migration_approved':
        return <span className="bg-emerald-500/20 text-emerald-300 border border-emerald-500/30 px-2 py-0.5 rounded text-[11px] font-semibold">Migration Approved</span>;
      case 'rollback_executed':
        return <span className="bg-amber-500/20 text-amber-300 border border-amber-500/30 px-2 py-0.5 rounded text-[11px] font-semibold">Rollback Executed</span>;
      case 'proposal_rejected':
        return <span className="bg-rose-500/20 text-rose-300 border border-rose-500/30 px-2 py-0.5 rounded text-[11px] font-semibold">Proposal Rejected</span>;
      default:
        return <span className="bg-slate-800 text-slate-300 border border-slate-700 px-2 py-0.5 rounded text-[11px] font-semibold">{action}</span>;
    }
  };

  const getAgentBadge = (agent?: string) => {
    if (!agent) return <span className="text-slate-500 text-xs">system</span>;
    switch (agent.toLowerCase()) {
      case 'supervisor':
      case 'supervisor agent':
        return <span className="text-cyan-400 font-semibold text-xs flex items-center gap-1"><Bot className="h-3 w-3" /> Supervisor</span>;
      case 'watcher':
      case 'watcher agent':
        return <span className="text-sky-400 font-semibold text-xs flex items-center gap-1"><Clock className="h-3 w-3" /> Watcher</span>;
      case 'evaluator':
      case 'evaluator agent':
        return <span className="text-purple-400 font-semibold text-xs flex items-center gap-1"><Terminal className="h-3 w-3" /> Evaluator</span>;
      case 'decision':
      case 'decision agent':
        return <span className="text-emerald-400 font-semibold text-xs flex items-center gap-1"><Shield className="h-3 w-3" /> Decision</span>;
      default:
        return <span className="text-slate-300 font-medium text-xs">{agent}</span>;
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-white flex items-center gap-2">
            <History className="h-6 w-6 text-cyan-400" />
            Audit Activity Trail
          </h1>
          <p className="text-sm text-slate-400 mt-1">
            Immutable log of all autonomous agent discoveries, evaluations, approvals, and rollback actions
          </p>
        </div>

        <button
          onClick={loadLogs}
          disabled={loading}
          className="inline-flex items-center gap-2 px-3.5 py-2 text-sm font-medium text-slate-300 bg-slate-800 border border-slate-700 rounded-lg hover:bg-slate-700 shadow-xs transition-colors cursor-pointer"
        >
          <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
          Refresh Activity
        </button>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap items-center gap-3 p-4 bg-slate-900/50 border border-slate-800 rounded-xl shadow-xs">
        <div className="flex items-center gap-1.5 text-xs text-slate-400 font-medium mr-2">
          <Filter className="h-3.5 w-3.5" />
          Filter:
        </div>

        <select
          value={filterAction}
          onChange={(e) => setFilterAction(e.target.value)}
          className="text-xs bg-slate-950 border border-slate-800 rounded-lg px-2.5 py-1.5 font-medium text-slate-300 focus:outline-hidden focus:ring-1 focus:ring-cyan-500"
        >
          <option value="all">All Actions</option>
          <option value="model_sync">Model Sync</option>
          <option value="evaluation_run">Evaluation Run</option>
          <option value="proposal_created">Proposal Created</option>
          <option value="migration_approved">Migration Approved</option>
          <option value="rollback_executed">Rollback Executed</option>
          <option value="proposal_rejected">Proposal Rejected</option>
        </select>

        <select
          value={filterAgent}
          onChange={(e) => setFilterAgent(e.target.value)}
          className="text-xs bg-slate-950 border border-slate-800 rounded-lg px-2.5 py-1.5 font-medium text-slate-300 focus:outline-hidden focus:ring-1 focus:ring-cyan-500"
        >
          <option value="all">All Agents</option>
          <option value="Supervisor">Supervisor</option>
          <option value="Watcher">Watcher</option>
          <option value="Evaluator">Evaluator</option>
          <option value="Decision">Decision</option>
        </select>

        <div className="ml-auto text-xs text-slate-500">
          Showing {filteredLogs.length} events
        </div>
      </div>

      {/* Log Feed */}
      <div className="bg-slate-900/50 border border-slate-800 rounded-xl shadow-xs overflow-hidden">
        {loading ? (
          <div className="p-12 text-center">
            <RefreshCw className="h-8 w-8 animate-spin mx-auto text-cyan-400 mb-3" />
            <p className="text-slate-400 text-sm">Loading activity logs...</p>
          </div>
        ) : filteredLogs.length === 0 ? (
          <div className="p-12 text-center">
            <Clock className="h-12 w-12 text-slate-600 mx-auto mb-3" />
            <h3 className="text-base font-semibold text-slate-200">No activity logs recorded</h3>
            <p className="text-xs text-slate-500 mt-1">Actions performed by agents and humans will appear here.</p>
          </div>
        ) : (
          <div className="divide-y divide-slate-800/80">
            {filteredLogs.map((log) => (
              <div 
                key={log.id} 
                className="p-4 sm:p-5 hover:bg-slate-800/30 transition-colors flex flex-col sm:flex-row sm:items-start justify-between gap-4"
              >
                <div className="space-y-1.5 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    {getActionBadge(log.event_type)}
                    {getAgentBadge(log.agent_name)}
                    <span className="text-slate-600">•</span>
                    <span className="text-xs text-slate-400">
                      {new Date(log.created_at).toLocaleString()}
                    </span>
                  </div>

                  <p className="text-sm font-medium text-slate-200 leading-relaxed">
                    {log.message}
                  </p>

                  {/* Metadata display if available */}
                  {log.details_json && Object.keys(log.details_json).length > 0 && (
                    <div className="mt-2 text-xs font-mono bg-slate-950/70 p-2.5 rounded-lg border border-slate-800 text-cyan-200/80 max-w-2xl overflow-x-auto">
                      {JSON.stringify(log.details_json, null, 2)}
                    </div>
                  )}
                </div>

                <div className="shrink-0 text-right sm:self-center">
                  <span className="text-[11px] font-mono text-slate-500 bg-slate-950 px-2 py-1 rounded border border-slate-800">
                    ID: {log.id.slice(0, 8)}
                  </span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
