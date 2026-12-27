"""Shared state schema for the HARVESTIQ six-agent LangGraph orchestrator."""
from __future__ import annotations

import operator
from typing import Annotated, Any, Dict, List, Optional, TypedDict


def merge_dicts(left: Dict[str, Any], right: Dict[str, Any]) -> Dict[str, Any]:
    merged = dict(left or {})
    merged.update(right or {})
    return merged


class OrchestratorState(TypedDict, total=False):
    analysis_uid: str
    request: Dict[str, Any]
    data_mode: str

    # Validation
    input_valid: bool
    validation_errors: List[str]
    quantity_quintals: float

    # Specialized agent structured outputs
    mandi_intelligence: Dict[str, Any]
    forecast_output: Dict[str, Any]
    logistics_output: Dict[str, Any]
    storage_risk_output: Dict[str, Any]
    profitability_output: Dict[str, Any]
    strategy_output: Dict[str, Any]

    # Consistency & audit
    consistency_ok: bool
    ai_provider_used: str

    # Aggregated logs & warnings (reducer-safe for parallel branches)
    agent_logs: Annotated[List[Dict[str, Any]], operator.add]
    warnings: Annotated[List[str], operator.add]
