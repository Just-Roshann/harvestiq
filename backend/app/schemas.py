"""Typed Pydantic v2 schemas for HARVESTIQ API and multi-agent workflows."""
from __future__ import annotations

from datetime import date, datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


DataMode = Literal["demo", "live"]
StrategyKey = Literal["sell_now", "store_later", "transport_alt"]
StorageType = Literal["ambient", "warehouse", "cold_storage", "hermetic"]
RiskLevel = Literal["low", "medium", "high"]
UnitType = Literal["quintal", "kg", "metric_ton"]


# --- Reference Entities ---

class CropOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    name_hi: str
    category: str
    variety: str
    perishability: str
    msp_inr_per_quintal: Optional[float] = None
    typical_season: str
    default_shelf_life_days: int


class MandiOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    district: str
    state: str
    latitude: float
    longitude: float
    market_fee_percent: float
    commission_percent: float
    loading_charge_per_quintal: float
    enam_linked: bool
    storage_capacity_mt: int


class CommodityPriceOut(BaseModel):
    id: int
    crop_code: str
    crop_name: str
    crop_name_hi: str
    mandi_code: str
    mandi_name: str
    district: str
    state: str
    variety: str
    min_price: float
    max_price: float
    modal_price: float
    unit: str
    market_date: date
    arrivals_quintals: Optional[float] = None
    source: str
    data_mode: str
    data_quality: str
    fetched_at: datetime


class HistoricalPointOut(BaseModel):
    date: date
    min_price: float
    max_price: float
    modal_price: float
    arrivals_quintals: Optional[float] = None


class HistoricalSeriesOut(BaseModel):
    crop_code: str
    crop_name: str
    mandi_code: str
    mandi_name: str
    state: str
    unit: str
    source: str
    data_mode: str
    points: List[HistoricalPointOut]
    stats: Dict[str, float]


# --- Forecasting ---

class ForecastRequest(BaseModel):
    crop_code: str
    mandi_code: str
    horizon_days: int = Field(default=30, ge=7, le=120)


class ForecastPointOut(BaseModel):
    date: str
    expected_price: float
    lower_bound: float
    upper_bound: float


class ForecastResponse(BaseModel):
    crop_code: str
    crop_name: str
    mandi_code: str
    mandi_name: str
    current_modal_price: float
    horizon_days: int
    expected_price: float
    lower_bound: float
    upper_bound: float
    expected_change_pct: float
    model_name: str
    model_version: Optional[str] = "2.0.0"
    baseline_model_name: str
    mae: Optional[float] = None
    rmse: Optional[float] = None
    mape: Optional[float] = None
    wape: Optional[float] = None
    baseline_mae: Optional[float] = None
    seasonal_naive_mae: Optional[float] = None
    training_observations: Optional[int] = None
    observation_count: Optional[int] = None
    validation_period: Optional[str] = None
    history_start_date: Optional[str] = None
    history_end_date: Optional[str] = None
    last_observation_date: Optional[str] = None
    source_id: Optional[str] = None
    source_url: Optional[str] = None
    quality_checks: Optional[Dict[str, Any]] = None
    beats_baseline: bool = False
    data_sufficiency: str
    confidence_note: str
    limitations: List[str]
    trend_direction: Literal["upward", "downward", "sideways"]
    seasonality_detected: bool
    source: str
    data_mode: str
    historical_tail: List[HistoricalPointOut]
    forecast_points: List[ForecastPointOut]


# --- Financial Calculation ---

class ProfitCalculationRequest(BaseModel):
    crop_code: str = "wheat"
    quantity: float = Field(gt=0, le=100000)
    unit: UnitType = "quintal"
    current_local_price: float = Field(gt=0)
    future_expected_price: float = Field(gt=0)
    future_low_price: Optional[float] = Field(default=None, gt=0)
    future_high_price: Optional[float] = Field(default=None, gt=0)
    destination_price: float = Field(gt=0)
    storage_days: int = Field(default=30, ge=0, le=365)
    storage_cost_per_q_per_month: float = Field(default=28.0, ge=0)
    estimated_loss_percent: float = Field(default=1.2, ge=0, le=60)
    local_transport_cost: float = Field(default=1800.0, ge=0)
    alt_transport_cost: float = Field(default=16500.0, ge=0)
    handling_cost_per_quintal: float = Field(default=22.0, ge=0)
    market_fee_percent: float = Field(default=1.5, ge=0, le=15)
    commission_percent: float = Field(default=2.0, ge=0, le=15)
    loading_unloading_alt_extra: float = Field(default=2400.0, ge=0)

    @field_validator("future_low_price", "future_high_price")
    @classmethod
    def check_positive_opt(cls, v: Optional[float]) -> Optional[float]:
        if v is not None and v <= 0:
            raise ValueError("Price must be greater than zero")
        return v


