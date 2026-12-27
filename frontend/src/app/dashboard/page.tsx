"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  ArrowRight,
  ArrowUpRight,
  Bot,
  Calculator,
  FileText,
  Network,
  RefreshCw,
  ShieldCheck,
  Store,
  TrendingUp,
} from "lucide-react";
import { api } from "@/lib/api";
import { useApp } from "@/components/providers/AppProvider";
import { PriceHistoryChart } from "@/components/charts/Charts";
import { GlassPanel } from "@/components/ui/GlassPanel";
import { MagneticButton } from "@/components/motion/MagneticButton";
import { FinancialMetric, TiltGlassCard } from "@/components/motion/ElasticPrimitives";
import { formatINR, formatShortDate, strategyShortLabel } from "@/lib/utils";
import type { AnalysisSummary, CommodityPrice, Crop, HistoricalSeries } from "@/lib/types";

export default function DashboardOverviewPage() {
  const { language, aiStatus } = useApp();
  const [crops, setCrops] = useState<Crop[]>([]);
  const [prices, setPrices] = useState<CommodityPrice[]>([]);
  const [decisions, setDecisions] = useState<AnalysisSummary[]>([]);
  const [history, setHistory] = useState<HistoricalSeries | null>(null);
  const [selectedCrop, setSelectedCrop] = useState("wheat");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const [c, p, d] = await Promise.all([api.commodities(), api.prices(), api.decisions(6)]);
      setCrops(c);
      setPrices(p);
      setDecisions(d);
    } catch (err: any) {
      setError(err.message || "Unable to connect to HARVESTIQ backend API.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  useEffect(() => {
    api.priceHistory(selectedCrop, "indore", 90).then(setHistory).catch(() => setHistory(null));
  }, [selectedCrop]);

  const cropSnapshots = crops.map((crop) => {
    const matching = prices.filter((p) => p.crop_code === crop.code);
    const sorted = [...matching].sort((a, b) => b.modal_price - a.modal_price);
    const top = sorted[0];
    const avg = matching.length ? matching.reduce((acc, r) => acc + r.modal_price, 0) / matching.length : 0;
    const spread = sorted.length >= 2 ? sorted[0].modal_price - sorted[sorted.length - 1].modal_price : 0;
    return { crop, top, avg, spread };
  });

  const latestAnalysis = decisions[0];

  return (
    <div className="space-y-6">
      {/* Forest Glass Welcome Banner */}
      <GlassPanel variant="forest-glass" specular grain className="p-6 sm:p-8">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-6">
          <div className="space-y-2.5 max-w-2xl">
            <div className="inline-flex items-center gap-2 type-eyebrow text-gold">
              <ShieldCheck className="w-3.5 h-3.5" />
              <span>
                {language === "hi"
                  ? "HARVESTIQ निर्णय केंद्र · पारदर्शी डेटा मोड"
                  : "HARVESTIQ Decision Terminal · Glassmorphic Market Intelligence"}
              </span>
            </div>
            <h1 className="font-serif text-3xl sm:text-4xl text-white leading-tight">
              {language === "hi"
                ? "मंडी भाव से आगे, स्मार्ट बिक्री निर्णय।"
                : "From market prices to smarter selling decisions."}
            </h1>
            <p className="text-sm text-ivory/75 max-w-xl">
              {language === "hi"
                ? "छह AI एजेंट मंडी भाव, पूर्वानुमान, परिवहन और भंडारण जोखिम का विश्लेषण करते हैं।"
                : "Orchestrate six LangGraph AI agents to compare immediate sale, storage, and inter-mandi transport by audited INR net return."}
            </p>
          </div>
          <div className="flex flex-wrap gap-3">
            <MagneticButton
              href="/dashboard/advisor"
              cursorLabel="START"
              className="px-5 py-3 rounded-xl bg-gold text-forest text-sm font-bold hover:bg-gold-light shadow-[0_12px_28px_-10px_rgba(210,183,124,0.6)]"
            >
              <Bot className="w-4 h-4" />
              {language === "hi" ? "AI सलाहकार शुरू करें" : "Launch AI Advisor"}
            </MagneticButton>
            <MagneticButton
              href="/dashboard/agents"
              cursorLabel="GRAPH"
              className="px-5 py-3 rounded-xl bg-white/10 text-white border border-white/20 text-sm font-semibold hover:border-gold/50"
            >
              <Network className="w-4 h-4 text-gold" />
              Agent Command
            </MagneticButton>
          </div>
        </div>
      </GlassPanel>

      {error && (
        <div className="rounded-2xl bg-danger/10 border border-danger/30 px-5 py-4 flex items-center justify-between gap-4 text-sm text-danger">
          <span>{error} — Ensure the FastAPI backend is running on port 8000.</span>
          <button onClick={load} className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-white border border-danger/30 font-semibold">
            <RefreshCw className="w-3.5 h-3.5" /> Retry
          </button>
        </div>
      )}

      {/* Commodity Price Snapshot Cards (Glass + 3D Tilt) */}
      <section>
        <div className="flex items-center justify-between mb-3">
          <h2 className="type-eyebrow text-forest/60">Commodity Market Snapshot (INR / Quintal)</h2>
          <Link href="/dashboard/mandis" className="text-xs font-semibold text-sage-olive hover:text-forest inline-flex items-center gap-1">
            View all mandis <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </div>
        <div className="grid sm:grid-cols-2 lg:grid-cols-5 gap-4">
          {loading && crops.length === 0
            ? Array.from({ length: 5 }).map((_, i) => (
                <div key={i} className="h-32 rounded-[22px] glass-v-light-frost animate-pulse" />
              ))
            : cropSnapshots.map(({ crop, top, avg, spread }) => {
                const isSelected = selectedCrop === crop.code;
                return (
                  <button
                    key={crop.code}
                    onClick={() => setSelectedCrop(crop.code)}
                    className="text-left focus:outline-none h-full"
                  >
                    <TiltGlassCard
                      dark={isSelected}
                      maxTilt={6}
                      cursorLabel={crop.code.toUpperCase()}
                      className={`p-4 ${isSelected ? "border-gold/60" : ""}`}
                    >
                      <div className="flex items-center justify-between gap-2 mb-2">
                        <span className={`text-xs font-bold ${isSelected ? "text-gold" : "text-forest"}`}>
                          {language === "hi" ? crop.name_hi : crop.name}
                        </span>
                        <span className={`text-[9px] font-mono px-1.5 py-0.5 rounded-full uppercase ${isSelected ? "bg-white/10 text-ivory/80" : "bg-forest/5 text-forest/60"}`}>
                          {crop.perishability} risk
                        </span>
                      </div>
                      <FinancialMetric value={avg} className={`text-2xl font-bold block ${isSelected ? "text-white" : "text-forest"}`} />
                      <div className={`text-[11px] mt-1 ${isSelected ? "text-ivory/70" : "text-forest/60"}`}>
                        Top: {top ? `${top.mandi_name.split(" ")[0]} (${formatINR(top.modal_price)})` : "—"}
                      </div>
                      <div className={`text-[10px] font-mono mt-1.5 ${isSelected ? "text-sage-soft" : "text-sage-olive"}`}>
                        Spread: {formatINR(spread)}/qtl
                      </div>
                    </TiltGlassCard>
                  </button>
                );
              })}
        </div>
      </section>

      {/* Main Analytics Row */}
      <div className="grid lg:grid-cols-12 gap-6">
        <GlassPanel variant="chart-glass" specular className="lg:col-span-8 p-5 sm:p-6">
          <div className="flex flex-wrap items-center justify-between gap-3 mb-5">
            <div>
              <h3 className="font-serif text-xl text-forest flex items-center gap-2">
                <TrendingUp className="w-4 h-4 text-sage-olive" />
                90-Day Price Trend — {history?.crop_name || selectedCrop.toUpperCase()} ({history?.mandi_name || "Indore Mandi"})
              </h3>
              <p className="text-xs text-forest/55 mt-0.5">{history?.source || "Loading historical series…"}</p>
            </div>
            {history?.stats && (
              <div className="flex items-center gap-3 text-xs font-mono">
                <span className="text-forest/60">
                  Avg <strong className="text-forest">{formatINR(history.stats.period_avg)}</strong>
                </span>
                <span className={`px-2.5 py-0.5 rounded-full font-semibold ${history.stats.change_pct >= 0 ? "bg-sage/25 text-forest" : "bg-danger/10 text-danger"}`}>
                  {history.stats.change_pct >= 0 ? "+" : ""}{history.stats.change_pct}%
                </span>
              </div>
            )}
          </div>
          {history ? (
            <PriceHistoryChart data={history.points} height={290} />
          ) : (
            <div className="h-[290px] flex items-center justify-center text-sm text-forest/45">Loading price trend…</div>
          )}
        </GlassPanel>

        {/* Latest Orchestrator Decision */}
        <GlassPanel variant="dashboard-elevated" specular className="lg:col-span-4 p-6 flex flex-col justify-between gap-5">
          <div>
            <div className="flex items-center justify-between mb-4">
              <span className="type-eyebrow text-sage-olive">Latest Decision</span>
              <span className="px-2 py-0.5 rounded-full bg-gold/25 border border-gold/40 text-[9.5px] font-mono font-bold text-forest">
                {aiStatus?.gemini_configured ? "GEMINI" : "LOCAL AGENT"}
              </span>
            </div>
            {latestAnalysis ? (
              <div className="space-y-3">
                <div className="text-[11px] font-mono text-forest/55">{latestAnalysis.analysis_uid}</div>
                <div className="font-serif text-2xl text-forest">{strategyShortLabel(latestAnalysis.recommended_strategy)}</div>
                <div className="text-xs text-forest/70">
                  {latestAnalysis.quantity_quintals} qtl of <strong>{latestAnalysis.crop_name}</strong> · {latestAnalysis.origin_location}
                </div>
                <div className="rounded-2xl bg-forest text-ivory-paper p-4 border border-gold/25">
                  <div className="text-[10px] font-mono text-gold uppercase">Projected Net Return</div>
                  <FinancialMetric value={latestAnalysis.recommended_net_return_inr} className="text-3xl font-bold text-white block mt-1" />
                  <div className="text-[10px] text-sage-soft mt-1">
                    Evidence: {String(latestAnalysis.evidence_quality || "moderate").toUpperCase()}
                  </div>
                </div>
              </div>
            ) : (
              <div className="py-8 text-sm text-forest/55">No saved analyses yet.</div>
            )}
          </div>

          <div className="flex flex-col gap-2">
            {latestAnalysis && (
              <Link
                href={`/dashboard/advisor?id=${latestAnalysis.analysis_uid}`}
                className="w-full inline-flex items-center justify-center gap-2 py-2.5 rounded-xl bg-forest text-ivory-paper text-xs font-semibold hover:bg-forest-soft transition-colors"
              >
                <FileText className="w-3.5 h-3.5 text-gold" /> Open Full Analysis & Report
              </Link>
            )}
            <Link
              href="/dashboard/calculator"
              className="w-full inline-flex items-center justify-center gap-2 py-2.5 rounded-xl bg-white/70 border border-forest/10 text-forest text-xs font-semibold hover:bg-white transition-colors"
            >
              <Calculator className="w-3.5 h-3.5 text-sage-olive" /> Profit Calculator <ArrowUpRight className="w-3.5 h-3.5" />
            </Link>
          </div>
        </GlassPanel>
      </div>

      {/* Bottom Row */}
      <div className="grid lg:grid-cols-12 gap-6">
        <GlassPanel variant="dashboard-elevated" className="lg:col-span-7 p-6 overflow-hidden">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-serif text-lg text-forest flex items-center gap-2">
              <Store className="w-4 h-4 text-sage-olive" />
              Highest Modal Quotes — {selectedCrop.toUpperCase()}
            </h3>
            <Link href="/dashboard/mandis" className="text-xs font-semibold text-sage-olive hover:text-forest">Full comparison →</Link>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-[10.5px] font-mono uppercase tracking-wider text-forest/50 border-b border-forest/10">
                  <th className="pb-2.5">Mandi</th>
                  <th className="pb-2.5">State</th>
                  <th className="pb-2.5 text-right">Min</th>
                  <th className="pb-2.5 text-right">Modal</th>
                  <th className="pb-2.5 text-right">Max</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-forest/5">
                {prices
                  .filter((p) => p.crop_code === selectedCrop)
                  .slice(0, 6)
                  .map((row) => (
                    <tr key={row.id} className="hover:bg-white/55 transition-colors">
                      <td className="py-2.5 font-semibold text-forest">{row.mandi_name}</td>
                      <td className="py-2.5 text-forest/65">{row.state}</td>
                      <td className="py-2.5 text-right font-mono text-forest/65 tabular-nums">{formatINR(row.min_price)}</td>
                      <td className="py-2.5 text-right font-mono font-bold text-forest tabular-nums">{formatINR(row.modal_price)}</td>
                      <td className="py-2.5 text-right font-mono text-sage-olive tabular-nums">{formatINR(row.max_price)}</td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
        </GlassPanel>

        <GlassPanel variant="dashboard-elevated" className="lg:col-span-5 p-6">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-serif text-lg text-forest">Recent Decision Analyses</h3>
            <Link href="/dashboard/history" className="text-xs font-semibold text-sage-olive hover:text-forest">View history →</Link>
          </div>
          <div className="space-y-2.5">
            {decisions.length === 0 ? (
              <div className="text-sm text-forest/50 py-6 text-center">No analyses saved yet.</div>
            ) : (
              decisions.slice(0, 5).map((d) => (
                <Link
                  key={d.analysis_uid}
                  href={`/dashboard/advisor?id=${d.analysis_uid}`}
                  className="flex items-center justify-between gap-3 p-3.5 rounded-xl bg-white/55 border border-forest/5 hover:border-gold/60 hover:bg-white/90 transition-all"
                >
                  <div className="min-w-0">
                    <div className="text-sm font-semibold text-forest truncate">{d.crop_name} · {d.quantity_quintals} qtl</div>
                    <div className="text-[11px] text-forest/55 truncate">{strategyShortLabel(d.recommended_strategy)} · {formatShortDate(d.created_at)}</div>
                  </div>
                  <div className="text-right shrink-0">
                    <div className="font-mono font-bold text-sm text-forest tabular-nums">{formatINR(d.recommended_net_return_inr)}</div>
                    <div className="text-[10px] font-mono text-sage-olive uppercase">{d.data_mode}</div>
                  </div>
                </Link>
              ))
            )}
          </div>
        </GlassPanel>
      </div>
    </div>
  );
}
