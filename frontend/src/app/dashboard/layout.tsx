"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { motion } from "framer-motion";
import {
  Bot,
  Calculator,
  Globe,
  History,
  LayoutDashboard,
  MapPin,
  Menu,
  Network,
  Search,
  Settings,
  Store,
  TrendingUp,
  X,
} from "lucide-react";
import { Logo } from "@/components/brand/Logo";
import { useApp } from "@/components/providers/AppProvider";
import { MagneticButton } from "@/components/motion/MagneticButton";
import { MOTION_SPRING } from "@/lib/motion";
import { t } from "@/lib/i18n";
import { cn } from "@/lib/utils";

const NAV_ITEMS = [
  { href: "/dashboard", labelKey: "nav_overview" as const, icon: LayoutDashboard },
  { href: "/dashboard/agents", label: "Agent Command", icon: Network, badge: "DAG" },
  { href: "/dashboard/advisor", labelKey: "nav_advisor" as const, icon: Bot, badge: "6 AI" },
  { href: "/dashboard/mandis", labelKey: "nav_mandis" as const, icon: Store },
  { href: "/dashboard/forecast", labelKey: "nav_forecast" as const, icon: TrendingUp },
  { href: "/dashboard/calculator", labelKey: "nav_calculator" as const, icon: Calculator },
  { href: "/dashboard/explorer", labelKey: "nav_explorer" as const, icon: MapPin },
  { href: "/dashboard/history", labelKey: "nav_history" as const, icon: History },
  { href: "/dashboard/settings", labelKey: "nav_settings" as const, icon: Settings },
];

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const { language, setLanguage, aiStatus, setPaletteOpen } = useApp();
  const [mobileOpen, setMobileOpen] = useState(false);

  const isLiveData = aiStatus?.data_mode === "live" && aiStatus?.datagovin_configured;

  const sidebarContent = (
    <div className="flex flex-col h-full bg-forest/95 backdrop-blur-2xl text-ivory-paper border-r border-gold/15 relative overflow-hidden">
      <div aria-hidden="true" className="absolute -top-20 -left-20 w-56 h-56 rounded-full bg-gold/10 blur-3xl pointer-events-none" />
      <div aria-hidden="true" className="absolute bottom-10 -right-16 w-48 h-48 rounded-full bg-sage/15 blur-3xl pointer-events-none" />

      <div className="relative z-10 px-5 py-5 border-b border-white/10 flex items-center justify-between">
        <Link href="/" className="flex items-center gap-2.5" aria-label="HARVESTIQ Home">
          <Logo theme="dark" height={30} />
        </Link>
        <button
          onClick={() => setMobileOpen(false)}
          className="lg:hidden p-1.5 rounded-lg text-ivory/70 hover:text-white hover:bg-white/10"
          aria-label="Close menu"
        >
          <X className="w-5 h-5" />
        </button>
      </div>

      <nav className="relative z-10 flex-1 px-3 py-5 space-y-1 overflow-y-auto">
        {NAV_ITEMS.map((item) => {
          const active =
            item.href === "/dashboard"
              ? pathname === "/dashboard"
              : pathname.startsWith(item.href);
          const Icon = item.icon;
          const label = item.label || t(language, item.labelKey!);
          return (
            <Link
              key={item.href}
              href={item.href}
              onClick={() => setMobileOpen(false)}
              className={cn(
                "relative flex items-center justify-between gap-3 px-3.5 py-2.5 rounded-xl text-[13.5px] font-medium transition-colors",
                active ? "text-forest font-semibold" : "text-ivory/75 hover:text-white hover:bg-white/[0.06]"
              )}
            >
              {active && (
                <motion.span
                  layoutId="sidebarActivePill"
                  transition={MOTION_SPRING.tactile}
                  className="absolute inset-0 rounded-xl bg-gradient-to-r from-gold to-gold-light shadow-[0_6px_18px_-6px_rgba(210,183,124,0.65)]"
                />
              )}
              <span className="relative z-10 flex items-center gap-3">
                <Icon className="w-4 h-4 shrink-0" />
                <span>{label}</span>
              </span>
              {item.badge && !active && (
                <span className="relative z-10 text-[9px] font-mono px-1.5 py-0.5 rounded-full bg-gold/15 border border-gold/25 text-gold">
                  {item.badge}
                </span>
              )}
            </Link>
          );
        })}
      </nav>

      {/* Honest Data & AI Status Card */}
      <div className="relative z-10 p-4 border-t border-white/10 space-y-2.5">
        <div className="rounded-xl glass-v-obsidian p-3 text-xs border border-gold/20">
          <div className="flex items-center justify-between mb-1.5">
            <span className="text-ivory/55 font-mono text-[10px]">MARKET FEED</span>
            <span className="inline-flex items-center gap-1.5 text-[10px] font-mono font-bold text-gold">
              <span className="w-1.5 h-1.5 rounded-full bg-gold animate-pulse" />
              {isLiveData ? "LIVE" : "DEMO"}
            </span>
          </div>
          <div className="flex items-center justify-between">
            <span className="text-ivory/55 font-mono text-[10px]">AI ENGINE</span>
            <span className="text-[10px] font-mono font-bold text-sage-soft">
              {aiStatus?.gemini_configured ? "GEMINI" : "LOCAL AGENT"}
            </span>
          </div>
        </div>
        <Link
          href="/"
          className="block text-center text-xs text-ivory/60 hover:text-gold transition-colors py-1"
        >
          ← {t(language, "back_to_site")}
        </Link>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex hiq-dashboard-atmosphere text-forest">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:block w-64 shrink-0 sticky top-0 h-screen">
        {sidebarContent}
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="fixed inset-0 bg-forest-deep/60 backdrop-blur-sm" onClick={() => setMobileOpen(false)} />
          <div className="relative w-72 max-w-[85vw] h-full z-10">{sidebarContent}</div>
        </div>
      )}

      {/* Main Content Area */}
      <div className="flex-1 min-w-0 flex flex-col">
        <header className="sticky top-0 z-30 px-4 sm:px-7 pt-3 pb-2 pointer-events-none">
          <div className="h-14 px-3.5 sm:px-5 rounded-2xl glass-v-nav flex items-center justify-between gap-3 pointer-events-auto">
            <div className="flex items-center gap-3 min-w-0">
              <button
                onClick={() => setMobileOpen(true)}
                className="lg:hidden p-2 rounded-xl bg-white/75 border border-forest/10 text-forest"
                aria-label="Open menu"
              >
                <Menu className="w-4 h-4" />
              </button>
              <button
                onClick={() => setPaletteOpen(true)}
                data-cursor="SEARCH"
                className="hidden sm:flex items-center gap-2.5 px-3.5 py-2 rounded-xl bg-white/60 border border-forest/10 text-xs text-forest/60 hover:bg-white/85 hover:border-gold/50 transition-all w-64 md:w-80"
              >
                <Search className="w-3.5 h-3.5 shrink-0" />
                <span className="truncate flex-1 text-left">{t(language, "search_placeholder")}</span>
                <kbd className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-ivory-paper/90 border border-forest/10">
                  ⌘K
                </kbd>
              </button>
            </div>

            <div className="flex items-center gap-2">
              <span
                className={cn(
                  "hidden md:inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[10px] font-mono font-semibold border backdrop-blur",
                  isLiveData
                    ? "bg-sage/20 text-forest border-sage/50"
                    : "bg-gold/25 text-forest border-gold/55"
                )}
              >
                <span className={cn("w-1.5 h-1.5 rounded-full", isLiveData ? "bg-sage-olive" : "bg-gold-dark")} />
                {isLiveData ? t(language, "live_badge") : t(language, "demo_badge")}
              </span>

              <button
                onClick={() => setLanguage(language === "en" ? "hi" : "en")}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-white/65 border border-forest/10 text-xs font-semibold text-forest hover:bg-white/95 transition-colors"
                aria-label="Toggle language"
              >
                <Globe className="w-3.5 h-3.5 text-sage-dark" />
                <span>{language === "en" ? "EN / हिं" : "हिं / EN"}</span>
              </button>

              <MagneticButton
                href="/dashboard/advisor"
                cursorLabel="RUN AI"
                className="px-3.5 py-1.5 rounded-xl bg-forest text-ivory-paper text-xs font-semibold hover:bg-forest-soft"
              >
                <Bot className="w-3.5 h-3.5 text-gold" />
                <span className="hidden sm:inline">{t(language, "quick_analysis")}</span>
                <span className="sm:hidden">Analyze</span>
              </MagneticButton>
            </div>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-7 max-w-[1440px] w-full mx-auto">{children}</main>
      </div>
    </div>
  );
}
