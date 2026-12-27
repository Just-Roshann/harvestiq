"use client";

import React, { useMemo, useState } from "react";
import type { CommodityPrice, Mandi } from "@/lib/types";
import { formatINR } from "@/lib/utils";

/**
 * Interactive SVG India Mandi Explorer Map.
 * Uses real geographic lat/lon projection so it works reliably both online and offline
 * with zero broken external tile CDN failures.
 */
// Geographically projected India outline (lat/lon vertices converted via projectLatLon)
const INDIA_LAT_LON: [number, number][] = [
  [35.8, 74.6], [34.4, 76.2], [33.5, 78.6], [32.3, 79.0], [31.2, 78.7],
  [30.2, 80.3], [28.9, 80.2], [28.0, 81.8], [27.3, 84.5], [26.8, 87.9],
  [27.4, 88.8], [27.8, 91.6], [28.8, 94.6], [28.2, 96.4], [27.0, 95.8],
  [25.6, 94.9], [24.0, 93.4], [22.9, 92.9], [23.9, 91.4], [25.2, 92.2],
  [25.3, 89.9], [26.3, 89.5], [24.8, 88.2], [22.4, 89.0], [21.6, 87.8],
  [20.6, 86.9], [19.4, 85.1], [17.7, 83.3], [16.5, 81.8], [14.8, 80.1],
  [13.1, 80.3], [11.2, 79.9], [9.4, 79.1], [8.1, 77.5], [9.5, 76.3],
  [11.3, 75.8], [13.2, 74.7], [15.4, 73.8], [17.6, 73.1], [19.1, 72.8],
  [20.8, 72.7], [21.7, 72.2], [20.7, 70.9], [21.5, 69.5], [22.5, 69.1],
  [22.9, 70.2], [23.2, 68.5], [24.0, 69.2], [24.7, 71.1], [26.5, 70.1],
  [28.1, 71.6], [29.8, 73.2], [31.5, 74.5], [32.9, 74.5], [34.1, 73.7],
  [35.0, 74.0],
];

function projectLatLon(lat: number, lon: number): { x: number; y: number } {
  // Bounds calibrated cleanly for India mainland (67E–97.5E, 6.5N–37N)
  const x = ((lon - 67.2) / (97.5 - 67.2)) * 468 + 26;
  const y = ((37.0 - lat) / (37.0 - 6.8)) * 452 + 24;
  return { x, y };
}

const INDIA_OUTLINE_PATH = INDIA_LAT_LON.map((pt, i) => {
  const { x, y } = projectLatLon(pt[0], pt[1]);
  return `${i === 0 ? "M" : "L"} ${x.toFixed(1)},${y.toFixed(1)}`;
}).join(" ") + " Z";

