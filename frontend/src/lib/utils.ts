import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatINR(value: number | null | undefined, compact = false): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "—";
  const sign = value < 0 ? "-" : "";
  const abs = Math.abs(value);
  if (compact) {
    if (abs >= 1e7) return `${sign}₹${(abs / 1e7).toFixed(2)} Cr`;
    if (abs >= 1e5) return `${sign}₹${(abs / 1e5).toFixed(2)} L`;
    if (abs >= 1e3) return `${sign}₹${(abs / 1e3).toFixed(1)}K`;
  }
  return `${sign}₹${new Intl.NumberFormat("en-IN", {
    maximumFractionDigits: abs < 100 ? 2 : 0,
  }).format(abs)}`;
}

export function formatNumber(value: number | null | undefined, decimals = 0): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "—";
  return new Intl.NumberFormat("en-IN", {
    maximumFractionDigits: decimals,
    minimumFractionDigits: decimals,
  }).format(value);
}

export function formatSignedINR(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "—";
  const prefix = value > 0 ? "+" : "";
  return `${prefix}${formatINR(value)}`;
}

export function riskBadgeStyles(level: string): string {
  const l = (level || "medium").toLowerCase();
  if (l === "low") return "bg-sage/20 text-forest border-sage/40";
  if (l === "high") return "bg-danger/10 text-danger border-danger/30";
  return "bg-gold/25 text-forest border-gold/50";
}

export function strategyShortLabel(key: string | null | undefined): string {
  if (key === "sell_now") return "Sell Now";
  if (key === "store_later") return "Store & Sell Later";
  if (key === "transport_alt") return "Transport to Alt Mandi";
  return "Pending";
}

export function formatShortDate(iso: string): string {
  try {
    const d = new Date(iso);
    return d.toLocaleDateString("en-IN", { day: "2-digit", month: "short" });
  } catch {
    return iso;
  }
}
