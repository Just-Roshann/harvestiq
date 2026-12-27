"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  ArrowRight,
  Calculator,
  CheckCircle2,
  Download,
  Loader2,
  Network,
  Play,
  ShieldCheck,
  Sparkles,
  Store,
  TrendingUp,
  Truck,
  Warehouse,
} from "lucide-react";
import { api, streamAnalysis } from "@/lib/api";
import { GlassPanel } from "@/components/ui/GlassPanel";
import { MagneticButton } from "@/components/motion/MagneticButton";
import { FinancialMetric } from "@/components/motion/ElasticPrimitives";
import { useApp } from "@/components/providers/AppProvider";
import type { AgentExecutionLog, AnalysisDetail, Crop, Mandi } from "@/lib/types";

interface NodeMeta {
  id: string;
  order: number;
  title: string;
  short: string;
  role: string;
  icon: any;
  x: number;
  y: number;
}

const NODE_W = 212;
const NODE_H = 88;

const DAG_NODES: NodeMeta[] = [
  { id: "agent_01_mandi_price", order: 1, title: "Mandi Price Intelligence", short: "01 · Price Intel", role: "Spread & Freshness", icon: Store, x: 225, y: 100 },
  { id: "agent_02_forecasting", order: 2, title: "Price Forecasting", short: "02 · Forecast", role: "Ridge + Backtest", icon: TrendingUp, x: 495, y: 100 },
  { id: "agent_03_logistics", order: 3, title: "Logistics Cost", short: "03 · Logistics", role: "OSRM + Freight", icon: Truck, x: 360, y: 245 },
  { id: "agent_04_storage_risk", order: 4, title: "Storage Risk", short: "04 · Storage", role: "Loss + Weather", icon: Warehouse, x: 360, y: 390 },
  { id: "agent_05_profitability", order: 5, title: "Profitability Analysis", short: "05 · Decimal Engine", role: "Audited Math", icon: Calculator, x: 755, y: 245 },
  { id: "agent_06_selling_strategy", order: 6, title: "Selling Strategy", short: "06 · Strategy", role: "Risk Synthesis", icon: Sparkles, x: 1005, y: 245 },
];

const EDGES = [
  { from: { x: 84, y: 245 }, to: { x: 225 - NODE_W / 2, y: 100 }, watch: "agent_01_mandi_price" },
  { from: { x: 84, y: 245 }, to: { x: 360 - NODE_W / 2, y: 245 }, watch: "agent_03_logistics" },
  { from: { x: 84, y: 245 }, to: { x: 360 - NODE_W / 2, y: 390 }, watch: "agent_04_storage_risk" },
  { from: { x: 225 + NODE_W / 2, y: 100 }, to: { x: 495 - NODE_W / 2, y: 100 }, watch: "agent_02_forecasting" },
  { from: { x: 495 + NODE_W / 2, y: 100 }, to: { x: 755 - NODE_W / 2, y: 245 }, watch: "agent_05_profitability" },
  { from: { x: 360 + NODE_W / 2, y: 245 }, to: { x: 755 - NODE_W / 2, y: 245 }, watch: "agent_05_profitability" },
  { from: { x: 360 + NODE_W / 2, y: 390 }, to: { x: 755 - NODE_W / 2, y: 245 }, watch: "agent_05_profitability" },
  { from: { x: 755 + NODE_W / 2, y: 245 }, to: { x: 1005 - NODE_W / 2, y: 245 }, watch: "agent_06_selling_strategy" },
];

function bezierEdge(x1: number, y1: number, x2: number, y2: number) {
  const dx = (x2 - x1) * 0.52;
  return `M ${x1} ${y1} C ${x1 + dx} ${y1}, ${x2 - dx} ${y2}, ${x2} ${y2}`;
}

