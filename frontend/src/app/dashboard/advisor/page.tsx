"use client";

import React, { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import {
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  Bot,
  Calculator,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Download,
  Loader2,
  MapPin,
  ShieldCheck,
  Sparkles,
  Store,
  TrendingUp,
  Truck,
  Warehouse,
} from "lucide-react";
import { api, streamAnalysis } from "@/lib/api";
import { useApp } from "@/components/providers/AppProvider";
import { ExpenseBreakdownChart, ForecastFanChart, StrategyComparisonChart } from "@/components/charts/Charts";
import { formatINR, formatSignedINR, riskBadgeStyles } from "@/lib/utils";
import type {
  AgentExecutionLog,
  AnalysisDetail,
  AnalysisRequestPayload,
  Crop,
  Mandi,
  StorageType,
  UnitType,
} from "@/lib/types";

const AGENT_DEFS = [
  { id: "agent_01_mandi_price", order: 1, name: "Mandi Price Intelligence Agent", icon: Store, desc: "Compares live/demo mandi prices & spreads." },
  { id: "agent_02_forecasting", order: 2, name: "Price Forecasting Agent", icon: TrendingUp, desc: "Projects horizon range & backtests MAE." },
  { id: "agent_03_logistics", order: 3, name: "Logistics Cost Agent", icon: Truck, desc: "Computes distance, vehicles, freight & toll." },
  { id: "agent_04_storage_risk", order: 4, name: "Storage Risk Agent", icon: Warehouse, desc: "Evaluates storage fee, loss % & weather." },
  { id: "agent_05_profitability", order: 5, name: "Profitability Analysis Agent", icon: Calculator, desc: "Runs deterministic Decimal calculations." },
  { id: "agent_06_selling_strategy", order: 6, name: "Selling Strategy Agent", icon: Sparkles, desc: "Synthesizes explainable recommendation." },
];

const STEPS = [
  "Crop",
  "Quantity",
  "Origin",
  "Markets",
  "Storage",
  "Logistics",
  "Confirm",
];

function AdvisorInner() {
  const params = useSearchParams();
  const { language, toast } = useApp();

  const [crops, setCrops] = useState<Crop[]>([]);
  const [mandis, setMandis] = useState<Mandi[]>([]);
  const [step, setStep] = useState(0);

  // 7-step form state
  const [cropCode, setCropCode] = useState(params.get("crop") || "wheat");
  const [quantity, setQuantity] = useState<number>(Number(params.get("qty")) || 100);
  const [unit, setUnit] = useState<UnitType>("quintal");
  const [originLocation, setOriginLocation] = useState("Sanwer, Indore District, MP");
  const [localMandi, setLocalMandi] = useState("indore");
  const [destMandi, setDestMandi] = useState("azadpur");
  const [storageDays, setStorageDays] = useState(30);
  const [storageType, setStorageType] = useState<StorageType>("warehouse");
  const [customStorageCost, setCustomStorageCost] = useState<string>("");
  const [userTransportQuote, setUserTransportQuote] = useState<string>("");
  const [riskTolerance, setRiskTolerance] = useState<"conservative" | "balanced" | "growth">("balanced");

  // Live SSE execution state
  const [running, setRunning] = useState(false);
  const [liveLogs, setLiveLogs] = useState<Record<string, Partial<AgentExecutionLog>>>({});
  const [result, setResult] = useState<AnalysisDetail | null>(null);
  const [showTechLog, setShowTechLog] = useState(false);
  const [confirming, setConfirming] = useState(false);

  useEffect(() => {
    Promise.all([api.commodities(), api.markets()])
      .then(([c, m]) => {
        setCrops(c);
        setMandis(m);
      })
      .catch(() => {});
  }, []);

  // Reopen existing saved analysis if `?id=...` query param present
  useEffect(() => {
    const existingId = params.get("id");
    if (existingId) {
      api
        .getAnalysis(existingId)
        .then((data) => {
          setResult(data);
          const mapped: Record<string, Partial<AgentExecutionLog>> = {};
          data.agent_logs.forEach((l) => {
            mapped[l.agent_id] = l;
          });
          setLiveLogs(mapped);
        })
        .catch((err) => toast(err.message, "error"));
    }
  }, [params, toast]);

  const handleRun = async () => {
    setRunning(true);
    setResult(null);
    const initialMap: Record<string, Partial<AgentExecutionLog>> = {};
    AGENT_DEFS.forEach((a) => {
      initialMap[a.id] = { agent_id: a.id, agent_name: a.name, step_order: a.order, status: "queued" };
    });
    setLiveLogs(initialMap);

    const payload: AnalysisRequestPayload = {
      crop_code: cropCode,
      quantity: Math.max(0.1, Number(quantity) || 100),
      unit,
      origin_location: originLocation.trim() || "Indore, MP",
      local_mandi_code: localMandi,
      destination_mandi_code: destMandi === "auto" ? null : destMandi,
      storage_days: storageDays,
      storage_type: storageType,
      user_transport_quote_inr: userTransportQuote ? Number(userTransportQuote) : null,
      custom_storage_cost_per_q_month: customStorageCost ? Number(customStorageCost) : null,
      risk_tolerance: riskTolerance,
      language,
    };

    try {
      let completedUid: string | null = null;
      await streamAnalysis(payload, (evt) => {
        if (evt.event === "agent_started") {
          const { agent_id } = evt.data;
          setLiveLogs((prev) => ({
            ...prev,
            [agent_id]: { ...prev[agent_id], status: "running" },
          }));
        } else if (evt.event === "agent_completed") {
          const log = evt.data as AgentExecutionLog;
          setLiveLogs((prev) => ({ ...prev, [log.agent_id]: log }));
        } else if (evt.event === "completed") {
          completedUid = evt.data.analysis_uid;
        } else if (evt.event === "error") {
          toast(evt.data.message || "Agent execution error", "error");
        }
      });

      if (completedUid) {
        const detail = await api.getAnalysis(completedUid);
        setResult(detail);
        toast("All 6 AI agents completed successfully.", "success");
      }
    } catch (err: any) {
      toast(err.message || "Failed to execute analysis.", "error");
    } finally {
      setRunning(false);
    }
  };

  const handleConfirm = async () => {
    if (!result) return;
    setConfirming(true);
    try {
      await api.confirmDecision(result.analysis_uid);
      setResult({ ...result, farmer_confirmed: true });
      toast("Selling decision confirmed and recorded.", "success");
    } catch (err: any) {
      toast(err.message, "error");
    } finally {
      setConfirming(false);
    }
  };

  const selectedCropObj = crops.find((c) => c.code === cropCode);
  const rec = result?.recommendation_payload;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-3">
        <div>
          <div className="text-xs font-mono uppercase tracking-[0.2em] text-sage-olive font-semibold">
            HARVESTIQ AI Orchestrator · LangGraph
          </div>
          <h1 className="font-serif text-3xl text-forest mt-1">AI Selling Advisor</h1>
          <p className="text-sm text-forest/65 mt-1">
            Configure your harvest in 7 quick steps and watch all six specialized agents evaluate your selling strategies live.
          </p>
        </div>
        {result && (
          <div className="flex items-center gap-2">
            <a
              href={api.reportPdfUrl(result.analysis_uid)}
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-forest text-ivory-paper text-xs font-semibold hover:bg-forest-soft transition-colors"
            >
              <Download className="w-4 h-4 text-gold" /> Export PDF Report
            </a>
            <button
              onClick={() => {
                setResult(null);
                setLiveLogs({});
                setStep(0);
              }}
              className="px-4 py-2.5 rounded-xl border border-ivory-line bg-white text-xs font-semibold text-forest hover:bg-ivory-paper"
            >
              New Analysis
            </button>
          </div>
        )}
      </div>

      {/* 7-Step Wizard (shown when not viewing completed result, or compact toggle) */}
      {!result && !running && (
        <div className="rounded-[26px] glass-v-dashboard overflow-hidden">
          {/* Step Progress Bar */}
          <div className="px-6 py-4 bg-ivory-paper/80 border-b border-ivory-line flex items-center justify-between gap-2 overflow-x-auto">
            {STEPS.map((label, idx) => {
              const active = step === idx;
              const done = step > idx;
              return (
                <button
                  key={label}
                  onClick={() => setStep(idx)}
                  className={`flex items-center gap-2 text-xs font-semibold px-3 py-1.5 rounded-full whitespace-nowrap transition-all ${
                    active
                      ? "bg-forest text-gold"
                      : done
                        ? "bg-sage/25 text-forest"
                        : "text-forest/50 hover:text-forest"
                  }`}
                >
                  <span className="font-mono text-[10px]">{idx + 1}</span>
                  <span>{label}</span>
                </button>
              );
            })}
          </div>

          <div className="p-6 sm:p-8 min-h-[260px]">
            {step === 0 && (
              <div className="space-y-4">
                <h2 className="font-serif text-2xl text-forest">Step 1 — Select your harvested crop</h2>
                <div className="grid sm:grid-cols-2 lg:grid-cols-5 gap-3">
                  {crops.map((c) => {
                    const active = cropCode === c.code;
                    return (
                      <button
                        key={c.code}
                        onClick={() => setCropCode(c.code)}
                        className={`p-4 rounded-2xl border text-left transition-all ${
                          active ? "bg-forest text-ivory-paper border-gold shadow-card-hover" : "bg-ivory-paper/50 border-ivory-line hover:border-sage"
                        }`}
                      >
                        <div className={`text-sm font-bold ${active ? "text-gold" : "text-forest"}`}>{c.name}</div>
                        <div className={`text-xs ${active ? "text-ivory/80" : "text-forest/60"}`}>{c.name_hi}</div>
                        <div className={`mt-3 text-[10px] font-mono uppercase ${active ? "text-sage-soft" : "text-forest/50"}`}>
                          {c.typical_season} · {c.perishability} risk
                        </div>
                        {c.msp_inr_per_quintal && (
                          <div className={`text-[11px] font-mono mt-1 ${active ? "text-white" : "text-forest/75"}`}>
                            MSP {formatINR(c.msp_inr_per_quintal)}
                          </div>
                        )}
                      </button>
                    );
                  })}
                </div>
              </div>
            )}

            {step === 1 && (
              <div className="max-w-xl space-y-5">
                <h2 className="font-serif text-2xl text-forest">Step 2 — Enter harvest quantity</h2>
                <div className="grid sm:grid-cols-3 gap-4">
                  <div className="sm:col-span-2">
                    <label className="block text-xs font-mono uppercase text-forest/60 mb-1.5">Quantity</label>
                    <input
                      type="number"
                      min={1}
                      max={100000}
                      value={quantity}
                      onChange={(e) => setQuantity(Number(e.target.value))}
                      className="w-full px-4 py-3 rounded-xl bg-ivory-paper border border-ivory-line text-lg font-mono font-bold text-forest outline-none focus:border-forest"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-mono uppercase text-forest/60 mb-1.5">Unit</label>
                    <select
                      value={unit}
                      onChange={(e) => setUnit(e.target.value as UnitType)}
                      className="w-full px-4 py-3.5 rounded-xl bg-ivory-paper border border-ivory-line text-sm font-semibold text-forest outline-none focus:border-forest"
                    >
                      <option value="quintal">Quintals (100 kg)</option>
                      <option value="metric_ton">Metric Tons</option>
                      <option value="kg">Kilograms</option>
                    </select>
                  </div>
                </div>
                <div className="flex flex-wrap gap-2">
                  {[25, 50, 100, 200, 500].map((q) => (
                    <button
                      key={q}
                      onClick={() => {
                        setQuantity(q);
                        setUnit("quintal");
                      }}
                      className="px-3 py-1.5 rounded-full text-xs font-mono border border-ivory-line bg-ivory-paper hover:border-forest transition-colors"
                    >
                      {q} qtl
                    </button>
                  ))}
                </div>
              </div>
            )}

            {step === 2 && (
              <div className="max-w-xl space-y-4">
                <h2 className="font-serif text-2xl text-forest">Step 3 — Farmer origin location</h2>
                <div>
                  <label className="block text-xs font-mono uppercase text-forest/60 mb-1.5">Village / Tehsil / District</label>
                  <div className="relative">
                    <MapPin className="w-4 h-4 text-sage-olive absolute left-3.5 top-1/2 -translate-y-1/2" />
                    <input
                      value={originLocation}
                      onChange={(e) => setOriginLocation(e.target.value)}
                      placeholder="e.g., Sanwer, Indore District, MP"
                      className="w-full pl-10 pr-4 py-3 rounded-xl bg-ivory-paper border border-ivory-line text-sm text-forest outline-none focus:border-forest"
                    />
                  </div>
                </div>
                <p className="text-xs text-forest/60">
                  Used transparently in logs, reports, and risk context. Mandi coordinates determine inter-mandi road distance estimates.
                </p>
              </div>
            )}

            {step === 3 && (
              <div className="max-w-2xl space-y-5">
                <h2 className="font-serif text-2xl text-forest">Step 4 — Select local & alternative mandi</h2>
                <div className="grid sm:grid-cols-2 gap-5">
                  <div>
                    <label className="block text-xs font-mono uppercase text-forest/60 mb-1.5">Local Mandi (Immediate / Storage)</label>
                    <select
                      value={localMandi}
                      onChange={(e) => setLocalMandi(e.target.value)}
                      className="w-full px-4 py-3 rounded-xl bg-ivory-paper border border-ivory-line text-sm font-medium outline-none focus:border-forest"
                    >
                      {mandis.map((m) => (
                        <option key={m.code} value={m.code}>
                          {m.name} ({m.state})
                        </option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs font-mono uppercase text-forest/60 mb-1.5">Alternative Destination Mandi</label>
                    <select
                      value={destMandi}
                      onChange={(e) => setDestMandi(e.target.value)}
                      className="w-full px-4 py-3 rounded-xl bg-ivory-paper border border-ivory-line text-sm font-medium outline-none focus:border-forest"
                    >
                      <option value="auto">Auto-select highest spread mandi</option>
                      {mandis
                        .filter((m) => m.code !== localMandi)
                        .map((m) => (
                          <option key={m.code} value={m.code}>
                            {m.name} ({m.state})
                          </option>
                        ))}
                    </select>
                  </div>
                </div>
              </div>
            )}

            {step === 4 && (
              <div className="max-w-2xl space-y-5">
                <h2 className="font-serif text-2xl text-forest">Step 5 — Storage preferences</h2>
                <div>
                  <div className="flex justify-between text-xs font-mono mb-2">
                    <span className="text-forest/60 uppercase">Planned Storage Duration</span>
                    <span className="font-bold text-forest">{storageDays} days</span>
                  </div>
                  <input
                    type="range"
                    min={7}
                    max={150}
                    step={1}
                    value={storageDays}
                    onChange={(e) => setStorageDays(Number(e.target.value))}
                    className="hiq-slider"
                  />
                </div>
                <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3">
                  {(
                    [
                      ["warehouse", "Dry Warehouse", "WDRA benchmark"],
                      ["ambient", "On-Farm Ambient", "Lower fee, higher loss"],
                      ["hermetic", "Hermetic Bags", "Very low grain loss"],
                      ["cold_storage", "Cold Storage", "Best for perishables"],
                    ] as const
                  ).map(([val, title, sub]) => (
                    <button
                      key={val}
                      onClick={() => setStorageType(val)}
                      className={`p-3.5 rounded-xl border text-left transition-all ${
                        storageType === val ? "bg-forest text-ivory-paper border-gold" : "bg-ivory-paper/50 border-ivory-line hover:border-sage"
                      }`}
                    >
                      <div className="text-xs font-bold">{title}</div>
                      <div className={`text-[11px] mt-1 ${storageType === val ? "text-ivory/70" : "text-forest/60"}`}>{sub}</div>
                    </button>
                  ))}
                </div>
                <div className="max-w-xs">
                  <label className="block text-xs font-mono uppercase text-forest/60 mb-1.5">
                    Custom Storage Fee (Optional, ₹/qtl/mo)
                  </label>
                  <input
                    type="number"
                    min={0}
                    value={customStorageCost}
                    onChange={(e) => setCustomStorageCost(e.target.value)}
                    placeholder="Leave blank for reference rate"
                    className="w-full px-3.5 py-2.5 rounded-xl bg-ivory-paper border border-ivory-line text-sm outline-none focus:border-forest"
                  />
                </div>
              </div>
            )}

            {step === 5 && (
              <div className="max-w-2xl space-y-5">
                <h2 className="font-serif text-2xl text-forest">Step 6 — Transportation & risk profile</h2>
                <div className="grid sm:grid-cols-2 gap-5">
                  <div>
                    <label className="block text-xs font-mono uppercase text-forest/60 mb-1.5">
                      Custom Transporter Quote (Optional, INR)
                    </label>
                    <input
                      type="number"
                      min={0}
                      value={userTransportQuote}
                      onChange={(e) => setUserTransportQuote(e.target.value)}
                      placeholder="Auto-estimate via Agent 03"
                      className="w-full px-4 py-3 rounded-xl bg-ivory-paper border border-ivory-line text-sm outline-none focus:border-forest"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-mono uppercase text-forest/60 mb-1.5">Risk Tolerance</label>
                    <div className="grid grid-cols-3 gap-2">
                      {(["conservative", "balanced", "growth"] as const).map((rt) => (
                        <button
                          key={rt}
                          onClick={() => setRiskTolerance(rt)}
                          className={`py-3 rounded-xl text-xs font-semibold capitalize border transition-all ${
                            riskTolerance === rt ? "bg-forest text-gold border-forest" : "bg-ivory-paper border-ivory-line text-forest/75"
                          }`}
                        >
                          {rt}
                        </button>
                      ))}
                    </div>
                  </div>
                </div>
              </div>
            )}

            {step === 6 && (
              <div className="space-y-5">
                <h2 className="font-serif text-2xl text-forest">Step 7 — Confirm analysis parameters</h2>
                <div className="grid sm:grid-cols-3 gap-4 text-sm">
                  <div className="rounded-xl bg-ivory-paper border border-ivory-line p-4">
                    <div className="text-[11px] font-mono text-forest/55 uppercase">Harvest</div>
                    <div className="font-bold text-forest mt-1">
                      {quantity} {unit} · {selectedCropObj?.name || cropCode}
                    </div>
                  </div>
                  <div className="rounded-xl bg-ivory-paper border border-ivory-line p-4">
                    <div className="text-[11px] font-mono text-forest/55 uppercase">Markets</div>
                    <div className="font-bold text-forest mt-1">
                      {localMandi.toUpperCase()} → {destMandi === "auto" ? "Auto-select" : destMandi.toUpperCase()}
                    </div>
                  </div>
                  <div className="rounded-xl bg-ivory-paper border border-ivory-line p-4">
                    <div className="text-[11px] font-mono text-forest/55 uppercase">Storage & Risk</div>
                    <div className="font-bold text-forest mt-1 capitalize">
                      {storageDays}d {storageType.replace("_", " ")} · {riskTolerance}
                    </div>
                  </div>
                </div>
                <div className="rounded-xl bg-gold/15 border border-gold/40 px-4 py-3 text-xs text-forest">
                  Clicking <strong>Run 6-Agent Orchestrator</strong> executes our real LangGraph workflow in parallel,
                  streams each agent&rsquo;s completion live, persists the record, and generates a PDF-ready report.
                </div>
              </div>
            )}
          </div>

          <div className="px-6 py-4 bg-ivory-paper/50 border-t border-ivory-line flex items-center justify-between">
            <button
              onClick={() => setStep((s) => Math.max(0, s - 1))}
              disabled={step === 0}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl border border-ivory-line bg-white text-xs font-semibold text-forest disabled:opacity-40"
            >
              <ArrowLeft className="w-3.5 h-3.5" /> Back
            </button>

            <div className="flex items-center gap-3">
              {step < STEPS.length - 1 ? (
                <>
                  <button
                    onClick={handleRun}
                    className="hidden sm:inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-semibold text-sage-olive hover:text-forest"
                  >
                    Skip & Run Now
                  </button>
                  <button
                    onClick={() => setStep((s) => Math.min(STEPS.length - 1, s + 1))}
                    className="inline-flex items-center gap-1.5 px-5 py-2.5 rounded-xl bg-forest text-ivory-paper text-xs font-semibold hover:bg-forest-soft"
                  >
                    Continue <ArrowRight className="w-3.5 h-3.5 text-gold" />
                  </button>
                </>
              ) : (
                <button
                  onClick={handleRun}
                  className="inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-gold text-forest text-sm font-bold hover:bg-gold-light shadow-gold transition-all"
                >
                  <Bot className="w-4 h-4" /> Run 6-Agent Orchestrator
                </button>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Live Multi-Agent Execution Panel */}
      {(running || Object.keys(liveLogs).length > 0) && (
        <div className="rounded-[26px] glass-v-obsidian p-6">
          <div className="flex flex-wrap items-center justify-between gap-3 mb-5">
            <div>
              <div className="text-[11px] font-mono uppercase tracking-[0.2em] text-gold flex items-center gap-2">
                {running ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <CheckCircle2 className="w-3.5 h-3.5 text-sage-soft" />}
                <span>{running ? "Executing LangGraph Multi-Agent Workflow…" : `Orchestration Completed (${result?.analysis_uid || ""})`}</span>
              </div>
              <p className="text-xs text-ivory/65 mt-1">
                Real-time Server-Sent Events (SSE) emitted directly by backend agent nodes.
              </p>
            </div>
            <button
              onClick={() => setShowTechLog((v) => !v)}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-white/10 hover:bg-white/20 text-[11px] font-mono text-gold"
            >
              {showTechLog ? "Hide" : "Show"} Technical Trace
              {showTechLog ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
            </button>
          </div>

          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-3">
            {AGENT_DEFS.map((a) => {
              const log = liveLogs[a.id];
              const st = log?.status || "queued";
              const Icon = a.icon;
              return (
                <div
                  key={a.id}
                  className={`rounded-2xl p-4 border transition-all ${
                    st === "running"
                      ? "bg-forest-soft border-gold shadow-gold"
                      : st === "completed"
                        ? "bg-forest-deep/80 border-sage/50"
                        : st === "warning"
                          ? "bg-forest-deep/80 border-gold/60"
                          : "bg-forest-deep/40 border-white/10 opacity-75"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2 mb-2">
                    <span className="inline-flex items-center gap-2 text-xs font-semibold text-white">
                      <Icon className="w-3.5 h-3.5 text-gold" />
                      0{a.order} · {a.name.replace(" Agent", "")}
                    </span>
                    <span className="text-[10px] font-mono uppercase">
                      {st === "running" && <span className="text-gold animate-pulse">RUNNING</span>}
                      {st === "completed" && <span className="text-sage-soft">{log?.duration_ms ?? 0} ms</span>}
                      {st === "warning" && <span className="text-gold">WARN</span>}
                      {st === "queued" && <span className="text-ivory/40">QUEUED</span>}
                    </span>
                  </div>
                  <p className="text-[11px] text-ivory/75 leading-relaxed line-clamp-3">
                    {log?.summary || a.desc}
                  </p>
                  {showTechLog && log?.tools_used_json && (
                    <div className="mt-2.5 pt-2 border-t border-white/10 flex flex-wrap gap-1">
                      {log.tools_used_json.map((tool) => (
                        <span key={tool} className="text-[9px] font-mono px-1.5 py-0.5 rounded bg-white/10 text-ivory/70">
                          {tool}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Full Results View */}
      {result && rec && (
        <div className="space-y-6">
          {/* Executive Recommendation Banner */}
          <div className="rounded-[26px] glass-v-light-frost border-2 border-gold/60 p-6 sm:p-8 shadow-gold">
            <div className="flex flex-col lg:flex-row lg:items-start justify-between gap-6">
              <div className="space-y-3 max-w-3xl">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="px-2.5 py-1 rounded-full bg-forest text-gold text-[10px] font-mono font-bold uppercase tracking-wider">
                    Recommended Strategy
                  </span>
                  <span className={`px-2.5 py-1 rounded-full border text-[10px] font-mono font-bold uppercase ${riskBadgeStyles(rec.risk_level)}`}>
                    {rec.risk_level} risk
                  </span>
                  <span className="px-2.5 py-1 rounded-full bg-ivory-paper border border-ivory-line text-[10px] font-mono uppercase text-forest/70">
                    Evidence: {result.evidence_quality}
                  </span>
                  <span className="px-2.5 py-1 rounded-full bg-gold/20 text-[10px] font-mono uppercase text-forest">
                    {result.data_mode} · {result.ai_provider}
                  </span>
                </div>
                <h2 className="font-serif text-3xl sm:text-4xl text-forest">{rec.headline}</h2>
                <p className="text-sm text-forest/80 leading-relaxed">{rec.explanation}</p>
              </div>

              <div className="rounded-2xl bg-forest text-ivory-paper p-5 min-w-[230px] shrink-0">
                <div className="text-[10px] font-mono uppercase tracking-wider text-gold">Projected Net Return</div>
                <div className="text-3xl font-mono font-bold text-white tabular-nums mt-1">
                  {formatINR(result.recommended_net_return_inr)}
                </div>
                <div className="text-xs font-mono text-sage-soft mt-1">
                  {formatSignedINR(rec.gain_over_sell_now_inr)} vs sell now
                </div>
                <button
                  onClick={handleConfirm}
                  disabled={result.farmer_confirmed || confirming}
                  className={`mt-4 w-full py-2.5 rounded-xl text-xs font-bold flex items-center justify-center gap-1.5 transition-all ${
                    result.farmer_confirmed
                      ? "bg-sage/30 text-sage-soft cursor-default"
                      : "bg-gold text-forest hover:bg-gold-light"
                  }`}
                >
                  <ShieldCheck className="w-4 h-4" />
                  {result.farmer_confirmed ? "Decision Confirmed" : confirming ? "Confirming…" : "Confirm Decision"}
                </button>
              </div>
            </div>

            {rec.key_decision_factors?.length > 0 && (
              <div className="grid md:grid-cols-2 gap-6 mt-6 pt-6 border-t border-ivory-line">
                <div>
                  <div className="text-xs font-mono uppercase tracking-wider text-sage-olive font-semibold mb-2.5">
                    Key Decision Factors
                  </div>
                  <ul className="space-y-1.5 text-sm text-forest/80">
                    {rec.key_decision_factors.map((f: string, idx: number) => (
                      <li key={idx} className="flex items-start gap-2">
                        <CheckCircle2 className="w-4 h-4 text-sage-olive shrink-0 mt-0.5" />
                        <span>{f}</span>
                      </li>
                    ))}
                  </ul>
                </div>
                <div>
                  <div className="text-xs font-mono uppercase tracking-wider text-sage-olive font-semibold mb-2.5">
                    Before You Sell — Action Checklist
                  </div>
                  <ul className="space-y-1.5 text-sm text-forest/80">
                    {(rec.farmer_action_checklist || []).map((c: string, idx: number) => (
                      <li key={idx} className="flex items-start gap-2">
                        <span className="font-mono text-xs text-gold-dark font-bold mt-0.5">{idx + 1}.</span>
                        <span>{c}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              </div>
            )}
          </div>

          {/* 3 Strategy Comparison Cards */}
          <div className="grid lg:grid-cols-3 gap-5">
            {result.strategies.map((s) => {
              const isBest = s.rank === 1;
              return (
                <div
                  key={s.strategy_key}
                  className={`rounded-[22px] p-6 transition-all ${
                    isBest ? "glass-v-forest border-gold/60" : "glass-v-light-frost"
                  }`}
                >
                  <div className="flex items-center justify-between mb-3">
                    <span className={`font-mono text-[10px] font-bold px-2 py-0.5 rounded-full ${isBest ? "bg-gold text-forest" : "bg-ivory-paper text-forest/70"}`}>
                      RANK #{s.rank}
                    </span>
                    <span className={`text-[10px] font-mono uppercase px-2 py-0.5 rounded border ${isBest ? "border-gold/40 text-gold" : riskBadgeStyles(s.risk_level)}`}>
                      {s.risk_level} risk
                    </span>
                  </div>
                  <h3 className="font-bold text-lg">{s.label}</h3>
                  <div className={`text-xs ${isBest ? "text-ivory/65" : "text-forest/60"} mb-4`}>{s.market_name}</div>
                  <div className="text-3xl font-mono font-bold tabular-nums">{formatINR(s.net_return_inr)}</div>
                  <div className={`text-xs font-mono mt-1 ${isBest ? "text-sage-soft" : "text-sage-olive"}`}>
                    {formatSignedINR(s.breakdown_json?.difference_vs_sell_now_inr)} vs immediate sale
                  </div>

                  <div className={`mt-5 pt-4 border-t text-xs space-y-1.5 ${isBest ? "border-white/10" : "border-ivory-line"}`}>
                    <div className="flex justify-between">
                      <span className="opacity-65">Effective Qty</span>
                      <span className="font-mono">{s.effective_quantity_quintals} qtl</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="opacity-65">Expected Price</span>
                      <span className="font-mono">{formatINR(s.expected_price_per_quintal)}/qtl</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="opacity-65">Gross Revenue</span>
                      <span className="font-mono">{formatINR(s.gross_revenue_inr)}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="opacity-65">Total Expenses</span>
                      <span className="font-mono">-{formatINR(s.total_expenses_inr)}</span>
                    </div>
                    <div className="flex justify-between pt-1.5 border-t border-dashed border-current/20">
                      <span className="opacity-65">Downside / Upside</span>
                      <span className="font-mono">{formatINR(s.downside_net_return_inr, true)} – {formatINR(s.upside_net_return_inr, true)}</span>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>

          {/* Visual Charts Row */}
          <div className="grid lg:grid-cols-2 gap-6">
            <div className="rounded-[22px] glass-v-chart p-6">
              <h3 className="font-serif text-lg text-forest mb-4">Scenario Net Return Comparison (INR)</h3>
              <StrategyComparisonChart
                items={result.strategies.map((s) => ({
                  label: s.label.replace(" & Sell", ""),
                  net: s.net_return_inr,
                  downside: s.downside_net_return_inr,
                  upside: s.upside_net_return_inr,
                  isBest: s.rank === 1,
                }))}
              />
            </div>
            <div className="rounded-[22px] glass-v-chart p-6">
              <h3 className="font-serif text-lg text-forest mb-4">Expense Composition Breakdown (INR)</h3>
              <ExpenseBreakdownChart
                items={result.strategies.map((s) => ({
                  label: s.label.replace(" & Sell", ""),
                  transport: s.breakdown_json?.transport_inr || 0,
                  handling: s.breakdown_json?.handling_and_loading_inr || 0,
                  storage: s.breakdown_json?.storage_inr || 0,
                  fees: (s.breakdown_json?.market_fee_inr || 0) + (s.breakdown_json?.commission_inr || 0),
                }))}
              />
            </div>
          </div>

          {/* Forecast preview inside analysis if available */}
          {rec.forecast_points?.length > 0 && (
            <div className="rounded-2xl bg-white border border-ivory-line p-6 shadow-card">
              <h3 className="font-bold text-base text-forest mb-1">
                Forecasted Price Band ({result.storage_days}-Day Horizon)
              </h3>
              <p className="text-xs text-forest/60 mb-4">{rec.forecast_summary?.confidence_note}</p>
              <ForecastFanChart history={[]} forecast={rec.forecast_points} height={260} />
            </div>
          )}

          {/* RAG Authoritative Storage Guidance Citations */}
          {rec.rag_citations?.length > 0 && (
            <div className="rounded-[22px] glass-v-dashboard p-6 space-y-3">
              <div className="flex items-center justify-between gap-2">
                <div className="type-eyebrow text-sage-olive">
                  RAG Knowledge Citations · Authoritative Post-Harvest References
                </div>
                <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-sage/20 text-forest">
                  {rec.rag_citations.length} cited
                </span>
              </div>
              <div className="grid md:grid-cols-2 gap-4">
                {rec.rag_citations.map((cit: any, idx: number) => (
                  <div key={idx} className="rounded-xl bg-white/65 border border-forest/10 p-4 space-y-1.5">
                    <div className="flex items-start justify-between gap-2">
                      <div className="text-xs font-bold text-forest">{cit.document_name}</div>
                      <span className="text-[9.5px] font-mono px-1.5 py-0.5 rounded bg-gold/25 text-forest shrink-0">
                        score {(cit.similarity_score * 100).toFixed(0)}%
                      </span>
                    </div>
                    <div className="text-[11px] font-mono text-sage-dark">{cit.issuing_org} · {cit.page_ref}</div>
                    <p className="text-xs text-forest/75 leading-relaxed">{cit.passage}</p>
                    {cit.source_url && (
                      <a
                        href={cit.source_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-block text-[11px] font-semibold text-forest underline decoration-gold underline-offset-2 hover:text-sage-olive"
                      >
                        View official source →
                      </a>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Transparency Warnings & Human-in-the-Loop Disclaimer */}
          {result.warnings_json?.length > 0 && (
            <div className="rounded-2xl bg-gold/15 border border-gold/45 p-5">
              <div className="flex items-center gap-2 text-xs font-mono font-bold uppercase text-forest mb-2">
                <AlertTriangle className="w-4 h-4 text-gold-dark" /> Data Transparency & Limitations
              </div>
              <ul className="space-y-1 text-xs text-forest/80 list-disc pl-5">
                {result.warnings_json.map((w, i) => (
                  <li key={i}>{w}</li>
                ))}
              </ul>
              {rec.disclaimer && (
                <p className="mt-3 pt-3 border-t border-gold/35 text-[11.5px] font-medium text-forest/85">
                  {rec.disclaimer}
                </p>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export default function AdvisorPage() {
  return (
    <Suspense fallback={<div className="py-12 text-center text-sm text-forest/50">Loading AI Selling Advisor…</div>}>
      <AdvisorInner />
    </Suspense>
  );
}
