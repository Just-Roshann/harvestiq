import type {
  AIStatus,
  AnalysisDetail,
  AnalysisRequestPayload,
  AnalysisSummary,
  CommodityPrice,
  Crop,
  DataSourceStatus,
  ForecastResponse,
  HistoricalSeries,
  Mandi,
  ProfitCalculationResponse,
  StorageOption,
} from "./types";

export function getApiBase(): string {
  if (process.env.NEXT_PUBLIC_API_URL) {
    return process.env.NEXT_PUBLIC_API_URL.replace(/\/$/, "");
  }
  if (typeof window !== "undefined") {
    const host = window.location.hostname;
    if (host === "localhost" || host === "127.0.0.1") {
      return "http://localhost:8000";
    }
    // Same-origin serverless FastAPI routes on Vercel (ZERO localhost references in production)
    return "";
  }
  return "";
}

export const API_BASE = process.env.NEXT_PUBLIC_API_URL || "";

async function fetchJSON<T>(path: string, init?: RequestInit): Promise<T> {
  const url = `${getApiBase()}${path}`;
  const res = await fetch(url, {
    ...init,
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
    cache: "no-store",
  });
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const errBody = await res.json();
      detail = errBody.detail || JSON.stringify(errBody);
    } catch {
      // ignore parse failure
    }
    throw new Error(detail);
  }
  return res.json();
}

export const api = {
  health: () => fetchJSON<Record<string, any>>("/api/health"),
  aiStatus: () => fetchJSON<AIStatus>("/api/ai/status"),
  dataStatus: () => fetchJSON<Record<string, any>>("/api/data/status"),
  knowledgeDocs: () => fetchJSON<{ documents: any[] }>("/api/knowledge/documents"),
  knowledgeSearch: (q: string, crop?: string) =>
    fetchJSON<{ query: string; results: any[]; message: string; index_size: number }>(
      `/api/knowledge/search?q=${encodeURIComponent(q)}${crop ? `&crop=${encodeURIComponent(crop)}` : ""}`
    ),
  ensureSession: () => fetchJSON<{ authenticated: boolean; session_id: string }>("/api/auth/session"),
  reloadAI: () => fetchJSON<AIStatus>("/api/ai/reload", { method: "POST" }),
  dataSources: () => fetchJSON<DataSourceStatus[]>("/api/data-sources/status"),
  commodities: () => fetchJSON<Crop[]>("/api/commodities"),
  markets: (state?: string) => fetchJSON<Mandi[]>(`/api/markets${state ? `?state=${encodeURIComponent(state)}` : ""}`),
  storageOptions: (cropCode?: string) =>
    fetchJSON<StorageOption[]>(`/api/storage-options${cropCode ? `?crop_code=${encodeURIComponent(cropCode)}` : ""}`),
  prices: (params?: { crop?: string; state?: string; mandi?: string; search?: string }) => {
    const q = new URLSearchParams();
    if (params?.crop) q.set("crop", params.crop);
    if (params?.state) q.set("state", params.state);
    if (params?.mandi) q.set("mandi", params.mandi);
    if (params?.search) q.set("search", params.search);
    const qs = q.toString();
    return fetchJSON<CommodityPrice[]>(`/api/prices${qs ? `?${qs}` : ""}`);
  },
  priceHistory: (crop: string, mandi: string, days = 90) =>
    fetchJSON<HistoricalSeries>(
      `/api/prices/history?crop=${encodeURIComponent(crop)}&mandi=${encodeURIComponent(mandi)}&days=${days}`
    ),
  forecast: (crop_code: string, mandi_code: string, horizon_days = 30) =>
    fetchJSON<ForecastResponse>("/api/forecast", {
      method: "POST",
      body: JSON.stringify({ crop_code, mandi_code, horizon_days }),
    }),
  estimateLogistics: (origin_location: string, destination_mandi_code: string, quantity_quintals: number) =>
    fetchJSON<Record<string, any>>("/api/logistics/estimate", {
      method: "POST",
      body: JSON.stringify({ origin_location, destination_mandi_code, quantity_quintals }),
    }),
  calculateProfit: (payload: Record<string, any>) =>
    fetchJSON<ProfitCalculationResponse>("/api/profit/calculate", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  createAnalysis: (payload: AnalysisRequestPayload) =>
    fetchJSON<AnalysisDetail>("/api/analysis", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  decisions: (limit = 50) => fetchJSON<AnalysisSummary[]>(`/api/decisions?limit=${limit}`),
  getAnalysis: (uid: string) => fetchJSON<AnalysisDetail>(`/api/analysis/${encodeURIComponent(uid)}`),
  confirmDecision: (uid: string) =>
    fetchJSON<{ analysis_uid: string; farmer_confirmed: boolean }>(
      `/api/analysis/${encodeURIComponent(uid)}/confirm`,
      { method: "POST" }
    ),
  deleteAnalysis: (uid: string) =>
    fetchJSON<{ deleted: boolean }>(`/api/analysis/${encodeURIComponent(uid)}`, { method: "DELETE" }),
  getSettings: () => fetchJSON<Record<string, any>>("/api/settings"),
  updateSettings: (payload: Record<string, any>) =>
    fetchJSON<Record<string, any>>("/api/settings", {
      method: "PUT",
      body: JSON.stringify(payload),
    }),
  pricesCsvUrl: (crop?: string, state?: string) => {
    const q = new URLSearchParams();
    if (crop) q.set("crop", crop);
    if (state) q.set("state", state);
    const qs = q.toString();
    return `${getApiBase()}/api/prices/export.csv${qs ? `?${qs}` : ""}`;
  },
  reportPdfUrl: (uid: string) => `${getApiBase()}/api/analysis/${encodeURIComponent(uid)}/report.pdf`,
};

export interface StreamEvent {
  event: string;
  data: any;
  timestamp: string;
}

export async function streamAnalysis(
  payload: AnalysisRequestPayload,
  onEvent: (evt: StreamEvent) => void
): Promise<void> {
  const res = await fetch(`${getApiBase()}/api/analysis/stream`, {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok || !res.body) {
    let detail = `Streaming failed (${res.status})`;
    try {
      const b = await res.json();
      detail = b.detail || detail;
    } catch {
      // ignore
    }
    throw new Error(detail);
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const chunks = buffer.split("\n\n");
    buffer = chunks.pop() || "";
    for (const chunk of chunks) {
      const lines = chunk.split("\n");
      for (const line of lines) {
        if (line.startsWith("data:")) {
          const raw = line.slice(5).trim();
          if (!raw) continue;
          try {
            const parsed = JSON.parse(raw) as StreamEvent;
            onEvent(parsed);
          } catch {
            // ignore malformed heartbeat
          }
        }
      }
    }
  }
}
