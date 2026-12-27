"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import dynamic from "next/dynamic";
import { AnimatePresence, motion } from "framer-motion";
import { gsap } from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { useGSAP } from "@gsap/react";
import {
  ArrowDown,
  ArrowRight,
  ArrowUpRight,
  Bot,
  Calculator,
  CheckCircle2,
  ChevronDown,
  Clock,
  Compass,
  Network,
  ShieldCheck,
  Sparkles,
  Store,
  TrendingUp,
  Truck,
  Users,
  Warehouse,
} from "lucide-react";
import { Logo } from "@/components/brand/Logo";
import { GlassPanel } from "@/components/ui/GlassPanel";
import { MagneticButton } from "@/components/motion/MagneticButton";
import {
  ElasticSurface,
  FinancialMetric,
  RevealHeading,
  TiltGlassCard,
} from "@/components/motion/ElasticPrimitives";
import { MOTION_EASE, MOTION_SPRING } from "@/lib/motion";
import { api } from "@/lib/api";
import { formatINR } from "@/lib/utils";
import type { CommodityPrice } from "@/lib/types";

gsap.registerPlugin(ScrollTrigger);

// Lazy-load Three.js GLSL WebGL hero so SSR stays instant and light
const WebGLLivingLandscape = dynamic(
  () =>
    import("@/components/motion/WebGLLivingLandscape").then((m) => m.WebGLLivingLandscape),
  { ssr: false }
);

const STORY_PANELS = [
  {
    step: "01",
    tag: "HARVEST CAPTURE",
    title: "Your crop, quantity & real local reality.",
    desc: "Start with 100 quintals of Wheat—or any of 5 tracked commodities—your origin district, storage options, and personal risk comfort.",
    stat: "5 Crops · 18 APMCs",
    icon: Compass,
  },
  {
    step: "02",
    tag: "MARKET SPREADS",
    title: "Prices across India, decoded instantly.",
    desc: "Agent 01 inspects modal, min, and max auction prices, measures market spreads, verifies data freshness, and flags missing quotes.",
    stat: "+₹428/qtl Spread Found",
    icon: Store,
  },
  {
    step: "03",
    tag: "FORECAST BANDS",
    title: "Future uncertainty, not guesswork.",
    desc: "Agent 02 projects 30–90 day price ranges with walk-forward MAE/MAPE validation against a naive baseline so you see risk alongside upside.",
    stat: "90% Confidence Band",
    icon: TrendingUp,
  },
  {
    step: "04",
    tag: "HIDDEN LOGISTICS",
    title: "Every kilometre & toll priced honestly.",
    desc: "Agent 03 matches vehicle capacity tiers, counts trips, adds loading/unloading & tolls—proving why a higher price can yield less net cash.",
    stat: "868.9 km · ₹54,724 Cost",
    icon: Truck,
  },
  {
    step: "05",
    tag: "STORAGE RISK",
    title: "Spoilage & climate factored in.",
    desc: "Agent 04 applies WDRA-benchmarked loss rates, pro-rated fees, shelf-life limits, and ambient weather context before recommending holding.",
    stat: "0.85% Loss · Dry Silo",
    icon: Warehouse,
  },
  {
    step: "06",
    tag: "AUDITED DECISION",
    title: "One ranked, explainable net return.",
    desc: "Agent 05 runs deterministic Decimal math. Agent 06 explains the winner in English or Hindi—requiring farmer confirmation before action.",
    stat: "₹2,54,393 Net Winner",
    icon: Sparkles,
  },
];

const AGENTS = [
  { num: "01", name: "Mandi Price Intelligence", role: "Market Data Specialist", desc: "Compares modal, min, and max prices across APMC mandis, detects meaningful spreads, and audits freshness.", tools: ["Agmarknet Adapter", "Price DB", "Spread Detector"], icon: Store },
  { num: "02", name: "Price Forecasting", role: "Time-Series Specialist", desc: "Damped harmonic-trend Ridge regression benchmarked against a naive baseline via walk-forward holdout.", tools: ["Ridge Harmonic", "Walk-Forward MAE", "90% Band"], icon: TrendingUp },
  { num: "03", name: "Logistics Cost", role: "Transport Economics", desc: "Computes highway distance, vehicle capacity tiers, trips, freight, tolls, and loading/unloading charges.", tools: ["OSM OSRM", "Vehicle Matrix", "Custom Quotes"], icon: Truck },
  { num: "04", name: "Storage Risk", role: "Post-Harvest Specialist", desc: "Evaluates pro-rated storage costs, shelf-life limits, deterioration percentages, and ambient weather risk.", tools: ["WDRA Reference", "Open-Meteo", "Loss Model"], icon: Warehouse },
  { num: "05", name: "Profitability Analysis", role: "Financial Modelling", desc: "Deterministic Python Decimal arithmetic across all three strategies with zero double-counting or LLM math.", tools: ["Decimal Engine", "Stress Test", "Audit Check"], icon: Calculator },
  { num: "06", name: "Selling Strategy", role: "Decision Synthesis", desc: "Ranks options by risk-adjusted return and evidence quality with clear EN/HI rationale and confirmation gate.", tools: ["Gemini SDK", "Risk Filter", "Human Gate"], icon: Sparkles },
];

