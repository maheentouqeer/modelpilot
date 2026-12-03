import React, { useState, useEffect } from 'react';
import { useOutletContext } from 'react-router-dom';
import { Cpu, RefreshCw, ExternalLink, Calendar, DollarSign, Layers, CheckCircle2 } from 'lucide-react';
import { api } from '../services/api';
import { Model, Application } from '../types';

export const ModelIntelligence: React.FC = () => {
  const { app } = useOutletContext<{ app: Application | null }>();
  const [models, setModels] = useState<Model[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);

  useEffect(() => {
    loadModels();
  }, []);

  const loadModels = async () => {
    try {
      setLoading(true);
      const data = await api.getModels();
      setModels(data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const handleRefresh = async () => {
    try {
      setRefreshing(true);
      setStatusMessage(null);
      const res = await api.refreshModels(app?.id);
      setStatusMessage(
        res.is_live
          ? `Watcher completed live sync: ${res.new_models} new models, ${res.price_changes} price updates.`
          : 'Demo Mode: Model catalogue refreshed with latest verified baseline snapshots.'
      );
      await loadModels();
    } catch (e: any) {
      setStatusMessage(`Refresh notice: ${e.message}`);
    } finally {
      setRefreshing(false);
    }
  };

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="px-2.5 py-0.5 rounded-full text-xs font-bold uppercase tracking-wider bg-cyan-500/20 text-cyan-300 border border-cyan-500/30">
              Watcher Agent
            </span>
            <span className="text-xs text-slate-400">Continuous Model Lifecycle Intelligence</span>
          </div>
          <h2 className="text-2xl font-bold tracking-tight text-white">Model Intelligence Catalogue</h2>
          <p className="text-xs text-slate-400 mt-1">
            Monitors real-time published model pricing, context windows, and availability snapshots via OpenRouter.
          </p>
        </div>

        <button
          disabled={refreshing}
          onClick={handleRefresh}
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 text-xs font-semibold shadow-md transition-all cursor-pointer"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${refreshing ? 'animate-spin text-cyan-400' : ''}`} />
          {refreshing ? 'Syncing Catalogue...' : 'Sync Live Catalogue'}
        </button>
      </div>

      {statusMessage && (
        <div className="p-3 rounded-xl bg-slate-900 border border-cyan-500/30 text-xs text-cyan-300 flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 text-cyan-400 shrink-0" />
          <span>{statusMessage}</span>
        </div>
      )}

      {/* Models Table */}
      <div className="bg-slate-900/40 border border-slate-800 rounded-2xl overflow-hidden shadow-xl">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm text-slate-300">
            <thead className="bg-slate-900/80 text-xs uppercase font-semibold text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-3.5 px-4">Model & Provider</th>
                <th className="py-3.5 px-4">Context Window</th>
                <th className="py-3.5 px-4">Input Price (1M tok)</th>
                <th className="py-3.5 px-4">Output Price (1M tok)</th>
                <th className="py-3.5 px-4">Status</th>
                <th className="py-3.5 px-4">Source</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {models.map((m) => {
                const isActive = app?.active_model_id === m.id;
                const isBaseline = app?.baseline_model_id === m.id;

                return (
                  <tr key={m.id} className="hover:bg-slate-800/30 transition-colors">
                    <td className="py-4 px-4">
                      <div className="font-semibold text-white flex items-center gap-2">
                        {m.display_name}
                        {isActive && (
                          <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-cyan-500/20 text-cyan-300 border border-cyan-500/30">
                            ACTIVE
                          </span>
                        )}
                        {isBaseline && (
                          <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-slate-700/60 text-slate-300 border border-slate-600">
                            BASELINE
                          </span>
                        )}
                      </div>
                      <div className="text-xs text-slate-500 font-mono mt-0.5">{m.provider_model_id}</div>
                    </td>

                    <td className="py-4 px-4 font-mono text-xs text-slate-300">
                      {m.context_length ? `${(m.context_length / 1000).toFixed(0)}k tokens` : 'Not reported'}
                    </td>

                    <td className="py-4 px-4 font-mono text-xs text-emerald-400">
                      {m.input_price_per_million !== undefined && m.input_price_per_million !== null
                        ? `$${m.input_price_per_million.toFixed(2)}`
                        : 'Unavailable'}
                    </td>

                    <td className="py-4 px-4 font-mono text-xs text-emerald-400">
                      {m.output_price_per_million !== undefined && m.output_price_per_million !== null
                        ? `$${m.output_price_per_million.toFixed(2)}`
                        : 'Unavailable'}
                    </td>

                    <td className="py-4 px-4">
                      <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] font-medium bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                        <span className="w-1.5 h-1.5 rounded-full bg-emerald-400"></span>
                        {m.status}
                      </span>
                    </td>

                    <td className="py-4 px-4 text-xs">
                      {m.source_url ? (
                        <a
                          href={m.source_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex items-center gap-1 text-cyan-400 hover:text-cyan-300 transition-colors"
                        >
                          Specs <ExternalLink className="w-3 h-3" />
                        </a>
                      ) : (
                        <span className="text-slate-500">Official Feed</span>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
