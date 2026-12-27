"use client";

import React from "react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ComposedChart,
  Legend,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { ForecastPoint, HistoricalPoint } from "@/lib/types";
import { formatINR, formatShortDate } from "@/lib/utils";

const CustomTooltipBox = ({ active, payload, label }: any) => {
  if (!active || !payload?.length) return null;
  return (
    <div className="rounded-2xl glass-v-obsidian px-4 py-3 text-xs border border-gold/35">
      <div className="font-mono text-[10.5px] uppercase tracking-wider text-gold mb-2">{label}</div>
      <div className="space-y-1.5">
        {payload.map((entry: any, i: number) => {
          if (entry.value === null || entry.value === undefined) return null;
          if (entry.dataKey === "bandRange") return null;
          return (
            <div key={i} className="flex items-center justify-between gap-5">
              <span className="flex items-center gap-2 text-ivory/80">
                <span className="w-2 h-2 rounded-full" style={{ background: entry.color || "#D2B77C" }} />
                {entry.name}
              </span>
              <span className="font-mono font-semibold tabular-nums text-white">
                {typeof entry.value === "number" ? formatINR(entry.value) : entry.value}
              </span>
            </div>
          );
        })}
      </div>
    </div>
  );
};

export function PriceHistoryChart({
  data,
  height = 290,
}: {
  data: HistoricalPoint[];
  height?: number;
}) {
  const formatted = data.map((d) => ({
    ...d,
    label: formatShortDate(d.date),
  }));
  return (
    <ResponsiveContainer width="100%" height={height}>
      <AreaChart data={formatted} margin={{ top: 10, right: 12, left: 0, bottom: 0 }}>
        <defs>
          <linearGradient id="hiqModalGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="5%" stopColor="#14231E" stopOpacity={0.28} />
            <stop offset="95%" stopColor="#14231E" stopOpacity={0.01} />
          </linearGradient>
          <linearGradient id="hiqGoldGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="5%" stopColor="#D2B77C" stopOpacity={0.32} />
            <stop offset="95%" stopColor="#D2B77C" stopOpacity={0.01} />
          </linearGradient>
        </defs>
        <CartesianGrid strokeDasharray="3 5" stroke="rgba(20,35,30,0.08)" vertical={false} />
        <XAxis dataKey="label" tick={{ fontSize: 11, fill: "#4F5F58", fontFamily: "var(--font-jetbrains)" }} tickLine={false} axisLine={false} minTickGap={30} />
        <YAxis
          domain={["auto", "auto"]}
          tickFormatter={(v) => `₹${v}`}
          tick={{ fontSize: 11, fill: "#4F5F58", fontFamily: "var(--font-jetbrains)" }}
          tickLine={false}
          axisLine={false}
          width={64}
        />
        <Tooltip content={<CustomTooltipBox />} />
        <Area isAnimationActive={false} type="monotone" dataKey="max_price" name="Max Price" stroke="#C5A35F" strokeWidth={1.3} fill="url(#hiqGoldGrad)" dot={false} />
        <Area isAnimationActive={false} type="monotone" dataKey="modal_price" name="Modal Price" stroke="#14231E" strokeWidth={2.5} fill="url(#hiqModalGrad)" dot={false} activeDot={{ r: 5.5, fill: "#14231E", stroke: "#D2B77C", strokeWidth: 2.5 }} />
        <Line isAnimationActive={false} type="monotone" dataKey="min_price" name="Min Price" stroke="#7C9780" strokeWidth={1.4} strokeDasharray="4 4" dot={false} />
      </AreaChart>
    </ResponsiveContainer>
  );
}

/**
 * Seamless Forecast Fan Chart: anchors the first point of the forecast series
 * directly onto the final historical modal observation so there is ZERO gap.
 */
