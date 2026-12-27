"use client";

import React, { useEffect, useState } from "react";
import { CheckCircle2, Cpu, Database, Globe, KeyRound, RefreshCw, ShieldAlert } from "lucide-react";
import { api } from "@/lib/api";
import { useApp } from "@/components/providers/AppProvider";
import type { DataSourceStatus } from "@/lib/types";

export default function SettingsPage() {
  const { language, setLanguage, aiStatus, refreshStatus, toast } = useApp();
  const [sources, setSources] = useState<DataSourceStatus[]>([]);
  const [unit, setUnit] = useState("quintal");
  const [reloading, setReloading] = useState(false);
  const [dataStatus, setDataStatus] = useState<Record<string, any> | null>(null);
  const [ragQuery, setRagQuery] = useState("wheat moisture humidity safe storage");
  const [ragResults, setRagResults] = useState<any[]>([]);
  const [ragMsg, setRagMsg] = useState("");
  const [ragDocs, setRagDocs] = useState<any[]>([]);

  const load = async () => {
    try {
      const [src, prefs, ds, docs] = await Promise.all([
        api.dataSources(),
        api.getSettings(),
        api.dataStatus(),
        api.knowledgeDocs(),
      ]);
      setSources(src);
      setDataStatus(ds);
      setRagDocs(docs?.documents || []);
      if (prefs?.default_unit) setUnit(prefs.default_unit);
    } catch {
      // ignore
    }
  };

  const runRagSearch = async () => {
    if (!ragQuery.trim()) return;
    try {
      const res = await api.knowledgeSearch(ragQuery.trim());
      setRagResults(res.results || []);
      setRagMsg(res.message || "");
    } catch (err: any) {
      toast(err.message, "error");
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleReloadAI = async () => {
    setReloading(true);
    try {
      await api.reloadAI();
      await refreshStatus();
      await load();
      toast("Provider configuration reloaded from .env.", "success");
    } catch (err: any) {
      toast(err.message, "error");
    } finally {
      setReloading(false);
    }
  };

  const handleSaveUnit = async (u: string) => {
    setUnit(u);
    try {
      await api.updateSettings({ default_unit: u });
      toast(`Default unit set to ${u}.`, "success");
    } catch {
      toast(`Unit preference applied locally for this session (global server settings require admin token).`, "info");
    }
  };

  return (
    <div className="space-y-6 max-w-5xl">
      <div>
        <div className="text-xs font-mono uppercase tracking-[0.2em] text-sage-olive font-semibold">
          Configuration & Diagnostics
        </div>
        <h1 className="font-serif text-3xl text-forest mt-1">Settings & Provider Status</h1>
        <p className="text-sm text-forest/65 mt-1">
          Manage language, unit defaults, and inspect real backend connectivity for Gemini AI and data providers.
        </p>
      </div>

      {/* Preferences */}
      <div className="rounded-[24px] glass-v-dashboard p-6 grid sm:grid-cols-3 gap-5">
        <div>
          <label className="text-xs font-mono uppercase text-forest/55 flex items-center gap-1.5 mb-2">
            <Globe className="w-3.5 h-3.5 text-sage-olive" /> Language
          </label>
          <div className="grid grid-cols-2 gap-2">
            <button
              onClick={() => setLanguage("en")}
              className={`py-2.5 rounded-xl text-xs font-semibold border ${language === "en" ? "bg-forest text-gold border-forest" : "bg-ivory-paper border-ivory-line"}`}
            >
              English
            </button>
            <button
              onClick={() => setLanguage("hi")}
              className={`py-2.5 rounded-xl text-xs font-semibold border ${language === "hi" ? "bg-forest text-gold border-forest" : "bg-ivory-paper border-ivory-line"}`}
            >
              हिन्दी (Hindi)
            </button>
          </div>
        </div>
        <div>
          <label className="text-xs font-mono uppercase text-forest/55 mb-2 block">Currency</label>
          <div className="px-4 py-2.5 rounded-xl bg-ivory-paper border border-ivory-line text-sm font-mono font-bold text-forest">
            INR (₹) — Indian Rupee
          </div>
        </div>
        <div>
          <label className="text-xs font-mono uppercase text-forest/55 mb-2 block">Default Commodity Unit</label>
          <select value={unit} onChange={(e) => handleSaveUnit(e.target.value)} className="w-full px-3.5 py-2.5 rounded-xl bg-ivory-paper border border-ivory-line text-sm font-semibold">
            <option value="quintal">Quintal (100 kg)</option>
            <option value="metric_ton">Metric Ton (10 qtl)</option>
            <option value="kg">Kilogram</option>
          </select>
        </div>
      </div>

      {/* Gemini AI Status */}
      <div className="rounded-[24px] glass-v-forest p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-gold/15 border border-gold/30 flex items-center justify-center text-gold">
              <Cpu className="w-5 h-5" />
            </div>
            <div>
              <h2 className="font-bold text-base text-white">Google Gemini AI Provider (Backend Only)</h2>
              <div className="text-xs font-mono text-ivory/65">Model: {aiStatus?.model || "gemini-2.5-flash"}</div>
            </div>
          </div>
          <div className="flex items-center gap-2">
            {aiStatus?.gemini_configured ? (
              <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-sage/25 text-sage-soft border border-sage/40 text-xs font-mono font-bold">
                <CheckCircle2 className="w-3.5 h-3.5" /> CONFIGURED
              </span>
            ) : (
              <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-gold/20 text-gold border border-gold/40 text-xs font-mono font-bold">
                <ShieldAlert className="w-3.5 h-3.5" /> LOCAL FALLBACK MODE
              </span>
            )}
            <button
              onClick={handleReloadAI}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-white/10 hover:bg-white/20 text-xs font-semibold text-white"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${reloading ? "animate-spin" : ""}`} /> Reload .env
            </button>
          </div>
        </div>

        <p className="text-xs text-ivory/80 leading-relaxed">
          API keys are never sent to the browser, stored in the database, or logged. All financial math runs deterministically on the backend regardless of whether Gemini is configured.
        </p>

        {!aiStatus?.gemini_configured && (
          <div className="rounded-xl bg-forest-deep/80 border border-gold/20 p-4 space-y-2">
            <div className="flex items-center gap-2 text-xs font-mono font-semibold text-gold">
              <KeyRound className="w-3.5 h-3.5" /> Optional Setup to Enable Live Gemini Explanations
            </div>
            <ol className="text-xs text-ivory/80 space-y-1 list-decimal pl-5">
              {(aiStatus?.setup_instructions || []).map((line) => (
                <li key={line}>{line.replace(/^\d+\.\s*/, "")}</li>
              ))}
            </ol>
          </div>
        )}
      </div>

      {/* Database, Security & RAG Diagnostics */}
      <div className="grid md:grid-cols-2 gap-5">
        <div className="rounded-[24px] glass-v-dashboard p-6 space-y-2.5 text-xs">
          <div className="type-eyebrow text-sage-olive">Database &amp; Security Posture</div>
          <div className="flex justify-between py-1.5 border-b border-forest/10 font-mono">
            <span className="text-forest/60">Database Engine</span>
            <span className="font-bold text-forest uppercase">{dataStatus?.database?.engine || "—"}</span>
          </div>
          <div className="flex justify-between py-1.5 border-b border-forest/10 font-mono">
            <span className="text-forest/60">Persistent Across Lambdas</span>
            <span className="font-bold text-forest">{dataStatus?.database?.persistent ? "YES" : "NO (Configure PostgreSQL DATABASE_URL)"}</span>
          </div>
          <div className="flex justify-between py-1.5 border-b border-forest/10 font-mono">
            <span className="text-forest/60">Report Label</span>
            <span className="font-bold text-forest">{dataStatus?.report_label || "—"}</span>
          </div>
          <div className="flex justify-between py-1.5 font-mono">
            <span className="text-forest/60">Admin Write Auth</span>
            <span className="font-bold text-forest">{dataStatus?.providers?.admin_key_configured ? "X-Admin-Token ACTIVE" : "LOCKED (no key set)"}</span>
          </div>
        </div>

        <div className="rounded-[24px] glass-v-dashboard p-6 space-y-3">
          <div className="flex items-center justify-between">
            <div className="type-eyebrow text-sage-olive">Domain RAG Index ({ragDocs.length} Official Sources)</div>
          </div>
          <div className="flex gap-2">
            <input
              value={ragQuery}
              onChange={(e) => setRagQuery(e.target.value)}
              placeholder="Search FAO/ICAR/WDRA storage guidance…"
              className="flex-1 px-3 py-2 rounded-xl bg-white/80 border border-forest/10 text-xs outline-none focus:border-forest"
            />
            <button onClick={runRagSearch} className="px-4 py-2 rounded-xl bg-forest text-gold text-xs font-bold hover:bg-forest-soft">
              Search
            </button>
          </div>
          {ragMsg && <div className="text-[11px] font-mono text-forest/65">{ragMsg}</div>}
          <div className="space-y-2 max-h-40 overflow-y-auto">
            {ragResults.map((r, i) => (
              <div key={i} className="rounded-xl bg-white/70 border border-forest/10 p-3 text-xs space-y-1">
                <div className="font-bold text-forest">{r.issuing_org} · <span className="font-mono font-normal text-sage-dark">{r.page_ref}</span></div>
                <p className="text-forest/75 line-clamp-2">{r.passage}</p>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Data Providers Table */}
      <div className="rounded-[24px] glass-v-dashboard overflow-hidden">
        <div className="px-6 py-4 border-b border-ivory-line flex items-center gap-2 font-bold text-sm text-forest">
          <Database className="w-4 h-4 text-sage-olive" /> Connected Data & Tool Providers
        </div>
        <div className="divide-y divide-ivory-line/60">
          {sources.map((s) => (
            <div key={s.key} className="px-6 py-4 flex flex-col sm:flex-row sm:items-center justify-between gap-2">
              <div>
                <div className="font-semibold text-sm text-forest">{s.name}</div>
                <div className="text-xs text-forest/60 mt-0.5">{s.notes}</div>
              </div>
              <div className="flex items-center gap-2 shrink-0">
                <span className="text-[10px] font-mono uppercase px-2 py-0.5 rounded bg-ivory-paper border border-ivory-line text-forest/70">
                  {s.category}
                </span>
                <span className={`text-[10px] font-mono uppercase font-bold px-2.5 py-0.5 rounded-full ${
                  s.mode === "live" ? "bg-sage/25 text-forest" : "bg-gold/25 text-forest"
                }`}>
                  {s.mode}
                </span>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