export function IndiaMandiMap({
  mandis,
  prices,
  selectedLocal,
  selectedDest,
  onSelectMandi,
}: {
  mandis: Mandi[];
  prices: CommodityPrice[];
  selectedLocal: string;
  selectedDest: string;
  onSelectMandi: (code: string) => void;
}) {
  const [hovered, setHovered] = useState<string | null>(null);

  const priceByMandi = useMemo(() => {
    const map: Record<string, CommodityPrice> = {};
    for (const p of prices) map[p.mandi_code] = p;
    return map;
  }, [prices]);

  const localM = mandis.find((m) => m.code === selectedLocal);
  const destM = mandis.find((m) => m.code === selectedDest);

  const arcPath = useMemo(() => {
    if (!localM || !destM || localM.code === destM.code) return null;
    const p1 = projectLatLon(localM.latitude, localM.longitude);
    const p2 = projectLatLon(destM.latitude, destM.longitude);
    const mx = (p1.x + p2.x) / 2;
    const my = (p1.y + p2.y) / 2 - Math.min(72, Math.hypot(p2.x - p1.x, p2.y - p1.y) * 0.28);
    return `M ${p1.x} ${p1.y} Q ${mx} ${my} ${p2.x} ${p2.y}`;
  }, [localM, destM]);

  const hoveredMandi = hovered ? mandis.find((m) => m.code === hovered) : null;
  const hoveredPrice = hovered ? priceByMandi[hovered] : null;
  const hoveredPos = hoveredMandi ? projectLatLon(hoveredMandi.latitude, hoveredMandi.longitude) : null;

  return (
    <div className="relative w-full aspect-[4/4.2] max-h-[540px] rounded-2xl bg-forest overflow-hidden border border-gold/20">
      {/* Subtle latitude/longitude grid */}
      <div className="absolute inset-0 bg-swiss-grid-dark opacity-60 pointer-events-none" />
      <div className="absolute inset-0 bg-[radial-gradient(circle_at_50%_40%,rgba(124,151,128,0.18),transparent_65%)] pointer-events-none" />

      <svg viewBox="0 0 520 520" className="w-full h-full relative z-10">
        <defs>
          <linearGradient id="hiqLand" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stopColor="#1E352D" />
            <stop offset="100%" stopColor="#162721" />
          </linearGradient>
          <linearGradient id="hiqArc" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stopColor="#7C9780" />
            <stop offset="100%" stopColor="#D2B77C" />
          </linearGradient>
        </defs>

        {/* India stylized silhouette */}
        <path
          d={INDIA_OUTLINE_PATH}
          fill="url(#hiqLand)"
          stroke="rgba(210, 183, 124, 0.32)"
          strokeWidth="1.5"
          strokeLinejoin="round"
        />

        {/* Route arc between local & destination mandi */}
        {arcPath && (
          <>
            <path d={arcPath} fill="none" stroke="rgba(210, 183, 124, 0.28)" strokeWidth="6" strokeLinecap="round" />
            <path
              d={arcPath}
              fill="none"
              stroke="url(#hiqArc)"
              strokeWidth="2.4"
              strokeDasharray="6 6"
              strokeLinecap="round"
            />
          </>
        )}

        {/* Mandi nodes */}
        {mandis.map((m) => {
          const { x, y } = projectLatLon(m.latitude, m.longitude);
          const isLocal = m.code === selectedLocal;
          const isDest = m.code === selectedDest;
          const isHover = m.code === hovered;
          const p = priceByMandi[m.code];

          return (
            <g
              key={m.code}
              transform={`translate(${x}, ${y})`}
              className="cursor-pointer"
              onMouseEnter={() => setHovered(m.code)}
              onMouseLeave={() => setHovered(null)}
              onClick={() => onSelectMandi(m.code)}
            >
              {(isLocal || isDest || isHover) && (
                <circle
                  r={isLocal || isDest ? 15 : 11}
                  fill={isDest ? "rgba(210,183,124,0.22)" : "rgba(124,151,128,0.25)"}
                />
              )}
              <circle
                r={isLocal || isDest ? 6.8 : isHover ? 6 : 4.5}
                fill={isDest ? "#D2B77C" : isLocal ? "#FFFFFF" : "#7C9780"}
                stroke="#14231E"
                strokeWidth="2"
              />
              {(isLocal || isDest || isHover) && (
                <text
                  x="11"
                  y="4"
                  className="font-sans text-[11px] font-semibold fill-ivory-paper pointer-events-none"
                  style={{ textShadow: "0 1px 4px rgba(0,0,0,0.85)" }}
                >
                  {m.name.split(" ")[0]}
                  {p ? ` · ${formatINR(p.modal_price)}` : ""}
                </text>
              )}
            </g>
          );
        })}

        {/* Tooltip box */}
        {hoveredMandi && hoveredPos && (
          <g transform={`translate(${Math.min(315, Math.max(12, hoveredPos.x + 14))}, ${Math.max(16, hoveredPos.y - 54)})`} className="pointer-events-none">
            <rect width="190" height="58" rx="10" fill="#0E1A16" fillOpacity="0.96" stroke="#D2B77C" strokeWidth="1" />
            <text x="12" y="20" className="text-[11px] font-semibold fill-white">
              {hoveredMandi.name}
            </text>
            <text x="12" y="34" className="text-[10px] fill-sage-soft">
              {hoveredMandi.district}, {hoveredMandi.state}
            </text>
            <text x="12" y="49" className="text-[10px] font-mono font-semibold fill-gold">
              {hoveredPrice ? `Modal: ${formatINR(hoveredPrice.modal_price)}/qtl` : "Click to select mandi"}
            </text>
          </g>
        )}
      </svg>

      {/* Legend */}
      <div className="absolute bottom-3 left-3 right-3 z-20 flex flex-wrap items-center justify-between gap-2 px-3 py-2 rounded-xl bg-forest-deep/85 backdrop-blur border border-gold/15 text-[11px] text-ivory/85">
        <div className="flex items-center gap-3.5">
          <span className="flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-white border border-forest" /> Local Mandi
          </span>
          <span className="flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-gold border border-forest" /> Alt Destination
          </span>
          <span className="flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-sage border border-forest" /> Other APMC
          </span>
        </div>
        <span className="font-mono text-[10px] text-gold/90">Click node to compare</span>
      </div>
    </div>
  );
}