export function ForecastFanChart({
  history,
  forecast,
  height = 330,
}: {
  history: HistoricalPoint[];
  forecast: ForecastPoint[];
  height?: number;
}) {
  const histSlice = history.slice(-45);
  const lastHist = histSlice[histSlice.length - 1];

  const histRows = histSlice.map((h, idx) => {
    const isBridge = idx === histSlice.length - 1;
    return {
      label: formatShortDate(h.date),
      actual: h.modal_price,
      expected: isBridge ? h.modal_price : null,
      upper: isBridge ? h.modal_price : null,
      lower: isBridge ? h.modal_price : null,
      bandRange: isBridge ? ([h.modal_price, h.modal_price] as [number, number]) : null,
    };
  });

  const fcRows = forecast.map((f) => ({
    label: formatShortDate(f.date),
    actual: null as number | null,
    expected: f.expected_price,
    upper: f.upper_bound,
    lower: f.lower_bound,
    bandRange: [f.lower_bound, f.upper_bound] as [number, number],
  }));

  const combined = lastHist ? [...histRows, ...fcRows] : fcRows;

  return (
    <ResponsiveContainer width="100%" height={height}>
      <ComposedChart data={combined} margin={{ top: 12, right: 14, left: 0, bottom: 0 }}>
        <defs>
          <linearGradient id="hiqBandGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#D2B77C" stopOpacity={0.38} />
            <stop offset="100%" stopColor="#7C9780" stopOpacity={0.09} />
          </linearGradient>
        </defs>
        <CartesianGrid strokeDasharray="3 5" stroke="rgba(20,35,30,0.08)" vertical={false} />
        <XAxis dataKey="label" tick={{ fontSize: 11, fill: "#4F5F58", fontFamily: "var(--font-jetbrains)" }} tickLine={false} axisLine={false} minTickGap={28} />
        <YAxis
          domain={["auto", "auto"]}
          tickFormatter={(v) => `₹${v}`}
          tick={{ fontSize: 11, fill: "#4F5F58", fontFamily: "var(--font-jetbrains)" }}
          tickLine={false}
          axisLine={false}
          width={64}
        />
        <Tooltip content={<CustomTooltipBox />} />
        <Legend wrapperStyle={{ fontSize: 12, paddingTop: 10 }} />
        <Area isAnimationActive={false} type="monotone" dataKey="bandRange" name="Uncertainty Range" stroke="none" fill="url(#hiqBandGrad)" connectNulls />
        <Line isAnimationActive={false} type="monotone" dataKey="actual" name="Historical Modal" stroke="#14231E" strokeWidth={2.5} dot={false} connectNulls />
        <Line isAnimationActive={false} type="monotone" dataKey="expected" name="Forecast Expected" stroke="#628532" strokeWidth={2.5} strokeDasharray="6 4" dot={false} connectNulls />
        <Line isAnimationActive={false} type="monotone" dataKey="upper" name="Upper Bound" stroke="#C7A65E" strokeWidth={1.35} dot={false} connectNulls />
        <Line isAnimationActive={false} type="monotone" dataKey="lower" name="Lower Bound" stroke="#A63A32" strokeWidth={1.25} strokeDasharray="3 3" dot={false} connectNulls />
      </ComposedChart>
    </ResponsiveContainer>
  );
}

export function StrategyComparisonChart({
  items,
  height = 280,
}: {
  items: {
    label: string;
    net: number;
    downside: number;
    upside: number;
    isBest?: boolean;
  }[];
  height?: number;
}) {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={items} margin={{ top: 10, right: 12, left: 4, bottom: 0 }} barGap={6}>
        <CartesianGrid strokeDasharray="3 5" stroke="rgba(20,35,30,0.08)" vertical={false} />
        <XAxis dataKey="label" tick={{ fontSize: 11, fill: "#14231E", fontWeight: 600 }} tickLine={false} axisLine={false} />
        <YAxis tickFormatter={(v) => `₹${(v / 1000).toFixed(0)}k`} tick={{ fontSize: 11, fill: "#4F5F58", fontFamily: "var(--font-jetbrains)" }} tickLine={false} axisLine={false} width={58} />
        <Tooltip content={<CustomTooltipBox />} />
        <Legend wrapperStyle={{ fontSize: 12, paddingTop: 8 }} />
        <Bar isAnimationActive={false} dataKey="downside" name="Downside Case" fill="#BAC5BC" radius={[7, 7, 0, 0]} maxBarSize={36} />
        <Bar isAnimationActive={false} dataKey="net" name="Expected Net Return" radius={[7, 7, 0, 0]} maxBarSize={42}>
          {items.map((item, idx) => (
            <Cell key={idx} fill={item.isBest ? "#14231E" : "#6E8E72"} />
          ))}
        </Bar>
        <Bar isAnimationActive={false} dataKey="upside" name="Upside Case" fill="#D2B77C" radius={[7, 7, 0, 0]} maxBarSize={36} />
      </BarChart>
    </ResponsiveContainer>
  );
}

export function ExpenseBreakdownChart({
  items,
  height = 260,
}: {
  items: {
    label: string;
    transport: number;
    handling: number;
    storage: number;
    fees: number;
  }[];
  height?: number;
}) {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={items} margin={{ top: 8, right: 12, left: 4, bottom: 0 }}>
        <CartesianGrid strokeDasharray="3 5" stroke="rgba(20,35,30,0.08)" vertical={false} />
        <XAxis dataKey="label" tick={{ fontSize: 11, fill: "#14231E", fontWeight: 600 }} tickLine={false} axisLine={false} />
        <YAxis tickFormatter={(v) => `₹${(v / 1000).toFixed(0)}k`} tick={{ fontSize: 11, fill: "#4F5F58", fontFamily: "var(--font-jetbrains)" }} tickLine={false} axisLine={false} width={54} />
        <Tooltip content={<CustomTooltipBox />} />
        <Legend wrapperStyle={{ fontSize: 12, paddingTop: 8 }} />
        <Bar isAnimationActive={false} dataKey="transport" stackId="a" name="Transport / Freight" fill="#14231E" maxBarSize={54} />
        <Bar isAnimationActive={false} dataKey="storage" stackId="a" name="Storage" fill="#628532" maxBarSize={54} />
        <Bar isAnimationActive={false} dataKey="handling" stackId="a" name="Handling / Load" fill="#7C9780" maxBarSize={54} />
        <Bar isAnimationActive={false} dataKey="fees" stackId="a" name="Fees & Comm." fill="#D2B77C" radius={[7, 7, 0, 0]} maxBarSize={54} />
      </BarChart>
    </ResponsiveContainer>
  );
}
