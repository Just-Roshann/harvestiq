"""Agent 06: Selling Strategy Agent (risk-aware decision synthesis with Gemini + deterministic fallback)."""
from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Any, Dict, List

from app.providers.gemini_provider import gemini_provider


def _pick_risk_adjusted_strategy(strategies: List[Dict[str, Any]], risk_tolerance: str) -> Dict[str, Any]:
    """Select the top strategy factoring in user risk tolerance when returns are close."""
    sorted_by_net = sorted(strategies, key=lambda s: s["net_return_inr"], reverse=True)
    top = sorted_by_net[0]
    if risk_tolerance == "conservative":
        # Prefer low-risk Sell Now if within 3.5% of best risky upside
        sell_now = next((s for s in strategies if s["strategy_key"] == "sell_now"), None)
        if sell_now and top["risk_level"] in ("medium", "high"):
            gap_pct = ((top["net_return_inr"] - sell_now["net_return_inr"]) / max(sell_now["net_return_inr"], 1.0)) * 100.0
            if gap_pct < 3.5 or top["downside_net_return_inr"] < sell_now["net_return_inr"] * 0.94:
                return sell_now
    return top


def _evidence_quality(mandi: Dict[str, Any], forecast: Dict[str, Any], storage: Dict[str, Any]) -> str:
    score = 0
    if mandi.get("data_mode") == "live":
        score += 2
    else:
        score += 1
    if forecast.get("data_sufficiency") in ("strong", "adequate"):
        score += 1
    if forecast.get("beats_baseline"):
        score += 1
    if storage.get("risk_level") != "high":
        score += 1
    if score >= 4:
        return "high"
    if score >= 3:
        return "moderate"
    return "cautious"