class CostBreakdown(BaseModel):
    transport_inr: float
    handling_and_loading_inr: float
    storage_inr: float
    spoilage_loss_value_inr: float
    market_fee_inr: float
    commission_inr: float
    other_charges_inr: float
    total_expenses_inr: float


class StrategyCalculation(BaseModel):
    strategy_key: StrategyKey
    label: str
    market_name: str
    rank: int
    initial_quantity_quintals: float
    effective_quantity_quintals: float
    loss_percent: float
    selling_price_per_quintal: float
    gross_revenue_inr: float
    expenses: CostBreakdown
    net_return_inr: float
    net_return_per_quintal_inr: float
    downside_net_return_inr: float
    base_net_return_inr: float
    upside_net_return_inr: float
    difference_vs_sell_now_inr: float
    roi_vs_immediate_pct: float
    risk_level: RiskLevel
    assumptions: List[str]
    calculation_audit: List[str]


class ProfitCalculationResponse(BaseModel):
    currency: str = "INR"
    quantity_quintals: float
    input_unit: UnitType
    strategies: List[StrategyCalculation]
    best_strategy_key: StrategyKey
    best_net_return_inr: float
    gain_over_sell_now_inr: float
    disclaimer: str


# --- Analysis / Multi-Agent Workflow ---

class AnalysisRequest(BaseModel):
    crop_code: str = Field(..., min_length=1, max_length=40)
    quantity: float = Field(..., gt=0, le=100000)
    unit: UnitType = "quintal"
    origin_location: str = Field(..., min_length=2, max_length=160)
    local_mandi_code: str = Field(..., min_length=1, max_length=40)
    destination_mandi_code: Optional[str] = None
    storage_days: int = Field(default=30, ge=7, le=180)
    storage_type: StorageType = "warehouse"
    user_transport_quote_inr: Optional[float] = Field(default=None, ge=0)
    custom_storage_cost_per_q_month: Optional[float] = Field(default=None, ge=0)
    risk_tolerance: Literal["conservative", "balanced", "growth"] = "balanced"
    language: Literal["en", "hi"] = "en"


class AgentExecutionLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    agent_id: str
    agent_name: str
    step_order: int
    status: str
    task_description: str
    summary: str
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    duration_ms: Optional[int] = None
    tools_used_json: List[str] = []
    output_json: Dict[str, Any] = {}
    warnings_json: List[str] = []
    error_message: Optional[str] = None


class StrategyResultOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    strategy_key: str
    label: str
    rank: int
    market_name: str
    effective_quantity_quintals: float
    expected_price_per_quintal: float
    gross_revenue_inr: float
    total_expenses_inr: float
    net_return_inr: float
    downside_net_return_inr: float
    upside_net_return_inr: float
    risk_level: str
    breakdown_json: Dict[str, Any]
    assumptions_json: List[str]


class AnalysisDetailOut(BaseModel):
    analysis_uid: str
    crop_code: str
    crop_name: str
    quantity_quintals: float
    origin_location: str
    local_mandi_code: str
    destination_mandi_code: Optional[str]
    storage_days: int
    storage_type: str
    data_mode: str
    ai_provider: str
    status: str
    recommended_strategy: Optional[str]
    recommended_net_return_inr: Optional[float]
    evidence_quality: Optional[str]
    farmer_confirmed: bool
    confirmed_at: Optional[datetime] = None
    confirmed_by: Optional[str] = None
    is_owner: bool = False
    request_payload: Dict[str, Any]
    recommendation_payload: Optional[Dict[str, Any]]
    warnings_json: List[str]
    created_at: datetime
    completed_at: Optional[datetime]
    strategies: List[StrategyResultOut]
    agent_logs: List[AgentExecutionLogOut]


class AnalysisSummaryOut(BaseModel):
    analysis_uid: str
    crop_code: str
    crop_name: str
    quantity_quintals: float
    origin_location: str
    local_mandi_code: str
    destination_mandi_code: Optional[str]
    storage_days: int
    data_mode: str
    ai_provider: str
    status: str
    recommended_strategy: Optional[str]
    recommended_net_return_inr: Optional[float]
    evidence_quality: Optional[str]
    farmer_confirmed: bool
    created_at: datetime
    completed_at: Optional[datetime]


class DataSourceStatusOut(BaseModel):
    key: str
    name: str
    category: str
    mode: str
    status: str
    last_checked_at: datetime
    last_updated_at: Optional[datetime] = None
    notes: str


class AIStatusOut(BaseModel):
    gemini_configured: bool
    model: str
    active_mode: str
    data_mode: str
    datagovin_configured: bool
    setup_instructions: List[str]
    last_error: Optional[str] = None


class RouteEstimateRequest(BaseModel):
    origin_location: str
    destination_mandi_code: str
    quantity_quintals: float = Field(gt=0, le=100000)


class SettingsUpdateRequest(BaseModel):
    language: Optional[Literal["en", "hi"]] = None
    currency: Optional[Literal["INR"]] = None
    default_unit: Optional[UnitType] = None
    data_mode: Optional[DataMode] = None
