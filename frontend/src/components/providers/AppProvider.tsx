"use client";

import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { MotionConfig } from "framer-motion";
import type { Language, AIStatus } from "@/lib/types";
import { api } from "@/lib/api";

interface ToastItem {
  id: string;
  message: string;
  tone: "info" | "success" | "warning" | "error";
}

interface AppContextValue {
  language: Language;
  setLanguage: (lang: Language) => void;
  aiStatus: AIStatus | null;
  refreshStatus: () => Promise<void>;
  paletteOpen: boolean;
  setPaletteOpen: (v: boolean) => void;
  toast: (message: string, tone?: ToastItem["tone"]) => void;
}

const AppContext = createContext<AppContextValue | null>(null);

export function AppProvider({ children }: { children: React.ReactNode }) {
  const [language, setLangState] = useState<Language>("en");
  const [aiStatus, setAiStatus] = useState<AIStatus | null>(null);
  const [paletteOpen, setPaletteOpen] = useState(false);
  const [toasts, setToasts] = useState<ToastItem[]>([]);

  const toast = useCallback((message: string, tone: ToastItem["tone"] = "info") => {
    const id = Math.random().toString(36).slice(2);
    setToasts((prev) => [...prev, { id, message, tone }]);
    setTimeout(() => {
      setToasts((prev) => prev.filter((item) => item.id !== id));
    }, 3800);
  }, []);

  const setLanguage = useCallback((lang: Language) => {
    setLangState(lang);
    try {
      localStorage.setItem("hiq_lang", lang);
    } catch {
      // ignore storage failure
    }
    api.updateSettings({ language: lang }).catch(() => {});
  }, []);

  const refreshStatus = useCallback(async () => {
    try {
      const s = await api.aiStatus();
      setAiStatus(s);
    } catch {
      setAiStatus(null);
    }
  }, []);

  useEffect(() => {
    try {
      const saved = localStorage.getItem("hiq_lang") as Language | null;
      if (saved === "en" || saved === "hi") setLangState(saved);
    } catch {
      // ignore
    }
    refreshStatus();
  }, [refreshStatus]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setPaletteOpen((prev) => !prev);
      }
      if (e.key === "Escape") setPaletteOpen(false);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  return (
    <MotionConfig reducedMotion="user">
      <AppContext.Provider
        value={{
          language,
          setLanguage,
          aiStatus,
          refreshStatus,
          paletteOpen,
          setPaletteOpen,
          toast,
        }}
      >
        {children}
        {/* Refined toast stack */}
        <div className="fixed bottom-5 right-5 z-[100] flex flex-col gap-2 pointer-events-none max-w-sm">
          {toasts.map((item) => (
            <div
              key={item.id}
              className={`pointer-events-auto rounded-xl px-4 py-3 text-sm font-medium shadow-glass border backdrop-blur-md transition-all ${
                item.tone === "success"
                  ? "bg-forest text-ivory-paper border-gold/40"
                  : item.tone === "error"
                    ? "bg-danger text-white border-danger"
                    : item.tone === "warning"
                      ? "bg-gold/95 text-forest border-gold-dark/30"
                      : "bg-white/95 text-forest border-ivory-line"
              }`}
            >
              {item.message}
            </div>
          ))}
        </div>
      </AppContext.Provider>
    </MotionConfig>
  );
}

export function useApp() {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error("useApp must be used inside AppProvider");
  return ctx;
}
