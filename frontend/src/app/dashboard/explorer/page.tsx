"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, MapPin, Navigation, Truck } from "lucide-react";
import { api } from "@/lib/api";
import { IndiaMandiMap } from "@/components/maps/IndiaMandiMap";
import { formatINR, formatNumber } from "@/lib/utils";
import type { CommodityPrice, Crop, Mandi } from "@/lib/types";

export default function MarketExplorerPage() {
  const [crops, setCrops] = useState<Crop[]>([]);
  const [mandis, setMandis] = useState<Mandi[]>([]);
  const [prices, setPrices] = useState<CommodityPrice[]>([]);
  const [cropCode, setCropCode] = useState("wheat");
  const [localCode, setLocalCode] = useState("indore");
  const [destCode, setDestCode] = useState("azadpur");
  const [qty, setQty] = useState(100);
  const [routeEst, setRouteEst] = useState<Record<string, any> | null>(null);

  useEffect(() => {
    Promise.all([api.commodities(), api.markets()])
      .then(([c, m]) => {
        setCrops(c);
        setMandis(m);
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    api.prices({ crop: cropCode }).then(setPrices).catch(() => {});
  }, [cropCode]);

  useEffect(() => {
    api
      .estimateLogistics(localCode, destCode, Math.max(1, qty))
      .then(setRouteEst)
      .catch(() => setRouteEst(null));
  }, [localCode, destCode, qty]);

  const localPrice = prices.find((p) => p.mandi_code === localCode);
  const destPrice = prices.find((p) => p.mandi_code === destCode);
  const spreadPerQ = (destPrice?.modal_price || 0) - (localPrice?.modal_price || 0);
  const grossSpreadTotal = spreadPerQ * qty;
  const estNetGain = grossSpreadTotal - (routeEst?.total_estimated_cost_inr || 0);

  return (
    <div className="space-y-6">
      <div>
        <div className="text-xs font-mono uppercase tracking-[0.2em] text-sage-olive font-semibold">
          Agent 03 · Spatial Market Intelligence
        </div>
        <h1 className="font-serif text-3xl text-forest mt-1">Market Explorer</h1>
        <p className="text-sm text-forest/65 mt-1">
          Explore 18 mapped APMC mandis across India, inspect route distances, and estimate whether inter-mandi spreads cover freight.
        </p>
      </div>

      {/* Controls */}
      <div className="rounded-[22px] glass-v-dashboard p-4 grid sm:grid-cols-4 gap-3">
        <div>
          <label className="text-[10px] font-mono uppercase text-forest/55">Commodity</label>
          <select value={cropCode} onChange={(e) => setCropCode(e.target.value)} className="w-full px-3 py-2 rounded-xl bg-ivory-paper border border-ivory-line text-sm font-medium mt-1">
            {crops.map((c) => <option key={c.code} value={c.code}>{c.name}</option>)}
          </select>
        </div>
        <div>
          <label className="text-[10px] font-mono uppercase text-forest/55">Origin Mandi</label>
          <select value={localCode} onChange={(e) => setLocalCode(e.target.value)} className="w-full px-3 py-2 rounded-xl bg-ivory-paper border border-ivory-line text-sm font-medium mt-1">
            {mandis.map((m) => <option key={m.code} value={m.code}>{m.name}</option>)}
          </select>
        </div>
        <div>
          <label className="text-[10px] font-mono uppercase text-forest/55">Destination Mandi</label>
          <select value={destCode} onChange={(e) => setDestCode(e.target.value)} className="w-full px-3 py-2 rounded-xl bg-ivory-paper border border-ivory-line text-sm font-medium mt-1">
            {mandis.filter((m) => m.code !== localCode).map((m) => <option key={m.code} value={m.code}>{m.name}</option>)}
          </select>
        </div>
        <div>
          <label className="text-[10px] font-mono uppercase text-forest/55">Lot Size (Quintals)</label>
          <input type="number" min={1} value={qty} onChange={(e) => setQty(Number(e.target.value))} className="w-full px-3 py-2 rounded-xl bg-ivory-paper border border-ivory-line text-sm font-mono font-bold mt-1" />
        </div>
      </div>

      <div className="grid lg:grid-cols-12 gap-6 items-start">
        <div className="lg:col-span-7">
          <IndiaMandiMap
            mandis={mandis}
            prices={prices}
            selectedLocal={localCode}
            selectedDest={destCode}
            onSelectMandi={(code) => {
              if (code !== localCode) setDestCode(code);
            }}
          />
        </div>

        <div className="lg:col-span-5 space-y-4">
          <div className="rounded-[24px] glass-v-forest p-6 space-y-4">
            <div className="flex items-center gap-2 text-xs font-mono text-gold uppercase">
              <Navigation className="w-4 h-4" /> Corridor Evaluation
            </div>
            <div className="flex items-center justify-between text-sm font-semibold">
              <span>{localPrice?.mandi_name || localCode}</span>
              <ArrowRight className="w-4 h-4 text-gold" />
              <span className="text-gold">{destPrice?.mandi_name || destCode}</span>
            </div>

            <div className="grid grid-cols-2 gap-3 text-xs">
              <div className="rounded-xl bg-white/5 border border-white/10 p-3">
                <div className="text-ivory/55">Road Distance</div>
                <div className="text-xl font-mono font-bold text-white mt-0.5">
                  {routeEst ? `${formatNumber(routeEst.distance_km, 1)} km` : "—"}
                </div>
              </div>
              <div className="rounded-xl bg-white/5 border border-white/10 p-3">
                <div className="text-ivory/55">Est. Travel</div>
                <div className="text-xl font-mono font-bold text-white mt-0.5">
                  {routeEst ? `${(routeEst.duration_minutes / 60).toFixed(1)} hrs` : "—"}
                </div>
              </div>
            </div>

            <div className="space-y-2 text-xs font-mono pt-2 border-t border-white/10">
              <div className="flex justify-between">
                <span className="text-ivory/65">Vehicle Tier</span>
                <span className="text-white">{routeEst ? `${routeEst.trips}× ${routeEst.vehicle_type}` : "—"}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-ivory/65">Gross Spread ({qty} qtl)</span>
                <span className={grossSpreadTotal >= 0 ? "text-sage-soft" : "text-red-300"}>
                  {grossSpreadTotal >= 0 ? "+" : ""}{formatINR(grossSpreadTotal)}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-ivory/65">Est. Freight + Toll + Unload</span>
                <span className="text-ivory/90">-{formatINR(routeEst?.total_estimated_cost_inr)}</span>
              </div>
              <div className="flex justify-between pt-2 border-t border-white/15 text-sm font-bold">
                <span className="text-gold">Est. Net Corridor Edge</span>
                <span className={estNetGain >= 0 ? "text-sage-soft" : "text-red-300"}>
                  {estNetGain >= 0 ? "+" : ""}{formatINR(estNetGain)}
                </span>
              </div>
            </div>

            <div className="text-[10px] text-ivory/55 flex items-center gap-1.5">
              <Truck className="w-3.5 h-3.5 text-gold shrink-0" />
              <span>{routeEst?.source || "Estimating route…"}</span>
            </div>

            <Link
              href={`/dashboard/advisor?crop=${cropCode}&qty=${qty}`}
              className="w-full py-2.5 rounded-xl bg-gold text-forest text-xs font-bold flex items-center justify-center gap-2 hover:bg-gold-light transition-colors"
            >
              Run Full 6-Agent Check <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>

          <div className="rounded-[22px] glass-v-dashboard p-5">
            <div className="flex items-center gap-2 font-bold text-sm text-forest mb-3">
              <MapPin className="w-4 h-4 text-sage-olive" /> Highest Priced Alternatives
            </div>
            <div className="space-y-2 max-h-64 overflow-y-auto pr-1">
              {prices.slice(0, 8).map((p) => (
                <button
                  key={p.id}
                  onClick={() => p.mandi_code !== localCode && setDestCode(p.mandi_code)}
                  className={`w-full flex items-center justify-between px-3 py-2 rounded-xl border text-left text-xs transition-colors ${
                    p.mandi_code === destCode ? "bg-gold/20 border-gold" : "border-ivory-line hover:bg-ivory-paper"
                  }`}
                >
                  <div>
                    <div className="font-semibold text-forest">{p.mandi_name}</div>
                    <div className="text-[10px] text-forest/55">{p.state}</div>
                  </div>
                  <div className="font-mono font-bold text-forest">{formatINR(p.modal_price)}/qtl</div>
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