const FAQS = [
  {
    q: "How is HARVESTIQ different from a regular mandi price app?",
    a: "Standard apps stop at displaying today's modal price. HARVESTIQ orchestrates six specialized AI agents plus a deterministic Decimal financial engine to compare your expected net return across selling immediately, storing for later, and transporting to another mandi—after freight, loading, fees, storage, and spoilage loss.",
  },
  {
    q: "Does the platform guarantee profits?",
    a: "No. HARVESTIQ never promises guaranteed profits. Every forecast displays uncertainty intervals and every recommendation separates projected net returns from actual realized auction outcomes, requiring farmer confirmation before action.",
  },
  {
    q: "Does it work without external API keys?",
    a: "Yes. An offline-first labelled DEMO DATA MODE ships with 180 days of realistic simulated history across 5 commodities and 18 APMC mandis. All six LangGraph agents execute real logic locally; adding GEMINI_API_KEY and DATA_GOV_IN_API_KEY upgrades to live feeds.",
  },
  {
    q: "Are financial calculations performed by an LLM?",
    a: "Never. Every rupee calculation—gross revenue, mandi fee, commission, storage pro-rata, spoilage volume reduction, and downside/base/upside scenarios—is computed deterministically with Python Decimal arithmetic and audited before Agent 06 explains the result.",
  },
];

const SCENARIO_TABS = [
  {
    key: "sell_now" as const,
    tab: "Sell Now",
    title: "Strategy A · Immediate Local Sale",
    market: "Indore Mandi (Spot)",
    gross: 260577,
    expenses: 13576,
    net: 247001,
    delta: "Baseline",
    risk: "LOW RISK",
    note: "Fastest cash realization with zero storage duration or deterioration exposure.",
  },
  {
    key: "store_later" as const,
    tab: "Store 30d",
    title: "Strategy B · Store 30 Days & Sell",
    market: "Indore Dry Warehouse",
    gross: 271585,
    expenses: 17191,
    net: 254393,
    delta: "+₹7,392 vs spot",
    risk: "RANK #1 · LOW",
    note: "Forecasted price lift outweighs warehouse rent and 0.85% moisture/weight loss.",
  },
  {
    key: "transport_alt" as const,
    tab: "Alt Mandi",
    title: "Strategy C · Transport to Azadpur",
    market: "Azadpur Mandi (Delhi · 868.9 km)",
    gross: 301649,
    expenses: 67082,
    net: 234567,
    delta: "-₹12,434 vs spot",
    risk: "MEDIUM RISK",
    note: "Despite +₹428/qtl higher price, heavy-truck freight, toll & unloading erase the spread.",
  },
];