def _build_deterministic_narrative(
    chosen: Dict[str, Any],
    strategies: List[Dict[str, Any]],
    mandi: Dict[str, Any],
    forecast: Dict[str, Any],
    logistics: Dict[str, Any],
    storage: Dict[str, Any],
    risk_tolerance: str,
    language: str,
) -> Dict[str, Any]:
    sorted_s = sorted(strategies, key=lambda s: s["net_return_inr"], reverse=True)
    runner_up = next((s for s in sorted_s if s["strategy_key"] != chosen["strategy_key"]), None)
    diff_vs_runner = chosen["net_return_inr"] - (runner_up["net_return_inr"] if runner_up else chosen["net_return_inr"])
    crop_name = mandi.get("crop_name", "crop")

    if language == "hi":
        return {
            "headline": f"{chosen['label']} सबसे उपयुक्त विकल्प है",
            "explanation": (
                f"{crop_name} की वर्तमान कीमतों, {storage.get('storage_days', 30)} दिनों के पूर्वानुमान, "
                f"ढुलाई खर्च और भंडारण जोखिम को मिलाकर '{chosen['label']}' से अनुमानित शुद्ध लाभ "
                f"INR {chosen['net_return_inr']:,.0f} है (जोख़िम स्तर: {chosen['risk_level'].upper()}). "
                f"यह कोई गारंटीड लाभ नहीं है—वास्तविक भाव मंडी नीलामी और गुणवत्ता पर निर्भर करेंगे।"
            ),
            "key_decision_factors": [
                f"अनुमानित शुद्ध रिटर्न: INR {chosen['net_return_inr']:,.0f} ({chosen['difference_vs_sell_now_inr']:+,.0f} तत्काल बिक्री की तुलना में)।",
                f"पूर्वानुमानित भाव सीमा: INR {forecast.get('lower_bound', 0):,.0f}–{forecast.get('upper_bound', 0):,.0f}/क्विंटल।",
                f"वैकल्पिक मंडी दूरी: {logistics.get('distance_km', 0):,.1f} किमी (अनुमानित खर्च INR {logistics.get('total_alt_logistics_inr', 0):,.0f})।",
                f"भंडारण हानि अनुमान: {storage.get('estimated_loss_percent', 0):.2f}% ({storage.get('risk_level', 'medium').upper()} जोखिम)।",
            ],
            "farmer_action_checklist": [
                "बिक्री से पहले स्थानीय मंडी का ताज़ा नीलामी भाव और नमी कटौती सत्यापित करें।",
                "वैकल्पिक मंडी भेजने से पहले ट्रांसपोर्टर से लिखित भाड़ा दर लें।",
                "भंडारण करने की स्थिति में WDRA-मान्यता प्राप्त गोदाम रसीद और बीमा की पुष्टि करें।",
            ],
            "risk_summary": (
                f"मंदी की स्थिति (downside) में अनुमानित रिटर्न INR {chosen['downside_net_return_inr']:,.0f} "
                f"और तेज़ी की स्थिति (upside) में INR {chosen['upside_net_return_inr']:,.0f} है।"
            ),
        }

    alt_note = (
        f"It leads {runner_up['label']} by INR {diff_vs_runner:,.0f}."
        if runner_up and diff_vs_runner > 0
        else (
            f"Although {runner_up['label']} projects higher upside, your '{risk_tolerance}' risk profile favors lower downside exposure."
            if runner_up
            else ""
        )
    )

    return {
        "headline": f"{chosen['label']} offers the strongest risk-adjusted net return",
        "explanation": (
            f"After accounting for mandi fees, commission, transport ({logistics.get('distance_km', 0):,.1f} km to "
            f"{logistics.get('destination_mandi_name', 'alt mandi')}), storage cost, and {storage.get('estimated_loss_percent', 0):.2f}% "
            f"estimated deterioration, '{chosen['label']}' projects INR {chosen['net_return_inr']:,.0f} net return "
            f"({chosen['difference_vs_sell_now_inr']:+,.0f} vs immediate sale). {alt_note} "
            "Projected returns are decision-support estimates, not guaranteed profits."
        ),
        "key_decision_factors": [
            f"Projected net return: INR {chosen['net_return_inr']:,.0f} (INR {chosen['net_return_per_quintal_inr']:,.0f}/qtl net).",
            f"Downside/Upside range: INR {chosen['downside_net_return_inr']:,.0f} to INR {chosen['upside_net_return_inr']:,.0f} ({chosen['risk_level'].upper()} risk).",
            f"Forecast ({forecast.get('horizon_days', 30)}d): INR {forecast.get('expected_price', 0):,.0f}/qtl ({forecast.get('expected_change_pct', 0):+.1f}% vs local spot; MAPE {forecast.get('mape', 'N/A')}%).",
            f"Logistics vs spread: INR {mandi.get('price_spread_inr_per_qtl', 0):+,.0f}/qtl gross price spread vs INR {logistics.get('total_alt_logistics_inr', 0):,.0f} total transport & handling.",
        ],
        "farmer_action_checklist": [
            f"Confirm today's auction modal rate and moisture deductions at {chosen['market_name']}.",
            "Obtain a firm written quote from your local transporter before dispatching inter-mandi.",
            "If storing, verify dry warehouse ventilation, pest control, and WDRA receipt availability.",
        ],
        "risk_summary": (
            f"Downside stress scenario projects INR {chosen['downside_net_return_inr']:,.0f} vs base INR {chosen['net_return_inr']:,.0f}. "
            f"Storage risk is rated {storage.get('risk_level', 'medium').upper()} under current conditions."
        ),
    }


