"use client";

import React, { useEffect, useState } from "react";
import { AlertCircle, CheckCircle2, TrendingDown, TrendingUp } from "lucide-react";
import { api } from "@/lib/api";
import { ForecastFanChart } from "@/components/charts/Charts";
import { formatINR } from "@/lib/utils";
import type { Crop, ForecastResponse, Mandi } from "@/lib/types";

export default function PriceForecastingPage() {
  const [crops, setCrops] = useState<Crop[]>([]);
  const [mandis, setMandis] = useState<Mandi[]>([]);
  const [cropCode, setCropCode] = useState("wheat");
  const [mandiCode, setMandiCode] = useState("indore");
  const [horizon, setHorizon] = useState(30);
  const [data, setData] = useState<ForecastResponse | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    Promise.all([api.commodities(), api.markets()])
      .then(([c, m]) => {
        setCrops(c);
        setMandis(m);
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    setLoading(true);
    api
      .forecast(cropCode, mandiCode, horizon)
      .then(setData)
      .catch(() => setData(null))
      .finally(() => setLoading(false));
  }, [cropCode, mandiCode, horizon]);

  return (
    <div className="space-y-6">
      <div>
        <div className="text-xs font-mono uppercase tracking-[0.2em] text-sage-olive font-semibold">
          Agent 02 · Time-Series Analytics
        </div>
        <h1 className="font-serif text-3xl text-forest mt-1">Price Forecasting</h1>
        <p className="text-sm text-forest/65 mt-1">
          Damped harmonic-trend Ridge regression benchmarked against a Naive Last-Value baseline using walk-forward validation.
        </p>
      </div>

      {/* Controls */}
      <div className="rounded-[22px] glass-v-dashboard p-5 grid sm:grid-cols-3 gap-4">
        <div>
          <label className="block text-[11px] font-mono uppercase text-forest/55 mb-1.5">Commodity</label>
          <select
            value={cropCode}
            onChange={(e) => setCropCode(e.target.value)}
            className="w-full px-3.5 py-2.5 rounded-xl bg-ivory-paper border border-ivory-line text-sm font-medium outline-none focus:border-forest"
          >
            {crops.map((c) => (
              <option key={c.code} value={c.code}>{c.name} ({c.name_hi})</option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-[11px] font-mono uppercase text-forest/55 mb-1.5">Mandi</label>
          <select
            value={mandiCode}
            onChange={(e) => setMandiCode(e.target.value)}
            className="w-full px-3.5 py-2.5 rounded-xl bg-ivory-paper border border-ivory-line text-sm font-medium outline-none focus:border-forest"
          >
            {mandis.map((m) => (
              <option key={m.code} value={m.code}>{m.name} ({m.state})</option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-[11px] font-mono uppercase text-forest/55 mb-1.5">Forecast Horizon</label>
          <div className="grid grid-cols-4 gap-1.5">
            {[15, 30, 60, 90].map((d) => (
              <button
                key={d}
                onClick={() => setHorizon(d)}
                className={`py-2.5 rounded-xl text-xs font-mono font-bold border transition-all ${
                  horizon === d ? "bg-forest text-gold border-forest" : "bg-ivory-paper border-ivory-line text-forest/70"
                }`}
              >
                {d}d
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Metrics */}
      {data && (
        <>
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="rounded-[22px] glass-v-light-frost p-5">
              <div className="text-[11px] font-mono uppercase text-forest/55">Current Spot Modal</div>
              <div className="text-2xl font-mono font-bold text-forest mt-1 tabular-nums">{formatINR(data.current_modal_price)}</div>
              <div className="text-[11px] text-forest/55 mt-1">{data.mandi_name}</div>
            </div>
            <div className="rounded-[22px] glass-v-forest p-5">
              <div className="text-[11px] font-mono uppercase text-gold">Expected ({data.horizon_days}d)</div>
              <div className="text-2xl font-mono font-bold text-white mt-1 tabular-nums">{formatINR(data.expected_price)}</div>
              <div className="text-[11px] font-mono mt-1 flex items-center gap-1 text-sage-soft">
                {data.expected_change_pct >= 0 ? <TrendingUp className="w-3.5 h-3.5" /> : <TrendingDown className="w-3.5 h-3.5 text-gold" />}
                {data.expected_change_pct >= 0 ? "+" : ""}{data.expected_change_pct}% ({data.trend_direction})
              </div>
            </div>
            <div className="rounded-[22px] glass-v-light-frost p-5">
              <div className="text-[11px] font-mono uppercase text-forest/55">90% Uncertainty Band</div>
              <div className="text-lg font-mono font-bold text-forest mt-1 tabular-nums">
                {formatINR(data.lower_bound)} – {formatINR(data.upper_bound)}
              </div>
              <div className="text-[11px] text-forest/55 mt-1">Lower to Upper estimate</div>
            </div>
            <div className="rounded-[22px] glass-v-light-frost p-5">
              <div className="text-[11px] font-mono uppercase text-forest/55">Walk-Forward Backtest</div>
              <div className="text-xl font-mono font-bold text-forest mt-1">MAPE {data.mape ?? "—"}%</div>
              <div className="text-[11px] mt-1 flex items-center gap-1">
                {data.beats_baseline ? (
                  <span className="text-sage-olive font-semibold inline-flex items-center gap-1">
                    <CheckCircle2 className="w-3.5 h-3.5" /> Beats baseline
                  </span>
                ) : (
                  <span className="text-gold-dark font-semibold inline-flex items-center gap-1">
                    <AlertCircle className="w-3.5 h-3.5" /> Blended w/ baseline
                  </span>
                )}
              </div>
            </div>
          </div>

          <div className="rounded-[24px] glass-v-chart p-5 sm:p-6">
            <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
              <div>
                <h2 className="font-bold text-base text-forest">{data.model_name}</h2>
                <p className="text-xs text-forest/60 mt-0.5">{data.confidence_note}</p>
              </div>
              <span className="text-[10px] font-mono px-2.5 py-1 rounded-full bg-gold/20 text-forest uppercase border border-gold/40">
                {data.data_sufficiency} history · {data.data_mode}
              </span>
            </div>
            {loading ? (
              <div className="h-[340px] flex items-center justify-center text-sm text-forest/50">Recomputing forecast…</div>
            ) : (
              <ForecastFanChart history={data.historical_tail} forecast={data.forecast_points} height={340} />
            )}
          </div>

          <div className="grid md:grid-cols-2 gap-6">
            <div className="rounded-[22px] glass-v-dashboard p-5 text-sm">
              <div className="text-xs font-mono uppercase text-sage-olive font-semibold mb-3">Evaluation Diagnostics</div>
              <div className="space-y-2 font-mono text-xs">
                <div className="flex justify-between py-1.5 border-b border-ivory-line">
                  <span className="text-forest/60">Model MAE / WAPE</span>
                  <span className="font-bold text-forest">{formatINR(data.mae)}/qtl · {data.wape ?? "—"}%</span>
                </div>
                <div className="flex justify-between py-1.5 border-b border-ivory-line">
                  <span className="text-forest/60">Naive / Seasonal Naive</span>
                  <span className="font-bold text-forest">{formatINR(data.baseline_mae)} / {formatINR(data.seasonal_naive_mae)}</span>
                </div>
                <div className="flex justify-between py-1.5 border-b border-ivory-line">
                  <span className="text-forest/60">RMSE</span>
                  <span className="font-bold text-forest">{formatINR(data.rmse)}/qtl</span>
                </div>
                <div className="flex justify-between py-1.5 border-b border-ivory-line">
                  <span className="text-forest/60">History Range (n={data.observation_count ?? "—"})</span>
                  <span className="font-bold text-forest">{data.history_start_date || "—"} → {data.history_end_date || "—"}</span>
                </div>
                <div className="flex justify-between py-1.5 border-b border-ivory-line">
                  <span className="text-forest/60">Validation Period</span>
                  <span className="font-bold text-forest truncate max-w-[210px]">{data.validation_period || "—"}</span>
                </div>
                <div className="flex justify-between py-1.5">
                  <span className="text-forest/60">Source Lineage</span>
                  <span className="font-bold text-sage-olive">{data.source_id || data.data_mode} (v{data.model_version || "2.0.0"})</span>
                </div>
              </div>
            </div>
            <div className="rounded-2xl bg-gold/15 border border-gold/45 p-5">
              <div className="text-xs font-mono uppercase text-forest font-bold mb-2.5">Forecast Limitations</div>
              <ul className="space-y-1.5 text-xs text-forest/80 list-disc pl-5 leading-relaxed">
                {data.limitations.map((lim, i) => (
                  <li key={i}>{lim}</li>
                ))}
              </ul>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
