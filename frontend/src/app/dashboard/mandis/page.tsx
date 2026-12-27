"use client";

import React, { useEffect, useMemo, useState } from "react";
import { Download, Search, Store, TrendingUp } from "lucide-react";
import { api } from "@/lib/api";
import { PriceHistoryChart } from "@/components/charts/Charts";
import { GlassPanel } from "@/components/ui/GlassPanel";
import { FinancialMetric } from "@/components/motion/ElasticPrimitives";
import { formatINR, formatNumber } from "@/lib/utils";
import type { CommodityPrice, Crop, HistoricalSeries } from "@/lib/types";

export default function MandiIntelligencePage() {
  const [crops, setCrops] = useState<Crop[]>([]);
  const [prices, setPrices] = useState<CommodityPrice[]>([]);
  const [cropFilter, setCropFilter] = useState<string>("wheat");
  const [stateFilter, setStateFilter] = useState<string>("");
  const [search, setSearch] = useState("");
  const [selectedRow, setSelectedRow] = useState<CommodityPrice | null>(null);
  const [history, setHistory] = useState<HistoricalSeries | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.commodities().then(setCrops).catch(() => {});
  }, []);

  useEffect(() => {
    setLoading(true);
    api
      .prices({
        crop: cropFilter || undefined,
        state: stateFilter || undefined,
        search: search || undefined,
      })
      .then((rows) => {
        setPrices(rows);
        if (rows.length > 0 && (!selectedRow || !rows.some((r) => r.id === selectedRow.id))) {
          setSelectedRow(rows[0]);
        }
      })
      .catch(() => setPrices([]))
      .finally(() => setLoading(false));
  }, [cropFilter, stateFilter, search]);

  useEffect(() => {
    if (!selectedRow) return;
    api.priceHistory(selectedRow.crop_code, selectedRow.mandi_code, 90).then(setHistory).catch(() => setHistory(null));
  }, [selectedRow]);

  const states = useMemo(() => Array.from(new Set(prices.map((p) => p.state))).sort(), [prices]);
  const avgModal = prices.length ? prices.reduce((s, r) => s + r.modal_price, 0) / prices.length : 0;
  const maxModal = prices.length ? Math.max(...prices.map((r) => r.modal_price)) : 0;
  const minModal = prices.length ? Math.min(...prices.map((r) => r.modal_price)) : 0;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <div className="type-eyebrow text-sage-olive">Agent 01 · Market Intelligence</div>
          <h1 className="font-serif text-3xl sm:text-4xl text-forest mt-1">Mandi Intelligence</h1>
          <p className="text-sm text-forest/65 mt-1">
            Compare min, modal, and max prices across APMC mandis with source transparency and CSV export.
          </p>
        </div>
        <a
          href={api.pricesCsvUrl(cropFilter || undefined, stateFilter || undefined)}
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-forest text-ivory-paper text-xs font-semibold hover:bg-forest-soft transition-colors self-start sm:self-auto"
        >
          <Download className="w-4 h-4 text-gold" /> Download CSV
        </a>
      </div>

      {/* Glass Filter Bar */}
      <GlassPanel variant="dashboard-elevated" className="p-4 grid sm:grid-cols-12 gap-3">
        <div className="sm:col-span-5 relative">
          <Search className="w-4 h-4 text-forest/45 absolute left-3.5 top-1/2 -translate-y-1/2" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search mandi, district, state…"
            className="w-full pl-10 pr-3 py-2.5 rounded-xl bg-white/75 border border-forest/10 text-sm outline-none focus:border-forest"
          />
        </div>
        <div className="sm:col-span-4">
          <select value={cropFilter} onChange={(e) => setCropFilter(e.target.value)} className="w-full px-3 py-2.5 rounded-xl bg-white/75 border border-forest/10 text-sm outline-none focus:border-forest">
            <option value="">All Commodities</option>
            {crops.map((c) => <option key={c.code} value={c.code}>{c.name} ({c.name_hi})</option>)}
          </select>
        </div>
        <div className="sm:col-span-3">
          <select value={stateFilter} onChange={(e) => setStateFilter(e.target.value)} className="w-full px-3 py-2.5 rounded-xl bg-white/75 border border-forest/10 text-sm outline-none focus:border-forest">
            <option value="">All States</option>
            {states.map((st) => <option key={st} value={st}>{st}</option>)}
          </select>
        </div>
      </GlassPanel>

      {/* Glass KPI Strip */}
      <div className="grid sm:grid-cols-4 gap-4">
        <GlassPanel variant="light-frost" specular className="p-4">
          <div className="text-[10.5px] font-mono uppercase text-forest/55">Records Matched</div>
          <div className="text-2xl font-mono font-bold text-forest mt-1 tabular-nums">{prices.length}</div>
        </GlassPanel>
        <GlassPanel variant="light-frost" specular className="p-4">
          <div className="text-[10.5px] font-mono uppercase text-forest/55">Average Modal</div>
          <FinancialMetric value={avgModal} className="text-2xl font-bold text-forest block mt-1" />
        </GlassPanel>
        <GlassPanel variant="forest-glass" specular className="p-4">
          <div className="text-[10.5px] font-mono uppercase text-gold">Highest Modal</div>
          <FinancialMetric value={maxModal} className="text-2xl font-bold text-white block mt-1" />
        </GlassPanel>
        <GlassPanel variant="light-frost" specular className="p-4">
          <div className="text-[10.5px] font-mono uppercase text-forest/55">Price Spread</div>
          <FinancialMetric value={maxModal - minModal} className="text-2xl font-bold text-gold-dark block mt-1" />
        </GlassPanel>
      </div>

      {selectedRow && (
        <GlassPanel variant="chart-glass" specular className="p-5 sm:p-6">
          <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
            <div>
              <h2 className="font-serif text-xl text-forest flex items-center gap-2">
                <TrendingUp className="w-4 h-4 text-sage-olive" />
                {selectedRow.crop_name} at {selectedRow.mandi_name} ({selectedRow.state})
              </h2>
              <p className="text-xs text-forest/55 mt-0.5">
                Source: {selectedRow.source} · Date: {selectedRow.market_date} · Mode: {selectedRow.data_mode.toUpperCase()}
              </p>
            </div>
            <div className="flex items-center gap-2 text-xs font-mono">
              <span className="px-2.5 py-1 rounded-lg bg-white/75 border border-forest/10">Min {formatINR(selectedRow.min_price)}</span>
              <span className="px-2.5 py-1 rounded-lg bg-forest text-gold font-bold">Modal {formatINR(selectedRow.modal_price)}</span>
              <span className="px-2.5 py-1 rounded-lg bg-gold/30 border border-gold/45">Max {formatINR(selectedRow.max_price)}</span>
            </div>
          </div>
          {history ? <PriceHistoryChart data={history.points} height={260} /> : <div className="h-[260px] flex items-center justify-center text-sm text-forest/45">Loading 90-day trend…</div>}
        </GlassPanel>
      )}

      <GlassPanel variant="dashboard-elevated" className="overflow-hidden">
        <div className="px-5 py-4 border-b border-forest/10 flex items-center justify-between">
          <div className="font-serif text-lg text-forest flex items-center gap-2">
            <Store className="w-4 h-4 text-sage-olive" /> Mandi Comparison Table
          </div>
          <span className="text-[10px] font-mono px-2.5 py-0.5 rounded-full bg-gold/25 text-forest border border-gold/40">INR / QUINTAL</span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-white/45 text-left text-[10.5px] font-mono uppercase tracking-wider text-forest/55">
                <th className="px-4 py-3">Commodity</th>
                <th className="px-4 py-3">Mandi</th>
                <th className="px-4 py-3">State</th>
                <th className="px-4 py-3 text-right">Min</th>
                <th className="px-4 py-3 text-right">Modal</th>
                <th className="px-4 py-3 text-right">Max</th>
                <th className="px-4 py-3 text-right">Arrivals</th>
                <th className="px-4 py-3">Mode</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-forest/5">
              {loading ? (
                <tr><td colSpan={8} className="py-10 text-center text-forest/50">Loading market records…</td></tr>
              ) : prices.length === 0 ? (
                <tr><td colSpan={8} className="py-10 text-center text-forest/50">No matching mandi prices found.</td></tr>
              ) : (
                prices.map((row) => {
                  const active = selectedRow?.id === row.id;
                  return (
                    <tr
                      key={row.id}
                      onClick={() => setSelectedRow(row)}
                      className={`cursor-pointer transition-colors ${active ? "bg-gold/20" : "hover:bg-white/55"}`}
                    >
                      <td className="px-4 py-3 font-semibold text-forest">{row.crop_name}</td>
                      <td className="px-4 py-3 font-medium text-forest">{row.mandi_name}</td>
                      <td className="px-4 py-3 text-forest/65">{row.state}</td>
                      <td className="px-4 py-3 text-right font-mono text-forest/70 tabular-nums">{formatINR(row.min_price)}</td>
                      <td className="px-4 py-3 text-right font-mono font-bold text-forest tabular-nums">{formatINR(row.modal_price)}</td>
                      <td className="px-4 py-3 text-right font-mono text-sage-olive tabular-nums">{formatINR(row.max_price)}</td>
                      <td className="px-4 py-3 text-right font-mono text-forest/65 tabular-nums">{formatNumber(row.arrivals_quintals, 0)}</td>
                      <td className="px-4 py-3">
                        <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-gold/20 text-forest uppercase">{row.data_mode}</span>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </GlassPanel>
    </div>
  );
}
