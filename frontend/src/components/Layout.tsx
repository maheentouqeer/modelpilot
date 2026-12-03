import React, { useState, useEffect } from 'react';
import { NavLink, Outlet } from 'react-router-dom';
import {
  LayoutDashboard,
  Cpu,
  FlaskConical,
  GitPullRequest,
  History,
  Terminal,
  Settings as SettingsIcon,
  CheckCircle2,
  AlertTriangle,
  Layers,
  Sparkles,
  Menu,
  X,
} from 'lucide-react';
import { api } from '../services/api';
import { Application } from '../types';

export const Layout: React.FC = () => {
  const [app, setApp] = useState<Application | null>(null);
  const [status, setStatus] = useState<{ backend: string; live_mode_available: boolean; gemini_vertex_available: boolean; database: string } | null>(null);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  useEffect(() => {
    loadStatusAndApp();
    const interval = setInterval(loadStatusAndApp, 10000);
    return () => clearInterval(interval);
  }, []);

  const loadStatusAndApp = async () => {
    try {
      const [s, apps] = await Promise.all([api.getStatus(), api.getApplications()]);
      setStatus(s);
      if (apps.length > 0) {
        setApp(apps[0]);
      }
    } catch (e) {
      console.error('Failed to load layout data:', e);
    }
  };

  return (
    <div className="flex h-screen bg-slate-950 text-slate-100 overflow-hidden font-sans">
      {/* Mobile Drawer Backdrop */}
      {mobileMenuOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/70 backdrop-blur-sm md:hidden transition-opacity"
          onClick={() => setMobileMenuOpen(false)}
        />
      )}

      {/* Sidebar (Desktop static, Mobile slide-over) */}
      <aside
        className={`fixed inset-y-0 left-0 z-50 w-64 border-r border-slate-800 bg-slate-900/95 backdrop-blur-md flex flex-col justify-between transition-transform duration-300 md:static md:translate-x-0 ${
          mobileMenuOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div>
          {/* Logo & Mobile Close */}
          <div className="p-6 border-b border-slate-800 flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="w-9 h-9 rounded-xl bg-gradient-to-tr from-indigo-500 to-cyan-400 flex items-center justify-center shadow-lg shadow-indigo-500/20">
                <Layers className="w-5 h-5 text-white" />
              </div>
              <div>
                <h1 className="font-bold text-lg tracking-tight bg-gradient-to-r from-white via-slate-200 to-slate-400 bg-clip-text text-transparent">
                  ModelPilot
                </h1>
                <span className="text-[10px] uppercase font-semibold tracking-wider text-cyan-400 block -mt-1">
                  Autonomous Ops
                </span>
              </div>
            </div>
            <button
              onClick={() => setMobileMenuOpen(false)}
              className="p-1 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 md:hidden"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          {/* Active Application Selector */}
          <div className="px-4 py-3 mx-3 my-4 rounded-xl bg-slate-800/40 border border-slate-700/50">
            <div className="flex items-center justify-between text-xs text-slate-400 mb-1">
              <span>Managed Application</span>
              <span className="inline-flex items-center gap-1 text-[10px] bg-emerald-500/10 text-emerald-400 px-1.5 py-0.5 rounded font-medium border border-emerald-500/20">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse"></span>
                ACTIVE
              </span>
            </div>
            <div className="font-semibold text-sm truncate text-white">
              {app?.name || 'PixelForge AI'}
            </div>
            <div className="text-[11px] text-slate-400 flex items-center justify-between mt-1">
              <span>Active Model:</span>
              <span className="text-cyan-300 font-medium truncate max-w-[120px]">
                {app?.active_model_name || 'Loading...'}
              </span>
            </div>
          </div>

          {/* Navigation */}
          <nav className="px-3 space-y-1">
            <NavLink
              to="/"
              onClick={() => setMobileMenuOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all ${
                  isActive
                    ? 'bg-indigo-600/20 text-indigo-300 border border-indigo-500/30'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/40'
                }`
              }
            >
              <LayoutDashboard className="w-4 h-4" />
              Command Center
            </NavLink>

            <NavLink
              to="/models"
              onClick={() => setMobileMenuOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all ${
                  isActive
                    ? 'bg-indigo-600/20 text-indigo-300 border border-indigo-500/30'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/40'
                }`
              }
            >
              <Cpu className="w-4 h-4" />
              Model Intelligence
            </NavLink>

            <NavLink
              to="/evaluations"
              onClick={() => setMobileMenuOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all ${
                  isActive
                    ? 'bg-indigo-600/20 text-indigo-300 border border-indigo-500/30'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/40'
                }`
              }
            >
              <FlaskConical className="w-4 h-4" />
              Evaluation Lab
            </NavLink>

            <NavLink
              to="/proposals"
              onClick={() => setMobileMenuOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all ${
                  isActive
                    ? 'bg-indigo-600/20 text-indigo-300 border border-indigo-500/30'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/40'
                }`
              }
            >
              <GitPullRequest className="w-4 h-4" />
              Migration & Proposals
            </NavLink>

            <NavLink
              to="/playground"
              onClick={() => setMobileMenuOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all ${
                  isActive
                    ? 'bg-indigo-600/20 text-indigo-300 border border-indigo-500/30'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/40'
                }`
              }
            >
              <Terminal className="w-4 h-4" />
              App Demo Sandbox
            </NavLink>

            <NavLink
              to="/activity"
              onClick={() => setMobileMenuOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all ${
                  isActive
                    ? 'bg-indigo-600/20 text-indigo-300 border border-indigo-500/30'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/40'
                }`
              }
            >
              <History className="w-4 h-4" />
              Activity & Audit Log
            </NavLink>

            <NavLink
              to="/settings"
              onClick={() => setMobileMenuOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all ${
                  isActive
                    ? 'bg-indigo-600/20 text-indigo-300 border border-indigo-500/30'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/40'
                }`
              }
            >
              <SettingsIcon className="w-4 h-4" />
              Settings & Policies
            </NavLink>
          </nav>
        </div>

        {/* Runtime Diagnostics Footer */}
        <div className="p-4 border-t border-slate-800/80 bg-slate-900/30 text-xs">
          <div className="flex items-center justify-between mb-2">
            <span className="text-slate-400 font-medium">Orchestrator:</span>
            <span className="inline-flex items-center gap-1 font-semibold text-indigo-400">
              <Sparkles className="w-3 h-3" />
              Google ADK
            </span>
          </div>

          <div className="flex items-center justify-between mb-2">
            <span className="text-slate-400">Vertex AI Gemini:</span>
            <span className={`text-[11px] font-medium ${status?.gemini_vertex_available ? 'text-emerald-400' : 'text-amber-400'}`}>
              {status?.gemini_vertex_available ? 'LIVE' : 'DEMO MODE'}
            </span>
          </div>

          <div className="flex items-center justify-between">
            <span className="text-slate-400">OpenRouter:</span>
            <span className={`text-[11px] font-medium ${status?.live_mode_available ? 'text-emerald-400' : 'text-amber-400'}`}>
              {status?.live_mode_available ? 'LIVE' : 'DEMO MODE'}
            </span>
          </div>
        </div>
      </aside>

      {/* Main Content Area */}
      <main className="flex-1 flex flex-col overflow-hidden bg-slate-950">
        {/* Top Header / Mode Banner */}
        <header className="h-14 border-b border-slate-800/80 bg-slate-900/40 px-4 md:px-6 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileMenuOpen(true)}
              className="p-1.5 -ml-1 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 md:hidden"
              aria-label="Open navigation menu"
            >
              <Menu className="w-5 h-5" />
            </button>
            <span className="text-xs uppercase font-bold tracking-wider text-slate-400">
              DevFest Pakistan 2026
            </span>
            <span className="text-slate-600 hidden sm:inline">•</span>
            <span className="text-xs font-medium text-slate-300 hidden sm:inline">
              Agents of Change Track
            </span>
          </div>

          <div className="flex items-center gap-3">
            {!status?.live_mode_available ? (
              <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-amber-500/10 text-amber-300 border border-amber-500/20">
                <AlertTriangle className="w-3.5 h-3.5" />
                SAMPLE / DEMO MODE ACTIVE
              </span>
            ) : (
              <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                <CheckCircle2 className="w-3.5 h-3.5" />
                LIVE PROVIDER CONNECTED
              </span>
            )}
          </div>
        </header>

        {/* Page Content Viewport */}
        <div className="flex-1 overflow-y-auto p-4 md:p-6">
          <Outlet context={{ app, refreshApp: loadStatusAndApp }} />
        </div>
      </main>
    </div>
  );
};
