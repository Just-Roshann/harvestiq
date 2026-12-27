"use client";

import React, { useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { AnimatePresence, motion } from "framer-motion";
import {
  ArrowRight,
  BarChart3,
  Bot,
  Calculator,
  History,
  Home,
  LayoutDashboard,
  MapPin,
  Network,
  Search,
  Settings,
  Store,
  TrendingUp,
} from "lucide-react";
import { useApp } from "@/components/providers/AppProvider";
import { MOTION_EASE } from "@/lib/motion";

const ITEMS = [
  { label: "Dashboard Overview", href: "/dashboard", icon: LayoutDashboard, group: "Navigate" },
  { label: "Agent Command Center (DAG)", href: "/dashboard/agents", icon: Network, group: "Navigate" },
  { label: "AI Selling Advisor (7-Step)", href: "/dashboard/advisor", icon: Bot, group: "Navigate" },
  { label: "Mandi Intelligence", href: "/dashboard/mandis", icon: Store, group: "Navigate" },
  { label: "Price Forecasting", href: "/dashboard/forecast", icon: TrendingUp, group: "Navigate" },
  { label: "Profit Calculator", href: "/dashboard/calculator", icon: Calculator, group: "Navigate" },
  { label: "Market Explorer Map", href: "/dashboard/explorer", icon: MapPin, group: "Navigate" },
  { label: "Decision History & PDF Reports", href: "/dashboard/history", icon: History, group: "Navigate" },
  { label: "Settings & Gemini API Status", href: "/dashboard/settings", icon: Settings, group: "Navigate" },
  { label: "HARVESTIQ Brand Home", href: "/", icon: Home, group: "Navigate" },
  { label: "Analyze Wheat (100 qtl)", href: "/dashboard/advisor?crop=wheat&qty=100", icon: BarChart3, group: "Quick Actions" },
  { label: "Analyze Soybean (60 qtl)", href: "/dashboard/advisor?crop=soybean&qty=60", icon: BarChart3, group: "Quick Actions" },
  { label: "Analyze Onion (80 qtl)", href: "/dashboard/advisor?crop=onion&qty=80", icon: BarChart3, group: "Quick Actions" },
];

export function CommandPalette() {
  const { paletteOpen, setPaletteOpen } = useApp();
  const router = useRouter();
  const [query, setQuery] = useState("");

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return ITEMS;
    return ITEMS.filter((i) => i.label.toLowerCase().includes(q) || i.group.toLowerCase().includes(q));
  }, [query]);

  const go = (href: string) => {
    setPaletteOpen(false);
    setQuery("");
    router.push(href);
  };

  return (
    <AnimatePresence>
      {paletteOpen && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.18 }}
          className="fixed inset-0 z-[110] flex items-start justify-center pt-[14vh] px-4 bg-forest-deep/55 backdrop-blur-md"
          onClick={() => setPaletteOpen(false)}
        >
          <motion.div
            initial={{ opacity: 0, scale: 0.94, y: -14 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.96, y: -10 }}
            transition={{ duration: 0.24, ease: MOTION_EASE.cinematic }}
            onClick={(e) => e.stopPropagation()}
            className="w-full max-w-xl rounded-[24px] glass-v-modal overflow-hidden"
            role="dialog"
            aria-modal="true"
            aria-label="Command palette"
          >
            <div className="flex items-center gap-3 px-5 py-4 border-b border-forest/10">
              <Search className="w-4 h-4 text-sage-dark shrink-0" />
              <input
                autoFocus
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Jump to Agent Command Center, market explorer, or crop…"
                className="w-full bg-transparent text-sm font-medium text-forest placeholder:text-forest/45 outline-none"
              />
              <kbd className="text-[10px] font-mono px-2 py-0.5 rounded-md bg-white/80 border border-forest/10 text-forest/60">
                ESC
              </kbd>
            </div>
            <div className="max-h-80 overflow-y-auto p-2.5">
              {filtered.length === 0 ? (
                <div className="py-10 text-center text-sm text-forest/50">No matching commands.</div>
              ) : (
                filtered.map((item) => {
                  const Icon = item.icon;
                  return (
                    <button
                      key={item.label}
                      onClick={() => go(item.href)}
                      className="w-full flex items-center justify-between gap-3 px-3.5 py-2.5 rounded-xl text-left text-sm text-forest hover:bg-white/75 transition-all group"
                    >
                      <span className="flex items-center gap-3">
                        <span className="w-8 h-8 rounded-lg bg-forest/5 border border-forest/5 flex items-center justify-center group-hover:bg-forest group-hover:text-gold transition-colors">
                          <Icon className="w-4 h-4" />
                        </span>
                        <span className="font-medium">{item.label}</span>
                      </span>
                      <span className="flex items-center gap-2 text-xs text-forest/40">
                        <span className="font-mono text-[10px] uppercase">{item.group}</span>
                        <ArrowRight className="w-3.5 h-3.5 opacity-0 -translate-x-1 group-hover:translate-x-0 group-hover:opacity-100 transition-all" />
                      </span>
                    </button>
                  );
                })
              )}
            </div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
