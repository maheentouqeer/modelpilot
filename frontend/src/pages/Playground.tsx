import React, { useState, useEffect } from 'react';
import { 
  Play, Bot, Sparkles, Send, RefreshCw, Cpu, Gauge, Zap, DollarSign,
  Code, Eye, CheckCircle2, AlertCircle
} from 'lucide-react';
import { api } from '../services/api';
import { Application, ChatResponse } from '../types';

interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  modelUsed?: string;
  latencyMs?: number;
  tokens?: { prompt: number; completion: number; total: number };
  costUsd?: number;
  provider?: string;
  isLive?: boolean;
}

const SAMPLE_PROMPTS = [
  {
    title: 'Landing Page Hero',
    category: 'Website Content',
    text: 'Generate a modern, high-converting hero section for an AI-powered automated video editing SaaS called QuickCut AI. Include headline, subheadline, primary CTA, and social proof snippet.'
  },
  {
    title: 'Pricing Card Component',
    category: 'HTML & Tailwind',
    text: 'Write a clean HTML pricing card component using Tailwind CSS with dark mode support. Highlight a "Pro" plan at $49/mo with 5 bullet points and a pulsing badge.'
  },
  {
    title: 'Next.js API Handler',
    category: 'Code Debugging',
    text: 'Here is a failing Next.js Route Handler for handling Stripe webhooks: \nexport async function POST(req) { const data = await req.json(); ... }\nIdentify why signature verification fails with raw body requirements and provide the corrected code.'
  },
  {
    title: 'Support Response (Urdu)',
    category: 'Multilingual Support',
    text: 'A customer wrote: "Mera domain connect nahi ho raha DNS propagation error aa raha hai." Write an empathetic, clear step-by-step troubleshooting response in Roman Urdu.'
  }
];

