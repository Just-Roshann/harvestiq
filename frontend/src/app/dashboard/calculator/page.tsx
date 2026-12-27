"use client";

import React, { useEffect, useState } from "react";
import { Calculator, RefreshCw } from "lucide-react";
import { api } from "@/lib/api";
import { ExpenseBreakdownChart, StrategyComparisonChart } from "@/components/charts/Charts";
import { formatINR, formatSignedINR, riskBadgeStyles } from "@/lib/utils";
import type { ProfitCalculationResponse, UnitType } from "@/lib/types";

export default function ProfitCalculatorPage() {
  const [cropCode, setCropCode] = useState("wheat");
  const [quantity, setQuantity] = useState(100);
  const [unit, setUnit] = useState<UnitType>("quintal");
  const [currentPrice, setCurrentPrice] = useState(2580);
  const [futurePrice, setFuturePrice] = useState(2760);
  const [destPrice, setDestPrice] = useState(2890);
  const [storageDays, setStorageDays] = useState(30);
  const [storageCostMonth, setStorageCostMonth] = useState(26);
  const [lossPct, setLossPct] = useState(0.85);
  const [localTransport, setLocalTransport] = useState(1800);
  const [altTransport, setAltTransport] = useState(16500);
  const [handlingPerQ, setHandlingPerQ] = useState(18);
  const [marketFeePct, setMarketFeePct] = useState(1.5);
  const [commissionPct, setCommissionPct] = useState(2.0);
  const [altLoadExtra, setAltLoadExtra] = useState(2200);

  const [result, setResult] = useState<ProfitCalculationResponse | null>(null);
  const [loading, setLoading] = useState(false);

  const compute = () => {
    setLoading(true);
    api
      .calculateProfit({
        crop_code: cropCode,
        quantity: Math.max(0.1, Number(quantity) || 1),
        unit,
        current_local_price: Math.max(1, Number(currentPrice) || 1),
        future_expected_price: Math.max(1, Number(futurePrice) || 1),
        destination_price: Math.max(1, Number(destPrice) || 1),
        storage_days: Math.max(0, Number(storageDays) || 0),
        storage_cost_per_q_per_month: Math.max(0, Number(storageCostMonth) || 0),
        estimated_loss_percent: Math.max(0, Math.min(60, Number(lossPct) || 0)),
        local_transport_cost: Math.max(0, Number(localTransport) || 0),
        alt_transport_cost: Math.max(0, Number(altTransport) || 0),
        handling_cost_per_quintal: Math.max(0, Number(handlingPerQ) || 0),
        market_fee_percent: Math.max(0, Number(marketFeePct) || 0),
        commission_percent: Math.max(0, Number(commissionPct) || 0),
        loading_unloading_alt_extra: Math.max(0, Number(altLoadExtra) || 0),
      })
      .then(setResult)
      .catch(() => {})
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    const timer = setTimeout(compute, 220);
    return () => clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [cropCode, quantity, unit, currentPrice, futurePrice, destPrice, storageDays, storageCostMonth, lossPct, localTransport, altTransport, handlingPerQ, marketFeePct, commissionPct, altLoadExtra]);

  const inputCls =
    "w-full px-3 py-2 rounded-xl bg-ivory-paper border border-ivory-line text-sm font-mono font-semibold text-forest outline-none focus:border-forest";

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-3">
        <div>
          <div className="text-xs font-mono uppercase tracking-[0.2em] text-sage-olive font-semibold">
            Agent 05 · Deterministic Financial Engine
          </div>
          <h1 className="font-serif text-3xl text-forest mt-1">Profit Calculator</h1>
          <p className="text-sm text-forest/65 mt-1">
            Simulate all three post-harvest strategies with Python Decimal arithmetic. Spoilage reduces saleable volume without double-counting.
          </p>
        </div>
        <button
          onClick={compute}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-white border border-ivory-line text-xs font-semibold text-forest hover:bg-ivory-paper self-start"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} /> Recalculate
        </button>
      </div>

      <div className="grid lg:grid-cols-12 gap-6 items-start">
        {/* Input Controls */}
        <div className="lg:col-span-4 rounded-[24px] glass-v-dashboard p-5 space-y-4">
          <div className="flex items-center gap-2 font-bold text-sm text-forest pb-2 border-b border-ivory-line">
            <Calculator className="w-4 h-4 text-sage-olive" /> Inputs & Assumptions
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="text-[10px] font-mono uppercase text-forest/55">Crop</label>
              <select value={cropCode} onChange={(e) => setCropCode(e.target.value)} className={inputCls}>
                <option value="wheat">Wheat</option>
                <option value="soybean">Soybean</option>
                <option value="mustard">Mustard</option>
                <option value="onion">Onion</option>
                <option value="tomato">Tomato</option>
              </select>
            </div>
            <div>
              <label className="text-[10px] font-mono uppercase text-forest/55">Unit</label>
              <select value={unit} onChange={(e) => setUnit(e.target.value as UnitType)} className={inputCls}>
                <option value="quintal">Quintal</option>
                <option value="metric_ton">Metric Ton</option>
                <option value="kg">Kg</option>
              </select>
            </div>
          </div>

          <div>
            <label className="text-[10px] font-mono uppercase text-forest/55">Quantity ({unit})</label>
            <input type="number" min={1} value={quantity} onChange={(e) => setQuantity(Number(e.target.value))} className={inputCls} />
          </div>

          <div className="grid grid-cols-3 gap-2">
            <div>
              <label className="text-[10px] font-mono uppercase text-forest/55">Spot ₹/q</label>
              <input type="number" value={currentPrice} onChange={(e) => setCurrentPrice(Number(e.target.value))} className={inputCls} />
            </div>
            <div>
              <label className="text-[10px] font-mono uppercase text-forest/55">Future ₹/q</label>
              <input type="number" value={futurePrice} onChange={(e) => setFuturePrice(Number(e.target.value))} className={inputCls} />
            </div>
            <div>
              <label className="text-[10px] font-mono uppercase text-forest/55">Alt ₹/q</label>
              <input type="number" value={destPrice} onChange={(e) => setDestPrice(Number(e.target.value))} className={inputCls} />
            </div>
          </div>

          <div>
            <div className="flex justify-between text-[10px] font-mono mb-1">
              <span className="text-forest/55 uppercase">Storage Days</span>
              <span className="font-bold text-forest">{storageDays} d</span>
            </div>
            <input type="range" min={0} max={150} value={storageDays} onChange={(e) => setStorageDays(Number(e.target.value))} className="hiq-slider" />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="text-[10px] font-mono uppercase text-forest/55">Storage ₹/q/mo</label>
              <input type="number" value={storageCostMonth} onChange={(e) => setStorageCostMonth(Number(e.target.value))} className={inputCls} />
            </div>
            <div>
              <label className="text-[10px] font-mono uppercase text-forest/55">Loss Rate (%)</label>
              <input type="number" step="0.1" value={lossPct} onChange={(e) => setLossPct(Number(e.target.value))} className={inputCls} />
            </div>
            <div>
              <label className="text-[10px] font-mono uppercase text-forest/55">Local Transp. ₹</label>
              <input type="number" value={localTransport} onChange={(e) => setLocalTransport(Number(e.target.value))} className={inputCls} />
            </div>
            <div>
              <label className="text-[10px] font-mono uppercase text-forest/55">Alt Freight ₹</label>
              <input type="number" value={altTransport} onChange={(e) => setAltTransport(Number(e.target.value))} className={inputCls} />
            </div>
            <div>
              <label className="text-[10px] font-mono uppercase text-forest/55">Handling ₹/q</label>
              <input type="number" value={handlingPerQ} onChange={(e) => setHandlingPerQ(Number(e.target.value))} className={inputCls} />
            </div>
            <div>
              <label className="text-[10px] font-mono uppercase text-forest/55">Alt Unload ₹</label>
              <input type="number" value={altLoadExtra} onChange={(e) => setAltLoadExtra(Number(e.target.value))} className={inputCls} />
            </div>
            <div>
              <label className="text-[10px] font-mono uppercase text-forest/55">Mandi Fee %</label>
              <input type="number" step="0.1" value={marketFeePct} onChange={(e) => setMarketFeePct(Number(e.target.value))} className={inputCls} />
            </div>
            <div>
              <label className="text-[10px] font-mono uppercase text-forest/55">Commission %</label>
              <input type="number" step="0.1" value={commissionPct} onChange={(e) => setCommissionPct(Number(e.target.value))} className={inputCls} />
            </div>
          </div>
        </div>

        {/* Results Panel */}
        <div className="lg:col-span-8 space-y-6">
          {result && (
            <>
              <div className="grid md:grid-cols-3 gap-4">
                {result.strategies.map((s) => {
                  const isBest = s.rank === 1;
                  return (
                    <div
                      key={s.strategy_key}
                      className={`rounded-[22px] p-5 transition-all ${
                        isBest ? "glass-v-forest border-gold/60" : "glass-v-light-frost"
                      }`}
                    >
                      <div className="flex items-center justify-between mb-2">
                        <span className={`text-[10px] font-mono font-bold px-2 py-0.5 rounded-full ${isBest ? "bg-gold text-forest" : "bg-ivory-paper text-forest/70"}`}>
                          #{s.rank}
                        </span>
                        <span className={`text-[10px] font-mono uppercase px-2 py-0.5 rounded border ${isBest ? "text-gold border-gold/40" : riskBadgeStyles(s.risk_level)}`}>
                          {s.risk_level}
                        </span>
                      </div>
                      <div className="font-bold text-sm">{s.label}</div>
                      <div className="text-2xl font-mono font-bold tabular-nums mt-2">{formatINR(s.net_return_inr)}</div>
                      <div className={`text-[11px] font-mono mt-1 ${isBest ? "text-sage-soft" : "text-sage-olive"}`}>
                        {formatSignedINR(s.difference_vs_sell_now_inr)} vs spot ({s.roi_vs_immediate_pct >= 0 ? "+" : ""}{s.roi_vs_immediate_pct}%)
                      </div>
                      <div className={`mt-3 pt-3 border-t text-[11px] space-y-1 font-mono ${isBest ? "border-white/10 text-ivory/75" : "border-ivory-line text-forest/65"}`}>
                        <div className="flex justify-between"><span>Eff. Qty</span><span>{s.effective_quantity_quintals} qtl</span></div>
                        <div className="flex justify-between"><span>Gross</span><span>{formatINR(s.gross_revenue_inr)}</span></div>
                        <div className="flex justify-between"><span>Expenses</span><span>-{formatINR(s.expenses.total_expenses_inr)}</span></div>
                        <div className="flex justify-between"><span>₹ / qtl Net</span><span>{formatINR(s.net_return_per_quintal_inr)}</span></div>
                      </div>
                    </div>
                  );
                })}
              </div>

              <div className="grid md:grid-cols-2 gap-5">
                <div className="rounded-[22px] glass-v-chart p-5">
                  <h3 className="font-serif text-base text-forest mb-3">Downside / Base / Upside Net Return</h3>
                  <StrategyComparisonChart
                    height={250}
                    items={result.strategies.map((s) => ({
                      label: s.label.replace(" & Sell", ""),
                      net: s.net_return_inr,
                      downside: s.downside_net_return_inr,
                      upside: s.upside_net_return_inr,
                      isBest: s.rank === 1,
                    }))}
                  />
                </div>
                <div className="rounded-[22px] glass-v-chart p-5">
                  <h3 className="font-serif text-base text-forest mb-3">Cost Structure Breakdown</h3>
                  <ExpenseBreakdownChart
                    height={250}
                    items={result.strategies.map((s) => ({
                      label: s.label.replace(" & Sell", ""),
                      transport: s.expenses.transport_inr,
                      handling: s.expenses.handling_and_loading_inr,
                      storage: s.expenses.storage_inr,
                      fees: s.expenses.market_fee_inr + s.expenses.commission_inr,
                    }))}
                  />
                </div>
              </div>

              <div className="rounded-2xl bg-ivory border border-ivory-line p-4 text-xs text-forest/75 leading-relaxed">
                <strong>Calculation Disclaimer:</strong> {result.disclaimer}
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
