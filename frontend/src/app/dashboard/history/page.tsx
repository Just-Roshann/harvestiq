"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { Bot, CheckCircle2, Download, ExternalLink, History, Trash2 } from "lucide-react";
import { api } from "@/lib/api";
import { useApp } from "@/components/providers/AppProvider";
import { formatINR, formatShortDate, strategyShortLabel } from "@/lib/utils";
import type { AnalysisSummary } from "@/lib/types";

export default function DecisionHistoryPage() {
  const { toast } = useApp();
  const [items, setItems] = useState<AnalysisSummary[]>([]);
  const [loading, setLoading] = useState(true);

  const load = () => {
    setLoading(true);
    api
      .decisions(50)
      .then(setItems)
      .catch(() => setItems([]))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  const handleDelete = async (uid: string) => {
    try {
      await api.deleteAnalysis(uid);
      setItems((prev) => prev.filter((i) => i.analysis_uid !== uid));
      toast(`Removed analysis ${uid}.`, "info");
    } catch (err: any) {
      toast(err.message, "error");
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-3">
        <div>
          <div className="text-xs font-mono uppercase tracking-[0.2em] text-sage-olive font-semibold">
            Persisted SQLite Audit Trail
          </div>
          <h1 className="font-serif text-3xl text-forest mt-1">Decision History</h1>
          <p className="text-sm text-forest/65 mt-1">
            Reopen any previous six-agent analysis, verify its recommendations, or download a formatted PDF decision report.
          </p>
        </div>
        <Link
          href="/dashboard/advisor"
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-forest text-ivory-paper text-xs font-semibold hover:bg-forest-soft self-start"
        >
          <Bot className="w-4 h-4 text-gold" /> New Analysis
        </Link>
      </div>

      <div className="rounded-[24px] glass-v-dashboard overflow-hidden">
        <div className="px-5 py-4 border-b border-ivory-line flex items-center gap-2 font-bold text-sm text-forest">
          <History className="w-4 h-4 text-sage-olive" /> Saved Analyses ({items.length})
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-ivory-paper text-left text-[11px] font-mono uppercase tracking-wider text-forest/60">
                <th className="px-4 py-3">Analysis ID</th>
                <th className="px-4 py-3">Commodity</th>
                <th className="px-4 py-3">Qty</th>
                <th className="px-4 py-3">Recommended</th>
                <th className="px-4 py-3 text-right">Projected Net</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Date</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-ivory-line/60">
              {loading ? (
                <tr><td colSpan={8} className="py-12 text-center text-forest/50">Loading saved decisions…</td></tr>
              ) : items.length === 0 ? (
                <tr>
                  <td colSpan={8} className="py-12 text-center text-forest/55">
                    No saved analyses yet. Run the AI Selling Advisor to create your first report.
                  </td>
                </tr>
              ) : (
                items.map((item) => (
                  <tr key={item.analysis_uid} className="hover:bg-ivory-paper/50 transition-colors">
                    <td className="px-4 py-3 font-mono text-xs font-semibold text-forest">{item.analysis_uid}</td>
                    <td className="px-4 py-3 font-semibold text-forest">{item.crop_name}</td>
                    <td className="px-4 py-3 font-mono text-xs text-forest/75">{item.quantity_quintals} qtl</td>
                    <td className="px-4 py-3 text-xs font-semibold text-forest">
                      {strategyShortLabel(item.recommended_strategy)}
                    </td>
                    <td className="px-4 py-3 text-right font-mono font-bold text-forest tabular-nums">
                      {formatINR(item.recommended_net_return_inr)}
                    </td>
                    <td className="px-4 py-3">
                      {item.farmer_confirmed ? (
                        <span className="inline-flex items-center gap-1 text-[10px] font-mono px-2 py-0.5 rounded-full bg-sage/25 text-forest font-semibold">
                          <CheckCircle2 className="w-3 h-3 text-sage-olive" /> Confirmed
                        </span>
                      ) : (
                        <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-gold/20 text-forest uppercase">
                          {item.data_mode}
                        </span>
                      )}
                    </td>
                    <td className="px-4 py-3 text-xs text-forest/60">{formatShortDate(item.created_at)}</td>
                    <td className="px-4 py-3 text-right">
                      <div className="inline-flex items-center gap-1.5">
                        <Link
                          href={`/dashboard/advisor?id=${item.analysis_uid}`}
                          className="p-2 rounded-lg border border-ivory-line hover:bg-forest hover:text-gold transition-colors"
                          title="Open analysis"
                        >
                          <ExternalLink className="w-3.5 h-3.5" />
                        </Link>
                        <a
                          href={api.reportPdfUrl(item.analysis_uid)}
                          className="p-2 rounded-lg border border-ivory-line hover:bg-forest hover:text-gold transition-colors"
                          title="Download PDF report"
                        >
                          <Download className="w-3.5 h-3.5" />
                        </a>
                        <button
                          onClick={() => handleDelete(item.analysis_uid)}
                          className="p-2 rounded-lg border border-ivory-line hover:bg-danger hover:text-white transition-colors"
                          title="Delete analysis"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