export default function LandingPage() {
  const mainRef = useRef<HTMLDivElement | null>(null);
  const trackWrapperRef = useRef<HTMLDivElement | null>(null);
  const trackRef = useRef<HTMLDivElement | null>(null);

  const [tickerPrices, setTickerPrices] = useState<CommodityPrice[]>([]);
  const [openFaq, setOpenFaq] = useState<number | null>(0);
  const [activeTab, setActiveTab] = useState<"sell_now" | "store_later" | "transport_alt">("store_later");
  const [scrolled, setScrolled] = useState(false);

  useEffect(() => {
    api.prices().then((rows) => setTickerPrices(rows.slice(0, 14))).catch(() => {});
    const onScroll = () => setScrolled(window.scrollY > 36);
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  // GSAP ScrollTrigger pinned horizontal storytelling track
  useGSAP(
    () => {
      if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
      const wrapper = trackWrapperRef.current;
      const track = trackRef.current;
      if (!wrapper || !track) return;

      const mm = gsap.matchMedia();
      mm.add("(min-width: 1024px)", () => {
        const getDistance = () => Math.max(0, track.scrollWidth - wrapper.clientWidth + 64);
        gsap.to(track, {
          x: () => -getDistance(),
          ease: "none",
          scrollTrigger: {
            trigger: wrapper,
            start: "top top",
            end: () => `+=${getDistance() + 300}`,
            pin: true,
            scrub: 0.9,
            invalidateOnRefresh: true,
          },
        });
      });

      // Staggered hero-to-section subtle parallax depth
      gsap.to(".hiq-hero-content", {
        y: -70,
        opacity: 0.2,
        ease: "none",
        scrollTrigger: {
          trigger: ".hiq-hero-section",
          start: "top top",
          end: "bottom top",
          scrub: true,
        },
      });
    },
    { scope: mainRef }
  );

  const scenario = SCENARIO_TABS.find((t) => t.key === activeTab) || SCENARIO_TABS[1];

  return (
    <div ref={mainRef} className="min-h-screen bg-ivory-paper text-forest overflow-x-clip">
      {/* Floating Glass Navbar */}
      <header className="fixed top-0 inset-x-0 z-50 px-4 sm:px-7 pt-4 pointer-events-none">
        <div
          className={`max-w-7xl mx-auto px-4 sm:px-6 h-16 rounded-2xl flex items-center justify-between gap-4 pointer-events-auto transition-all duration-300 ${
            scrolled
              ? "glass-v-nav"
              : "bg-forest-deep/35 backdrop-blur-xl border border-white/15 text-white"
          }`}
        >
          <Link href="/" className="flex items-center shrink-0" aria-label="HARVESTIQ Home">
            <Logo theme={scrolled ? "light" : "dark"} height={32} />
          </Link>

          <nav
            className={`hidden md:flex items-center gap-7 text-[13.5px] font-medium transition-colors ${
              scrolled ? "text-forest/75" : "text-ivory/80"
            }`}
          >
            <a href="#problem" className="hover:text-gold transition-colors">Philosophy</a>
            <a href="#story" className="hover:text-gold transition-colors">Story</a>
            <a href="#strategies" className="hover:text-gold transition-colors">Strategies</a>
            <a href="#agents" className="hover:text-gold transition-colors">Six AI Agents</a>
            <a href="#faq" className="hover:text-gold transition-colors">FAQ</a>
          </nav>

          <div className="flex items-center gap-2.5">
            <span
              className={`hidden sm:inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[10px] font-mono font-semibold tracking-wider border ${
                scrolled
                  ? "bg-gold/20 border-gold/50 text-forest"
                  : "bg-gold/15 border-gold/35 text-gold"
              }`}
            >
              <span className="w-1.5 h-1.5 rounded-full bg-sage-olive animate-pulse" />
              DEMO READY
            </span>
            <MagneticButton
              href="/dashboard"
              cursorLabel="OPEN"
              className={`px-4 py-2 rounded-full text-xs font-bold transition-all ${
                scrolled
                  ? "bg-forest text-ivory-paper hover:bg-forest-soft"
                  : "bg-gold text-forest hover:bg-gold-light"
              }`}
            >
              Open Platform <ArrowUpRight className="w-3.5 h-3.5" />
            </MagneticButton>
          </div>
        </div>
      </header>

      {/* ============================================================
          HERO: SIGNATURE WEBGL 3D LIVING LANDSCAPE + OBSIDIAN GLASS
         ============================================================ */}
      <section className="hiq-hero-section relative min-h-[100svh] flex items-center overflow-hidden bg-forest-deep text-ivory-paper pt-24 pb-14">
        <div className="absolute inset-0 z-0">
          <WebGLLivingLandscape />
        </div>
        <div
          aria-hidden="true"
          className="absolute inset-0 z-[1] bg-gradient-to-b from-forest-deep/55 via-forest-deep/15 to-forest-deep/90 pointer-events-none"
        />
        <div aria-hidden="true" className="absolute inset-0 z-[1] hiq-noise opacity-[0.04] pointer-events-none" />

        <div className="hiq-hero-content relative z-10 max-w-7xl mx-auto px-5 sm:px-8 w-full">
          <div className="grid lg:grid-cols-12 gap-10 lg:gap-12 items-center">
            {/* Editorial Headline Column */}
            <div className="lg:col-span-7 space-y-7">
              <motion.div
                initial={{ opacity: 0, y: 16 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.6, ease: MOTION_EASE.cinematic }}
                className="inline-flex items-center gap-2.5 px-4 py-1.5 rounded-full glass-v-forest text-[11.5px] font-mono tracking-[0.08em] text-gold"
              >
                <Sparkles className="w-3.5 h-3.5" />
                <span>SMARTER MARKETS · BETTER HARVESTS · HIGHER RETURNS</span>
              </motion.div>

              <motion.h1
                initial={{ opacity: 0, y: 28 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.85, delay: 0.08, ease: MOTION_EASE.cinematic }}
                className="type-display text-white"
              >
                Make Every{" "}
                <span className="italic font-normal text-gold">Harvest</span>
                <br />
                Count.
              </motion.h1>

              <motion.p
                initial={{ opacity: 0, y: 22 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.78, delay: 0.16, ease: MOTION_EASE.cinematic }}
                className="type-subhead text-ivory/85 max-w-xl"
              >
                Intelligent agricultural market insights. Better-informed selling decisions. Greater visibility into
                your <strong className="text-white font-semibold">actual net returns</strong>—after freight, storage,
                handling, and spoilage risk.
              </motion.p>

              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.7, delay: 0.24, ease: MOTION_EASE.cinematic }}
                className="flex flex-wrap items-center gap-4 pt-2"
              >
                <MagneticButton
                  href="/dashboard"
                  cursorLabel="EXPLORE"
                  className="px-7 py-4 rounded-full bg-gold text-forest text-sm font-bold hover:bg-gold-light shadow-[0_14px_40px_-10px_rgba(210,183,124,0.55)]"
                >
                  Explore HARVESTIQ <ArrowRight className="w-4 h-4" />
                </MagneticButton>
                <MagneticButton
                  href="/dashboard/agents"
                  cursorLabel="LIVE AI"
                  className="px-6 py-4 rounded-full glass-v-forest text-white text-sm font-semibold hover:border-gold/55"
                >
                  <Network className="w-4 h-4 text-gold" />
                  Agent Command Center
                </MagneticButton>
              </motion.div>

              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                transition={{ duration: 0.8, delay: 0.36 }}
                className="grid grid-cols-3 gap-6 pt-6 max-w-md border-t border-ivory/15"
              >
                <div>
                  <div className="text-3xl font-bold font-mono text-gold tabular-nums">06</div>
                  <div className="text-[11px] text-ivory/65 mt-0.5 tracking-wide">LangGraph Agents</div>
                </div>
                <div>
                  <div className="text-3xl font-bold font-mono text-white tabular-nums">03</div>
                  <div className="text-[11px] text-ivory/65 mt-0.5 tracking-wide">Selling Strategies</div>
                </div>
                <div>
                  <div className="text-3xl font-bold font-mono text-sage-soft tabular-nums">18</div>
                  <div className="text-[11px] text-ivory/65 mt-0.5 tracking-wide">Mapped APMCs</div>
                </div>
              </motion.div>
            </div>

            {/* Obsidian Glass Live Decision Preview */}
            <motion.div
              initial={{ opacity: 0, y: 36, scale: 0.96 }}
              animate={{ opacity: 1, y: 0, scale: 1 }}
              transition={{ duration: 0.85, delay: 0.2, ease: MOTION_EASE.cinematic }}
              className="lg:col-span-5"
            >
              <GlassPanel variant="obsidian-dark" specular grain cursorLabel="COMPARE" className="p-6 sm:p-7">
                <div className="flex items-start justify-between gap-2 pb-4 border-b border-ivory/10">
                  <div>
                    <div className="type-eyebrow text-gold">Live Audited Proof · 100 qtl Wheat</div>
                    <div className="text-sm font-semibold text-white mt-1">
                      Highest Price ≠ Highest Net Return
                    </div>
                  </div>
                  <span className="px-2.5 py-1 rounded-full bg-sage/20 border border-sage/35 text-[9.5px] font-mono text-sage-soft whitespace-nowrap shrink-0">
                    DEMO DATA
                  </span>
                </div>

                {/* Shared-layout animated tab selector */}
                <div className="grid grid-cols-3 gap-1.5 mt-4 p-1 rounded-xl bg-forest-deep/80 border border-white/10">
                  {SCENARIO_TABS.map((tab) => {
                    const active = activeTab === tab.key;
                    return (
                      <button
                        key={tab.key}
                        onClick={() => setActiveTab(tab.key)}
                        className="relative px-2 py-2 rounded-lg text-xs font-semibold transition-colors"
                      >
                        {active && (
                          <motion.span
                            layoutId="heroStrategyPill"
                            transition={MOTION_SPRING.tactile}
                            className="absolute inset-0 rounded-lg bg-gold shadow-sm"
                          />
                        )}
                        <span className={`relative z-10 ${active ? "text-forest" : "text-ivory/75 hover:text-white"}`}>
                          {tab.tab}
                        </span>
                      </button>
                    );
                  })}
                </div>

                <AnimatePresence mode="wait">
                  <motion.div
                    key={scenario.key}
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, y: -8 }}
                    transition={{ duration: 0.24, ease: MOTION_EASE.refined }}
                    className="mt-5 space-y-4"
                  >
                    <div className="flex items-start justify-between gap-3">
                      <div>
                        <div className="text-sm font-bold text-white">{scenario.title}</div>
                        <div className="text-xs text-ivory/60 mt-0.5">{scenario.market}</div>
                      </div>
                      <span className="px-2 py-0.5 rounded-full bg-gold/15 border border-gold/30 text-[9.5px] font-mono text-gold whitespace-nowrap">
                        {scenario.risk}
                      </span>
                    </div>

                    <div className="grid grid-cols-2 gap-3">
                      <div className="rounded-xl bg-white/[0.04] border border-white/10 p-3.5">
                        <div className="text-[10px] font-mono uppercase text-ivory/50">Gross Revenue</div>
                        <FinancialMetric value={scenario.gross} className="text-lg font-bold text-white block mt-1" />
                      </div>
                      <div className="rounded-xl bg-white/[0.04] border border-white/10 p-3.5">
                        <div className="text-[10px] font-mono uppercase text-ivory/50">Total Expenses</div>
                        <FinancialMetric value={scenario.expenses} className="text-lg font-bold text-ivory/90 block mt-1" />
                      </div>
                    </div>

                    <div className="rounded-2xl bg-forest-deep/90 border border-gold/35 p-4 flex items-center justify-between gap-3">
                      <div>
                        <div className="text-[10px] font-mono uppercase tracking-[0.14em] text-gold">
                          Projected Net Return
                        </div>
                        <FinancialMetric
                          value={scenario.net}
                          className="text-2xl sm:text-3xl font-bold text-white block mt-0.5"
                        />
                      </div>
                      <div className="text-right shrink-0">
                        <div className="text-xs font-mono font-bold text-sage-soft">{scenario.delta}</div>
                        <div className="text-[10px] text-ivory/45 mt-0.5">Decimal-audited</div>
                      </div>
                    </div>

                    <p className="text-xs text-ivory/72 leading-relaxed">{scenario.note}</p>
                  </motion.div>
                </AnimatePresence>

                <Link
                  href="/dashboard/advisor"
                  data-cursor="RUN AI"
                  className="w-full mt-5 py-3 rounded-xl bg-white/10 hover:bg-gold hover:text-forest text-white text-xs font-bold border border-white/15 transition-all flex items-center justify-center gap-2"
                >
                  Run Live 6-Agent Analysis <ArrowRight className="w-3.5 h-3.5" />
                </Link>
              </GlassPanel>
            </motion.div>
          </div>
        </div>

        {/* Minimal scroll cue */}
        <div className="absolute bottom-6 left-1/2 -translate-x-1/2 z-10 hidden sm:flex flex-col items-center gap-1.5 text-[10px] font-mono tracking-[0.2em] text-ivory/55">
          <span>SCROLL</span>
          <ArrowDown className="w-3.5 h-3.5 text-gold animate-bounce" />
        </div>
      </section>

      {/* Kinetic Commodity Marquee Ticker */}
      <div className="bg-forest border-y border-gold/25 py-3.5 overflow-hidden relative">
        <div className="flex whitespace-nowrap animate-marquee gap-12">
          {(tickerPrices.length > 0 ? [...tickerPrices, ...tickerPrices] : []).map((p, idx) => (
            <div key={`${p.id}-${idx}`} className="inline-flex items-center gap-2.5 text-xs shrink-0">
              <span className="font-mono font-semibold text-gold uppercase">{p.crop_name}</span>
              <span className="text-ivory/65">{p.mandi_name}</span>
              <span className="font-mono font-bold text-white tabular-nums">{formatINR(p.modal_price)}/qtl</span>
              <span className="text-[9px] font-mono px-1.5 py-0.5 rounded-full bg-white/10 text-ivory/65">DEMO</span>
            </div>
          ))}
        </div>
      </div>

      {/* ============================================================
          SECTION 1: PHILOSOPHY + ELASTIC VELOCITY CARDS
         ============================================================ */}
      <section id="problem" className="py-24 sm:py-32 px-5 sm:px-8 hiq-dashboard-atmosphere relative">
        <div className="max-w-7xl mx-auto">
          <div className="grid lg:grid-cols-12 gap-10 items-end">
            <div className="lg:col-span-8">
              <div className="type-eyebrow text-sage-olive mb-4">Core Philosophy · Problem Statement 12</div>
              <RevealHeading className="type-headline text-forest">
                &ldquo;We don&rsquo;t just show where the price is higher.
              </RevealHeading>
              <RevealHeading delay={0.08} className="type-headline text-forest">
                We reveal where your <span className="italic text-sage-olive font-normal">net return</span> wins.&rdquo;
              </RevealHeading>
            </div>
            <p className="lg:col-span-4 text-sm text-forest/70 leading-relaxed">
              In our live 100-quintal Wheat scenario, Azadpur quotes ₹428/qtl more than Indore—yet heavy-truck freight,
              toll, and unloading cost ₹54,724, leaving the farmer ₹12,434 poorer than selling locally.
            </p>
          </div>

          <div className="grid md:grid-cols-3 gap-6 mt-16">
            {[
              { title: "Hidden Logistics Costs", desc: "Vehicle tiers, round-trip allowances, highway tolls, and unloading routinely erase headline mandi spreads.", icon: Truck },
              { title: "Post-Harvest Spoilage", desc: "Shrinkage, sprouting, and moisture deductions quietly cut your effective saleable quintals while storage rent ticks on.", icon: Warehouse },
              { title: "Forecast Uncertainty", desc: "Holding harvest carries market risk. Decisions must weigh downside scenarios and backtest error—never single optimistic lines.", icon: TrendingUp },
            ].map((item, i) => (
              <ElasticSurface key={item.title} intensity={0.85 + i * 0.25}>
                <TiltGlassCard cursorLabel="EXPLORE" className="p-8">
                  <div className="w-12 h-12 rounded-2xl bg-forest text-gold flex items-center justify-center mb-6 shadow-md">
                    <item.icon className="w-5 h-5" />
                  </div>
                  <h3 className="font-serif text-2xl text-forest mb-2.5">{item.title}</h3>
                  <p className="text-sm text-forest/72 leading-relaxed">{item.desc}</p>
                </TiltGlassCard>
              </ElasticSurface>
            ))}
          </div>
        </div>
      </section>

      {/* ============================================================
          SECTION 2: PINNED HORIZONTAL STORYTELLING TRACK (GSAP)
         ============================================================ */}
      <section
        id="story"
        ref={trackWrapperRef}
        className="relative min-h-screen bg-forest-deep text-ivory-paper flex flex-col justify-center overflow-hidden py-20 lg:py-0"
      >
        <div className="absolute inset-0 bg-swiss-grid-dark opacity-50 pointer-events-none" />
        <div className="absolute top-1/4 -left-24 w-[480px] h-[480px] rounded-full bg-sage/15 blur-[120px] pointer-events-none" />
        <div className="absolute bottom-1/4 right-0 w-[440px] h-[440px] rounded-full bg-gold/12 blur-[120px] pointer-events-none" />

        <div className="relative z-10 max-w-7xl mx-auto px-5 sm:px-8 w-full mb-10">
          <div className="flex flex-col md:flex-row md:items-end justify-between gap-4">
            <div>
              <div className="type-eyebrow text-gold mb-3">From Harvest To Decision · Scroll Sequence</div>
              <h2 className="type-headline text-white">Six Connected Stages of Intelligence</h2>
            </div>
            <div className="text-xs font-mono text-ivory/55 flex items-center gap-2">
              <span className="hidden lg:inline">Keep scrolling to glide horizontally →</span>
              <span className="lg:hidden">Swipe cards →</span>
            </div>
          </div>
        </div>

        <div className="relative z-10 w-full overflow-x-auto lg:overflow-visible px-5 sm:px-8 lg:px-16 pb-4">
          <div ref={trackRef} className="flex gap-6 w-max">
            {STORY_PANELS.map((panel) => {
              const Icon = panel.icon;
              return (
                <ElasticSurface key={panel.step} intensity={0.7} className="w-[310px] sm:w-[390px] lg:w-[420px] shrink-0">
                  <GlassPanel variant="obsidian-dark" specular grain cursorLabel="STAGE" className="p-8 h-[360px] flex flex-col justify-between">
                    <div>
                      <div className="flex items-center justify-between mb-6">
                        <span className="font-serif text-4xl text-gold">{panel.step}</span>
                        <div className="w-11 h-11 rounded-2xl bg-white/[0.06] border border-gold/25 flex items-center justify-center text-gold">
                          <Icon className="w-5 h-5" />
                        </div>
                      </div>
                      <div className="type-eyebrow text-sage-soft mb-2.5">{panel.tag}</div>
                      <h3 className="font-serif text-2xl text-white leading-snug mb-3">{panel.title}</h3>
                      <p className="text-sm text-ivory/75 leading-relaxed">{panel.desc}</p>
                    </div>
                    <div className="pt-4 border-t border-white/10 flex items-center justify-between text-xs font-mono">
                      <span className="text-gold">{panel.stat}</span>
                      <span className="text-ivory/40">HARVESTIQ DAG</span>
                    </div>
                  </GlassPanel>
                </ElasticSurface>
              );
            })}
          </div>
        </div>
      </section>

      {/* ============================================================
          SECTION 3: STICKY THREE-STRATEGY COMPARISON
         ============================================================ */}
      <section id="strategies" className="py-24 sm:py-32 px-5 sm:px-8 hiq-dashboard-atmosphere">
        <div className="max-w-7xl mx-auto grid lg:grid-cols-12 gap-12 items-start">
          <div className="lg:col-span-5 lg:sticky lg:top-28 space-y-5">
            <div className="type-eyebrow text-sage-olive">Post-Harvest Strategy Engine</div>
            <RevealHeading className="type-headline text-forest">
              Three Paths. One Audited Truth.
            </RevealHeading>
            <p className="text-sm text-forest/72 leading-relaxed">
              Every rupee is computed with Python <code className="font-mono text-xs px-1.5 py-0.5 rounded bg-white/70 border border-forest/10">Decimal</code> arithmetic
              across downside, base, and upside bands—never fabricated by an LLM.
            </p>
            <div className="pt-2">
              <MagneticButton
                href="/dashboard/calculator"
                cursorLabel="SIMULATE"
                className="px-6 py-3.5 rounded-full bg-forest text-ivory-paper text-sm font-semibold hover:bg-forest-soft"
              >
                Open Profit Calculator <ArrowRight className="w-4 h-4 text-gold" />
              </MagneticButton>
            </div>
          </div>

          <div className="lg:col-span-7 space-y-6">
            {[
              {
                tag: "STRATEGY A · BASELINE",
                title: "Sell Immediately",
                net: "₹2,47,001",
                formula: "Qty × Spot Price − Local Transport − Handling − Fees",
                points: ["Zero storage duration or spoilage exposure", "Instant liquidity for working capital", "Best when forecasts trend downward"],
                variant: "light-frost" as const,
                dark: false,
              },
              {
                tag: "STRATEGY B · RANK #1 IN DEMO",
                title: "Store & Sell Later",
                net: "₹2,54,393",
                formula: "Effective Qty × Future Price − Storage − Handling − Fees",
                points: ["Captures seasonal post-harvest price appreciation", "Deducts realistic moisture/spoilage volume without double-counting", "Stress-tests downside lower bound + 1.3× loss rate"],
                variant: "forest-glass" as const,
                dark: true,
              },
              {
                tag: "STRATEGY C · INTER-MANDI",
                title: "Transport to Another Mandi",
                net: "₹2,34,567",
                formula: "Effective Qty × Alt Price − Freight − Loading/Unload − Fees",
                points: ["Matches real truck capacity tiers & trip counts", "Includes highway tolls & transit shrinkage", "Transparent OSRM or road-factor distance"],
                variant: "light-frost" as const,
                dark: false,
              },
            ].map((card, i) => (
              <ElasticSurface key={card.tag} intensity={0.6 + i * 0.15}>
                <GlassPanel variant={card.variant} specular grain={card.dark} className="p-8 sm:p-9">
                  <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
                    <span className={`px-3 py-1 rounded-full text-[10px] font-mono font-bold tracking-wider ${card.dark ? "bg-gold text-forest" : "bg-forest/10 text-forest"}`}>
                      {card.tag}
                    </span>
                    <span className={`font-mono text-2xl font-bold tabular-nums ${card.dark ? "text-gold" : "text-forest"}`}>
                      {card.net}
                    </span>
                  </div>
                  <h3 className={`font-serif text-3xl mb-3 ${card.dark ? "text-white" : "text-forest"}`}>{card.title}</h3>
                  <div className={`p-3 rounded-xl font-mono text-[11px] mb-5 ${card.dark ? "bg-forest-deep/80 text-gold border border-gold/20" : "bg-white/65 text-forest/80 border border-forest/10"}`}>
                    {card.formula}
                  </div>
                  <ul className="space-y-2 text-sm">
                    {card.points.map((pt) => (
                      <li key={pt} className="flex items-start gap-2.5">
                        <CheckCircle2 className={`w-4 h-4 mt-0.5 shrink-0 ${card.dark ? "text-gold" : "text-sage-olive"}`} />
                        <span className={card.dark ? "text-ivory/85" : "text-forest/75"}>{pt}</span>
                      </li>
                    ))}
                  </ul>
                </GlassPanel>
              </ElasticSurface>
            ))}
          </div>
        </div>
      </section>

      {/* ============================================================
          SECTION 4: SIX AI AGENTS BENTO
         ============================================================ */}
      <section id="agents" className="py-24 sm:py-32 px-5 sm:px-8 bg-forest-deep text-ivory-paper relative overflow-hidden">
        <div className="absolute inset-0 bg-swiss-grid-dark opacity-45 pointer-events-none" />
        <div className="max-w-7xl mx-auto relative z-10">
          <div className="flex flex-col lg:flex-row lg:items-end justify-between gap-6 mb-14">
            <div className="max-w-2xl">
              <div className="type-eyebrow text-gold mb-3">LangGraph Stateful Multi-Agent System</div>
              <RevealHeading className="type-headline text-white">
                Six Specialized Agents. One Orchestrated Mind.
              </RevealHeading>
            </div>
            <MagneticButton
              href="/dashboard/agents"
              cursorLabel="COMMAND"
              className="px-6 py-3 rounded-full glass-v-forest border-gold/40 text-gold text-xs font-bold self-start lg:self-auto"
            >
              <Network className="w-4 h-4" /> Open Agent Command Center
            </MagneticButton>
          </div>

          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-5">
            {AGENTS.map((agent) => (
              <TiltGlassCard key={agent.num} dark maxTilt={5} cursorLabel={`AGENT ${agent.num}`} className="p-7 flex flex-col">
                <div className="flex items-center justify-between mb-5">
                  <span className="font-mono text-[10.5px] font-bold px-2.5 py-1 rounded-full bg-gold/15 border border-gold/30 text-gold">
                    AGENT {agent.num}
                  </span>
                  <div className="w-10 h-10 rounded-xl bg-white/[0.06] border border-white/10 flex items-center justify-center text-sage-soft">
                    <agent.icon className="w-5 h-5" />
                  </div>
                </div>
                <h3 className="font-serif text-xl text-white">{agent.name}</h3>
                <div className="text-[11px] font-mono text-sage-soft mt-1 mb-3">{agent.role}</div>
                <p className="text-sm text-ivory/75 leading-relaxed flex-1">{agent.desc}</p>
                <div className="flex flex-wrap gap-1.5 mt-5 pt-4 border-t border-white/10">
                  {agent.tools.map((tool) => (
                    <span key={tool} className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-white/[0.06] text-ivory/70 border border-white/10">
                      {tool}
                    </span>
                  ))}
                </div>
              </TiltGlassCard>
            ))}
          </div>
        </div>
      </section>

      {/* Personas */}
      <section className="py-20 px-5 sm:px-8 hiq-dashboard-atmosphere border-b border-ivory-line">
        <div className="max-w-7xl mx-auto grid md:grid-cols-3 gap-6">
          {[
            { icon: Compass, role: "Individual Farmers", text: "7-step guided flow, clear INR net returns, English/Hindi switch, and zero confusing jargon." },
            { icon: Users, role: "FPOs & Cooperatives", text: "Evaluate aggregated multi-truck destination markets, inspect fee spreads, and keep saved audit records." },
            { icon: ShieldCheck, role: "Agricultural Advisors", text: "Interactive Agent Command Center graph, walk-forward backtest MAE/MAPE, and formatted PDF memos." },
          ].map((p) => (
            <GlassPanel key={p.role} variant="light-frost" specular className="p-6 flex gap-4">
              <div className="w-11 h-11 rounded-xl bg-forest text-gold flex items-center justify-center shrink-0">
                <p.icon className="w-5 h-5" />
              </div>
              <div>
                <h3 className="font-bold text-base text-forest">{p.role}</h3>
                <p className="text-sm text-forest/70 leading-relaxed mt-1.5">{p.text}</p>
              </div>
            </GlassPanel>
          ))}
        </div>
      </section>

      {/* Animated Accordion FAQ */}
      <section id="faq" className="py-24 px-5 sm:px-8 bg-ivory-paper">
        <div className="max-w-3xl mx-auto">
          <div className="text-center mb-12">
            <div className="type-eyebrow text-sage-olive mb-3">Transparency & Trust</div>
            <RevealHeading className="type-headline text-forest">Frequently Asked Questions</RevealHeading>
          </div>
          <div className="space-y-3">
            {FAQS.map((item, idx) => {
              const isOpen = openFaq === idx;
              return (
                <GlassPanel key={item.q} variant="light-frost" className="rounded-2xl">
                  <button
                    onClick={() => setOpenFaq(isOpen ? null : idx)}
                    className="w-full px-6 py-4.5 py-4 text-left flex items-center justify-between gap-4 font-semibold text-sm sm:text-base text-forest"
                  >
                    <span>{item.q}</span>
                    <ChevronDown className={`w-4 h-4 shrink-0 text-sage-dark transition-transform duration-300 ${isOpen ? "rotate-180" : ""}`} />
                  </button>
                  <AnimatePresence initial={false}>
                    {isOpen && (
                      <motion.div
                        initial={{ height: 0, opacity: 0 }}
                        animate={{ height: "auto", opacity: 1 }}
                        exit={{ height: 0, opacity: 0 }}
                        transition={{ duration: 0.28, ease: MOTION_EASE.refined }}
                        className="overflow-hidden"
                      >
                        <div className="px-6 pb-5 pt-2 text-sm text-forest/75 leading-relaxed border-t border-forest/5">
                          {item.a}
                        </div>
                      </motion.div>
                    )}
                  </AnimatePresence>
                </GlassPanel>
              );
            })}
          </div>
        </div>
      </section>

      {/* Final CTA Banner */}
      <section className="px-5 sm:px-8 pb-20">
        <div className="max-w-6xl mx-auto">
          <GlassPanel variant="forest-glass" specular grain className="p-10 sm:p-14 text-center">
            <div className="type-eyebrow text-gold mb-3">Ready To Test Problem Statement 12</div>
            <h2 className="type-headline text-white max-w-2xl mx-auto">
              Compare every selling option before your harvest leaves the farm.
            </h2>
            <div className="flex flex-wrap justify-center gap-4 mt-8">
              <MagneticButton
                href="/dashboard/advisor"
                cursorLabel="START"
                className="px-8 py-4 rounded-full bg-gold text-forest font-bold text-sm hover:bg-gold-light"
              >
                <Bot className="w-4 h-4" /> Launch AI Selling Advisor
              </MagneticButton>
              <MagneticButton
                href="/dashboard/agents"
                cursorLabel="GRAPH"
                className="px-7 py-4 rounded-full bg-white/10 text-white border border-white/20 font-semibold text-sm hover:border-gold/50"
              >
                Inspect 6-Agent Graph
              </MagneticButton>
            </div>
          </GlassPanel>
        </div>
      </section>

      {/* Footer */}
      <footer className="bg-forest-deep text-ivory-paper pt-16 pb-10 px-5 sm:px-8 border-t border-gold/20">
        <div className="max-w-7xl mx-auto">
          <div className="grid md:grid-cols-12 gap-10 pb-12 border-b border-ivory/10">
            <div className="md:col-span-5 space-y-4">
              <Logo theme="dark" height={40} />
              <p className="text-sm text-ivory/70 max-w-sm leading-relaxed">
                Smarter Markets. Better Harvests. Higher Returns. Built as a multi-agent AI decision platform for
                Problem Statement 12 — Agricultural Market Intelligence.
              </p>
              <div className="inline-flex items-center gap-2 text-xs font-mono text-gold/90">
                <Clock className="w-3.5 h-3.5" />
                <span>Offline-ready Demo Mode · Optional Gemini & Agmarknet</span>
              </div>
            </div>
            <div className="md:col-span-3 space-y-2.5 text-sm">
              <div className="type-eyebrow text-gold mb-3">Platform</div>
              <Link href="/dashboard" className="block text-ivory/75 hover:text-white">Overview Dashboard</Link>
              <Link href="/dashboard/agents" className="block text-ivory/75 hover:text-white">Agent Command Center</Link>
              <Link href="/dashboard/advisor" className="block text-ivory/75 hover:text-white">AI Selling Advisor</Link>
              <Link href="/dashboard/mandis" className="block text-ivory/75 hover:text-white">Mandi Intelligence</Link>
            </div>
            <div className="md:col-span-4 space-y-2.5 text-sm">
              <div className="type-eyebrow text-gold mb-3">Analytics & Reports</div>
              <Link href="/dashboard/forecast" className="block text-ivory/75 hover:text-white">Price Forecasting</Link>
              <Link href="/dashboard/calculator" className="block text-ivory/75 hover:text-white">Profit Calculator</Link>
              <Link href="/dashboard/explorer" className="block text-ivory/75 hover:text-white">India Market Explorer</Link>
              <Link href="/dashboard/history" className="block text-ivory/75 hover:text-white">Decision History & PDFs</Link>
            </div>
          </div>
          <div className="pt-8 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-ivory/50">
            <div>© {new Date().getFullYear()} HARVESTIQ — Agricultural Market Intelligence. Designed &amp; Developed by <span className="text-gold/90 font-medium">Roshan</span>.</div>
            <div>Projected returns are estimates under documented assumptions — never guaranteed profits.</div>
          </div>
        </div>
      </footer>
    </div>
  );
}