export const Playground: React.FC = () => {
  const [app, setApp] = useState<Application | null>(null);
  const [loading, setLoading] = useState(true);
  const [inputPrompt, setInputPrompt] = useState('');
  const [sending, setSending] = useState(false);
  const [messages, setMessages] = useState<Message[]>([]);

  const loadApp = async () => {
    try {
      setLoading(true);
      const apps = await api.getApplications();
      if (apps.length > 0) {
        setApp(apps[0]);
      }
    } catch (err) {
      console.error('Failed to load application:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadApp();
  }, []);

  const handleSend = async (textToSend?: string) => {
    const prompt = (textToSend || inputPrompt).trim();
    if (!prompt || !app) return;

    const userMessage: Message = {
      id: Math.random().toString(),
      role: 'user',
      content: prompt
    };

    setMessages(prev => [...prev, userMessage]);
    if (!textToSend) setInputPrompt('');
    setSending(true);

    try {
      const response = await api.sendPlaygroundChat(app.id, prompt);
      const assistantMessage: Message = {
        id: Math.random().toString(),
        role: 'assistant',
        content: response.response_text,
        modelUsed: response.model_id,
        latencyMs: response.latency_ms,
        tokens: {
          prompt: response.input_tokens || 0,
          completion: response.output_tokens || 0,
          total: (response.input_tokens || 0) + (response.output_tokens || 0)
        },
        costUsd: response.measured_cost,
        isLive: response.is_live
      };
      setMessages(prev => [...prev, assistantMessage]);
    } catch (err: any) {
      const errorMessage: Message = {
        id: Math.random().toString(),
        role: 'assistant',
        content: `Error: ${err.message || 'Failed to generate response from active model.'}`
      };
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header & Active Model Indicator */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-white flex items-center gap-2">
            <Play className="h-6 w-6 text-cyan-400 fill-cyan-400" />
            PixelForge AI Playground
          </h1>
          <p className="text-sm text-slate-400 mt-1">
            Live interactive sandbox testing the currently active model managed by ModelPilot
          </p>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={loadApp}
            className="p-2 text-slate-400 hover:text-slate-200 rounded-lg hover:bg-slate-800 cursor-pointer"
            title="Refresh app configuration"
          >
            <RefreshCw className="h-4 w-4" />
          </button>

          <div className="flex items-center gap-2 px-3.5 py-1.5 rounded-lg bg-emerald-500/10 border border-emerald-500/30">
            <span className="relative flex h-2.5 w-2.5">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
              <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-emerald-500"></span>
            </span>
            <div className="text-xs">
              <span className="text-slate-400">Active Model: </span>
              <span className="font-mono font-bold text-emerald-300">
                {app?.active_model_name || app?.active_model_id || 'Loading...'}
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Main Grid: Chat / Test Prompts */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column: Sample Workload Prompts */}
        <div className="lg:col-span-1 space-y-4">
          <div className="bg-slate-900/50 border border-slate-800 rounded-xl p-5 shadow-xs">
            <h2 className="text-sm font-bold text-white flex items-center gap-2 mb-1">
              <Sparkles className="h-4 w-4 text-cyan-400" />
              Quick Test Workload
            </h2>
            <p className="text-xs text-slate-400 mb-4">
              Click any realistic PixelForge AI prompt to test the currently active model in real-time.
            </p>

            <div className="space-y-3">
              {SAMPLE_PROMPTS.map((p, idx) => (
                <button
                  key={idx}
                  onClick={() => handleSend(p.text)}
                  disabled={sending}
                  className="w-full text-left p-3 rounded-lg border border-slate-800 bg-slate-950/40 hover:bg-slate-800 hover:border-slate-700 transition-all group cursor-pointer"
                >
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-xs font-semibold text-slate-200 group-hover:text-cyan-300">
                      {p.title}
                    </span>
                    <span className="text-[10px] font-medium bg-slate-800 px-2 py-0.5 rounded border border-slate-700 text-slate-400">
                      {p.category}
                    </span>
                  </div>
                  <p className="text-xs text-slate-400 line-clamp-2 leading-relaxed">
                    {p.text}
                  </p>
                </button>
              ))}
            </div>
          </div>

          {/* Model info card */}
          <div className="bg-cyan-950/20 border border-cyan-500/20 rounded-xl p-5 text-xs text-slate-300 space-y-2">
            <h3 className="font-bold flex items-center gap-1.5 text-cyan-300">
              <Cpu className="h-4 w-4 text-cyan-400" />
              Configuration Isolation
            </h3>
            <p className="text-slate-400 leading-relaxed">
              When you approve a migration or trigger a rollback in ModelPilot, this playground immediately invokes the new model ID on the next prompt with zero restart needed.
            </p>
          </div>
        </div>

        {/* Right Column: Interactive Chat Interface */}
        <div className="lg:col-span-2 flex flex-col bg-slate-900/50 border border-slate-800 rounded-xl shadow-xs overflow-hidden h-[680px]">
          {/* Messages Area */}
          <div className="flex-1 p-6 overflow-y-auto space-y-6">
            {messages.length === 0 ? (
              <div className="h-full flex flex-col items-center justify-center text-center p-8">
                <Bot className="h-12 w-12 text-slate-600 mb-3" />
                <h3 className="text-base font-semibold text-slate-200">
                  Ready to test PixelForge AI
                </h3>
                <p className="text-xs text-slate-400 max-w-sm mt-1">
                  Type a custom prompt below or select a sample prompt from the left panel to test output quality, latency, token usage, and inference cost.
                </p>
              </div>
            ) : (
              messages.map((msg) => (
                <div 
                  key={msg.id}
                  className={`flex flex-col ${msg.role === 'user' ? 'items-end' : 'items-start'}`}
                >
                  <div className={`max-w-[85%] rounded-xl p-4 text-sm ${
                    msg.role === 'user'
                      ? 'bg-cyan-600 text-white shadow-md'
                      : 'bg-slate-950/60 text-slate-200 border border-slate-800 shadow-md'
                  }`}>
                    {msg.role === 'assistant' && (
                      <div className="flex flex-wrap items-center gap-2 mb-2 pb-2 border-b border-slate-800 text-[11px]">
                        <span className="font-mono font-bold text-cyan-300 bg-cyan-950/60 px-2 py-0.5 rounded border border-cyan-500/30 flex items-center gap-1">
                          <Cpu className="h-3 w-3" />
                          {msg.modelUsed || app?.active_model_id}
                        </span>

                        {msg.latencyMs && (
                          <span className="text-slate-400 flex items-center gap-0.5">
                            <Gauge className="h-3 w-3 text-amber-400" />
                            {msg.latencyMs} ms
                          </span>
                        )}

                        {msg.tokens && (
                          <span className="text-slate-400 flex items-center gap-0.5">
                            <Zap className="h-3 w-3 text-indigo-400" />
                            {msg.tokens.total} toks ({msg.tokens.prompt} in / {msg.tokens.completion} out)
                          </span>
                        )}

                        {msg.costUsd !== undefined && (
                          <span className="text-emerald-300 font-semibold flex items-center gap-0.5 bg-emerald-500/10 px-1.5 py-0.2 rounded border border-emerald-500/20">
                            <DollarSign className="h-3 w-3" />
                            ${msg.costUsd.toFixed(6)}
                          </span>
                        )}

                        {msg.isLive ? (
                          <span className="bg-emerald-500/20 text-emerald-300 font-semibold px-1.5 py-0.5 rounded text-[10px] border border-emerald-500/30">
                            LIVE
                          </span>
                        ) : (
                          <span className="bg-amber-500/20 text-amber-300 font-semibold px-1.5 py-0.5 rounded text-[10px] border border-amber-500/30">
                            DEMO
                          </span>
                        )}
                      </div>
                    )}

                    <div className="whitespace-pre-wrap font-sans leading-relaxed text-xs sm:text-sm">
                      {msg.content}
                    </div>
                  </div>
                </div>
              ))
            )}

            {sending && (
              <div className="flex items-center gap-2 p-3 bg-slate-800/60 rounded-lg border border-slate-700 w-fit text-xs text-slate-300">
                <RefreshCw className="h-4 w-4 animate-spin text-cyan-400" />
                <span>Generating response with <strong>{app?.active_model_id}</strong>...</span>
              </div>
            )}
          </div>

          {/* Input Bar */}
          <div className="p-4 bg-slate-950/60 border-t border-slate-800">
            <form
              onSubmit={(e) => {
                e.preventDefault();
                handleSend();
              }}
              className="flex items-center gap-2"
            >
              <input
                type="text"
                value={inputPrompt}
                onChange={(e) => setInputPrompt(e.target.value)}
                placeholder="Ask PixelForge AI to write code, debug, or generate website content..."
                disabled={sending}
                className="flex-1 px-4 py-2.5 text-sm bg-slate-900 border border-slate-700 text-white rounded-lg focus:outline-hidden focus:ring-2 focus:ring-cyan-500 focus:border-cyan-500 placeholder-slate-500"
              />
              <button
                type="submit"
                disabled={sending || !inputPrompt.trim()}
                className="px-4 py-2.5 bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-bold rounded-lg disabled:opacity-50 disabled:cursor-not-allowed transition-colors flex items-center gap-1.5 text-sm shadow-xs cursor-pointer"
              >
                <Send className="h-4 w-4" />
                <span>Send</span>
              </button>
            </form>
          </div>
        </div>
      </div>
    </div>
  );
};