export default function AgentCommandCenterPage() {
  const { language, toast } = useApp();
  const [crops, setCrops] = useState<Crop[]>([]);
  const [mandis, setMandis] = useState<Mandi[]>([]);
  const [cropCode, setCropCode] = useState("wheat");
  const [localMandi, setLocalMandi] = useState("indore");
  const [destMandi, setDestMandi] = useState("azadpur");
  const [qty, setQty] = useState(100);

  const [running, setRunning] = useState(false);
  const [logs, setLogs] = useState<Record<string, Partial<AgentExecutionLog>>>({});
  const [selectedNode, setSelectedNode] = useState<string>("agent_06_selling_strategy");
  const [analysis, setAnalysis] = useState<AnalysisDetail | null>(null);

  useEffect(() => {
    Promise.all([api.commodities(), api.markets(), api.decisions(1)])
      .then(async ([c, m, decs]) => {
        setCrops(c);
        setMandis(m);
        if (decs[0]) {
          try {
            const full = await api.getAnalysis(decs[0].analysis_uid);
            setAnalysis(full);
            const map: Record<string, Partial<AgentExecutionLog>> = {};
            full.agent_logs.forEach((l) => {
              map[l.agent_id] = l;
            });
            setLogs(map);
          } catch {
            // Ephemeral serverless instance may not hold a prior instance's analysis ID
          }
        }
      })
      .catch(() => {});
  }, []);

  const runLiveGraph = async () => {
    setRunning(true);
    const seed: Record<string, Partial<AgentExecutionLog>> = {};
    DAG_NODES.forEach((n) => {
      seed[n.id] = { agent_id: n.id, agent_name: n.title, step_order: n.order, status: "queued" };
    });
    setLogs(seed);

    try {
      let uid: string | null = null;
      await streamAnalysis(
        {
          crop_code: cropCode,
          quantity: Math.max(1, qty),
          unit: "quintal",
          origin_location: `${localMandi.toUpperCase()} Origin`,
          local_mandi_code: localMandi,
          destination_mandi_code: destMandi,
          storage_days: 30,
          storage_type: "warehouse",
          risk_tolerance: "balanced",
          language,
        },
        (evt) => {
          if (evt.event === "agent_started") {
            setLogs((p) => ({ ...p, [evt.data.agent_id]: { ...p[evt.data.agent_id], status: "running" } }));
            setSelectedNode(evt.data.agent_id);
          } else if (evt.event === "agent_completed") {
            setLogs((p) => ({ ...p, [evt.data.agent_id]: evt.data }));
          } else if (evt.event === "completed") {
            uid = evt.data.analysis_uid;
          }
        }
      );
      if (uid) {
        const full = await api.getAnalysis(uid);
        setAnalysis(full);
        setSelectedNode("agent_06_selling_strategy");
        toast(`Orchestration ${uid} completed — all 6 agents audited.`, "success");
      }
    } catch (err: any) {
      toast(err.message || "Execution failed", "error");
    } finally {
      setRunning(false);
    }
  };

  const activeMeta = DAG_NODES.find((n) => n.id === selectedNode) || DAG_NODES[5];
  const activeLog = logs[selectedNode];

  const totalMs = Object.values(logs).reduce((acc, l) => acc + (l?.duration_ms || 0), 0);

  return (
    <div className="space-y-6">
      <div className="flex flex-col lg:flex-row lg:items-end justify-between gap-4">
        <div>
          <div className="type-eyebrow text-sage-olive flex items-center gap-2">
            <Network className="w-3.5 h-3.5" /> LangGraph Stateful DAG · Live SSE Telemetry
          </div>
          <h1 className="font-serif text-3xl sm:text-4xl text-forest mt-1">Agent Command Center</h1>
          <p className="text-sm text-forest/65 mt-1">
            Inspect real backend orchestration: parallel investigation branches, live handoffs, execution timings, and structured tool outputs.
          </p>
        </div>
        {analysis && (
          <div className="flex items-center gap-2">
            <a
              href={api.reportPdfUrl(analysis.analysis_uid)}
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl glass-v-light-frost text-xs font-semibold text-forest hover:border-gold"
            >
              <Download className="w-3.5 h-3.5 text-sage-olive" /> PDF Memo
            </a>
            <Link
              href={`/dashboard/advisor?id=${analysis.analysis_uid}`}
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-forest text-ivory-paper text-xs font-semibold hover:bg-forest-soft"
            >
              Open Full Decision <ArrowRight className="w-3.5 h-3.5 text-gold" />
            </Link>
          </div>
        )}
      </div>

      {/* Control Bar */}
      <GlassPanel variant="dashboard-elevated" className="p-4">
        <div className="grid sm:grid-cols-2 lg:grid-cols-5 gap-3 items-end">
          <div>
            <label className="block text-[10px] font-mono uppercase text-forest/55 mb-1">Crop</label>
            <select value={cropCode} onChange={(e) => setCropCode(e.target.value)} className="w-full px-3 py-2 rounded-xl bg-white/75 border border-forest/10 text-sm font-medium">
              {crops.map((c) => <option key={c.code} value={c.code}>{c.name}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-[10px] font-mono uppercase text-forest/55 mb-1">Local Mandi</label>
            <select value={localMandi} onChange={(e) => setLocalMandi(e.target.value)} className="w-full px-3 py-2 rounded-xl bg-white/75 border border-forest/10 text-sm font-medium">
              {mandis.map((m) => <option key={m.code} value={m.code}>{m.name}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-[10px] font-mono uppercase text-forest/55 mb-1">Alt Mandi</label>
            <select value={destMandi} onChange={(e) => setDestMandi(e.target.value)} className="w-full px-3 py-2 rounded-xl bg-white/75 border border-forest/10 text-sm font-medium">
              {mandis.filter((m) => m.code !== localMandi).map((m) => <option key={m.code} value={m.code}>{m.name}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-[10px] font-mono uppercase text-forest/55 mb-1">Quantity (qtl)</label>
            <input type="number" min={1} value={qty} onChange={(e) => setQty(Number(e.target.value))} className="w-full px-3 py-2 rounded-xl bg-white/75 border border-forest/10 text-sm font-mono font-bold" />
          </div>
          <MagneticButton
            onClick={runLiveGraph}
            disabled={running}
            cursorLabel="EXECUTE"
            className="w-full py-2.5 rounded-xl bg-forest text-gold font-bold text-xs hover:bg-forest-soft shadow-md"
          >
            {running ? <Loader2 className="w-4 h-4 animate-spin" /> : <Play className="w-3.5 h-3.5 fill-gold" />}
            {running ? "Executing DAG…" : "Run Live 6-Agent DAG"}
          </MagneticButton>
        </div>
      </GlassPanel>

      {/* Main Connected DAG Canvas */}
      <GlassPanel variant="obsidian-dark" grain specular className="p-4 sm:p-6">
        <div className="flex flex-wrap items-center justify-between gap-2 pb-4 border-b border-white/10 mb-3">
          <div className="flex items-center gap-2.5 text-xs font-mono">
            <span className={`w-2 h-2 rounded-full ${running ? "bg-gold animate-ping" : "bg-sage-soft"}`} />
            <span className="text-gold font-semibold">
              {running ? "LIVE EXECUTION STREAM" : `LATEST RUN: ${analysis?.analysis_uid || "READY"}`}
            </span>
          </div>
          <div className="flex items-center gap-4 text-[11px] font-mono text-ivory/70">
            <span>Total Compute: <strong className="text-white">{totalMs} ms</strong></span>
            <span className="inline-flex items-center gap-1 text-sage-soft">
              <ShieldCheck className="w-3.5 h-3.5" /> Audit: {analysis?.recommendation_payload?.consistency_ok ? "PASSED" : "READY"}
            </span>
          </div>
        </div>

        <div className="overflow-x-auto">
          <svg viewBox="0 0 1135 480" className="w-full min-w-[780px] h-auto">
            <defs>
              <linearGradient id="dagEdgeGrad" x1="0" y1="0" x2="1" y2="0">
                <stop offset="0%" stopColor="#7C9780" />
                <stop offset="100%" stopColor="#D2B77C" />
              </linearGradient>
              <filter id="dagGlow">
                <feGaussianBlur stdDeviation="3.5" result="blur" />
                <feMerge>
                  <feMergeNode in="blur" />
                  <feMergeNode in="SourceGraphic" />
                </feMerge>
              </filter>
            </defs>

            {/* Input origin badge */}
            <g transform="translate(18, 213)">
              <rect width="66" height="64" rx="14" fill="rgba(210,183,124,0.16)" stroke="#D2B77C" strokeWidth="1.4" />
              <text x="33" y="29" textAnchor="middle" className="fill-gold font-mono text-[9.5px] font-bold">FARM</text>
              <text x="33" y="43" textAnchor="middle" className="fill-white font-mono text-[9.5px]">INPUT</text>
            </g>

            {/* Connected edges with exact left/right port dots */}
            {EDGES.map((e, i) => {
              const targetStatus = logs[e.watch]?.status || "queued";
              const isActive = targetStatus === "running";
              const isDone = targetStatus === "completed" || targetStatus === "warning";
              return (
                <g key={i}>
                  <path
                    d={bezierEdge(e.from.x, e.from.y, e.to.x, e.to.y)}
                    fill="none"
                    stroke={isActive ? "#D2B77C" : isDone ? "url(#dagEdgeGrad)" : "rgba(255,255,255,0.16)"}
                    strokeWidth={isActive ? 2.8 : isDone ? 2.1 : 1.4}
                    className={isActive || isDone ? "hiq-edge-active" : ""}
                    filter={isActive ? "url(#dagGlow)" : undefined}
                  />
                  <circle cx={e.from.x} cy={e.from.y} r="3.2" fill={isDone || isActive ? "#D2B77C" : "rgba(255,255,255,0.3)"} />
                  <circle cx={e.to.x} cy={e.to.y} r="3.2" fill={isDone || isActive ? "#A7B9A9" : "rgba(255,255,255,0.3)"} />
                </g>
              );
            })}

            {/* Six Interactive Agent Nodes */}
            {DAG_NODES.map((node) => {
              const log = logs[node.id];
              const st = log?.status || "queued";
              const isSelected = selectedNode === node.id;
              const stroke =
                st === "running"
                  ? "#D2B77C"
                  : st === "completed"
                    ? "#7C9780"
                    : st === "warning"
                      ? "#D2B77C"
                      : "rgba(255,255,255,0.22)";

              return (
                <g
                  key={node.id}
                  transform={`translate(${node.x - NODE_W / 2}, ${node.y - NODE_H / 2})`}
                  onClick={() => setSelectedNode(node.id)}
                  className="cursor-pointer"
                >
                  <rect
                    width={NODE_W}
                    height={NODE_H}
                    rx="18"
                    fill={isSelected ? "rgba(210,183,124,0.18)" : "rgba(14,26,22,0.95)"}
                    stroke={isSelected ? "#D2B77C" : stroke}
                    strokeWidth={isSelected ? 2.3 : 1.4}
                  />
                  <text x="16" y="25" className="fill-gold font-mono text-[9.5px] font-bold">
                    {node.short.toUpperCase()}
                  </text>
                  <text x={NODE_W - 16} y="25" textAnchor="end" className="font-mono text-[9.5px] font-bold" fill={st === "completed" ? "#A7B9A9" : st === "running" ? "#D2B77C" : st === "warning" ? "#E4CF9E" : "rgba(255,255,255,0.45)"}>
                    {st === "completed" ? `${log?.duration_ms ?? 0}ms` : st.toUpperCase()}
                  </text>
                  <text x="16" y="49" className="fill-white font-sans text-[12.5px] font-bold">
                    {node.title}
                  </text>
                  <text x="16" y="69" className="fill-sage-soft font-mono text-[9.5px]">
                    {node.role}
                  </text>
                </g>
              );
            })}

            {/* Subtle footer legend inside SVG */}
            <text x="568" y="465" textAnchor="middle" className="fill-ivory/45 font-mono text-[10px] tracking-[0.14em]">
              PARALLEL BRANCHES (01→02 · 03 · 04) CONVERGE INTO DETERMINISTIC ENGINE (05) → STRATEGY (06) · CLICK ANY NODE TO INSPECT
            </text>
          </svg>
        </div>
      </GlassPanel>

      {/* Node Inspector + Winner Summary */}
      <div className="grid lg:grid-cols-12 gap-6">
        <GlassPanel variant="dashboard-elevated" className="lg:col-span-8 p-6 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-forest/10">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-forest text-gold flex items-center justify-center">
                <activeMeta.icon className="w-5 h-5" />
              </div>
              <div>
                <div className="text-[10px] font-mono uppercase text-sage-olive font-bold">
                  Agent 0{activeMeta.order} Inspector
                </div>
                <h2 className="font-serif text-xl text-forest">{activeMeta.title}</h2>
              </div>
            </div>
            <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-forest text-gold text-[10px] font-mono font-bold uppercase">
              {activeLog?.status === "completed" && <CheckCircle2 className="w-3 h-3 text-sage-soft" />}
              {activeLog?.status === "warning" && <AlertTriangle className="w-3 h-3 text-gold" />}
              {activeLog?.status || "queued"} · {activeLog?.duration_ms ?? 0} ms
            </span>
          </div>

          <p className="text-sm text-forest/80 leading-relaxed">
            {activeLog?.summary || "Run the live DAG above or select a completed node to inspect its verified output."}
          </p>

          {activeLog?.tools_used_json && activeLog.tools_used_json.length > 0 && (
            <div className="flex flex-wrap gap-1.5">
              {activeLog.tools_used_json.map((tool) => (
                <span key={tool} className="text-[10.5px] font-mono px-2.5 py-1 rounded-full bg-forest/5 border border-forest/10 text-forest/80">
                  {tool}
                </span>
              ))}
            </div>
          )}

          {activeLog?.output_json && (
            <pre className="rounded-2xl bg-forest-deep text-ivory/85 p-4 text-[11px] font-mono overflow-x-auto max-h-64 border border-gold/20">
              {JSON.stringify(activeLog.output_json, null, 2)}
            </pre>
          )}
        </GlassPanel>

        <GlassPanel variant="forest-glass" specular grain className="lg:col-span-4 p-6 flex flex-col justify-between gap-5">
          <div className="space-y-3">
            <div className="type-eyebrow text-gold">Synthesized Outcome</div>
            <div className="font-serif text-2xl text-white">
              {analysis?.recommendation_payload?.recommended_label || "Awaiting Execution"}
            </div>
            <div className="rounded-2xl bg-forest-deep/80 border border-gold/30 p-4">
              <div className="text-[10px] font-mono uppercase text-gold">Projected Net Return</div>
              <FinancialMetric value={analysis?.recommended_net_return_inr} className="text-3xl font-bold text-white block mt-1" />
            </div>
            <p className="text-xs text-ivory/75 leading-relaxed">
              {analysis?.recommendation_payload?.risk_summary || "Execute the six-agent graph to generate an audited decision summary."}
            </p>
          </div>
          <Link
            href="/dashboard/advisor"
            className="w-full py-3 rounded-xl bg-gold text-forest text-xs font-bold flex items-center justify-center gap-2 hover:bg-gold-light transition-colors"
          >
            Launch 7-Step Guided Wizard <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </GlassPanel>
      </div>
    </div>
  );
}