def run_selling_strategy_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    started = datetime.now(timezone.utc)
    t0 = time.perf_counter()
    req = state["request"]
    mandi = state.get("mandi_intelligence") or {}
    forecast = state.get("forecast_output") or {}
    logistics = state.get("logistics_output") or {}
    storage = state.get("storage_risk_output") or {}
    profit = state.get("profitability_output") or {}
    strategies = profit.get("strategies") or []
    risk_tolerance = req.get("risk_tolerance", "balanced")
    language = req.get("language", "en")

    chosen = _pick_risk_adjusted_strategy(strategies, risk_tolerance)
    ev_quality = _evidence_quality(mandi, forecast, storage)

    tools_used = ["StrategyRanker", "EvidenceQualityScorer", "HumanConfirmationGate"]
    ai_provider_used = "deterministic_demo"
    gemini_result = None

    # Pass ONLY verified deterministic facts into Gemini for qualitative narrative
    gemini_ctx = {
        "crop": mandi.get("crop_name"),
        "quantity_quintals": profit.get("quantity_quintals"),
        "recommended_strategy": chosen["label"],
        "recommended_market": chosen["market_name"],
        "risk_tolerance": risk_tolerance,
        "evidence_quality": ev_quality,
        "data_mode": mandi.get("data_mode"),
        "strategies": [
            {
                "label": s["label"],
                "market": s["market_name"],
                "net_return_inr": s["net_return_inr"],
                "downside_inr": s["downside_net_return_inr"],
                "upside_inr": s["upside_net_return_inr"],
                "total_expenses_inr": s["expenses"]["total_expenses_inr"],
                "risk_level": s["risk_level"],
                "diff_vs_sell_now_inr": s["difference_vs_sell_now_inr"],
            }
            for s in strategies
        ],
        "forecast_summary": {
            "horizon_days": forecast.get("horizon_days"),
            "expected_price": forecast.get("expected_price"),
            "lower_bound": forecast.get("lower_bound"),
            "upper_bound": forecast.get("upper_bound"),
            "mape_pct": forecast.get("mape"),
        },
        "storage_risk": storage.get("risk_level"),
        "estimated_loss_pct": storage.get("estimated_loss_percent"),
        "distance_km": logistics.get("distance_km"),
    }

    gemini_result = gemini_provider.generate_strategy_narrative(gemini_ctx, language=language)
    if gemini_result:
        narrative = gemini_result
        ai_provider_used = "gemini_live"
        tools_used.append("GoogleGeminiSDK")
    else:
        narrative = _build_deterministic_narrative(
            chosen=chosen,
            strategies=strategies,
            mandi=mandi,
            forecast=forecast,
            logistics=logistics,
            storage=storage,
            risk_tolerance=risk_tolerance,
            language=language,
        )

    warnings = list(state.get("warnings") or [])
    if ai_provider_used != "gemini_live" and gemini_provider.last_error:
        warnings.append(gemini_provider.last_error)

    rec_payload = {
        "recommended_strategy": chosen["strategy_key"],
        "recommended_label": chosen["label"],
        "recommended_market": chosen["market_name"],
        "recommended_net_return_inr": chosen["net_return_inr"],
        "gain_over_sell_now_inr": chosen["difference_vs_sell_now_inr"],
        "risk_level": chosen["risk_level"],
        "evidence_quality": ev_quality,
        "requires_farmer_confirmation": True,
        "ai_provider": ai_provider_used,
        "headline": narrative.get("headline", f"{chosen['label']} recommended"),
        "explanation": narrative.get("explanation", ""),
        "key_decision_factors": narrative.get("key_decision_factors", []),
        "farmer_action_checklist": narrative.get("farmer_action_checklist", []),
        "risk_summary": narrative.get("risk_summary", ""),
        "limitations": [
            "All projected net returns are estimates under stated assumptions and NOT guaranteed realized profits.",
            "External policy shifts (MSP revisions, export limits) and local auction grading are outside historical data scope.",
        ],
    }

    duration_ms = max(1, int((time.perf_counter() - t0) * 1000))
    summary = (
        f"Recommended '{chosen['label']}' (INR {chosen['net_return_inr']:,.0f} projected net, "
        f"{ev_quality} evidence, engine: {ai_provider_used}). Farmer confirmation required before action."
    )

    return {
        "strategy_output": rec_payload,
        "ai_provider_used": ai_provider_used,
        "agent_logs": [
            {
                "agent_id": "agent_06_selling_strategy",
                "agent_name": "Selling Strategy Agent",
                "step_order": 6,
                "status": "completed",
                "task_description": "Synthesize validated returns, risk, and evidence quality into an explainable farmer recommendation.",
                "summary": summary,
                "started_at": started.isoformat(),
                "completed_at": datetime.now(timezone.utc).isoformat(),
                "duration_ms": duration_ms,
                "tools_used_json": tools_used,
                "output_json": rec_payload,
                "warnings_json": [] if ai_provider_used == "gemini_live" else ["Deterministic narrative engine used (GEMINI_API_KEY not configured)."],
            }
        ],
    }
