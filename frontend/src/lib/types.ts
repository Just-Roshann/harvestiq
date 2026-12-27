export type DataMode = "demo" | "live";
export type StrategyKey = "sell_now" | "store_later" | "transport_alt";
export type StorageType = "ambient" | "warehouse" | "cold_storage" | "hermetic";
export type RiskLevel = "low" | "medium" | "high";
export type UnitType = "quintal" | "kg" | "metric_ton";
export type Language = "en" | "hi";

export interface Crop {
  id: number;
  code: string;
  name: string;
  name_hi: string;
  category: string;
  variety: string;
  perishability: RiskLevel;
  msp_inr_per_quintal: number | null;
  typical_season: string;
  default_shelf_life_days: number;
}

export interface Mandi {
  id: number;
  code: string;
  name: string;
  district: string;
  state: string;
  latitude: number;
  longitude: number;
  market_fee_percent: number;
  commission_percent: number;
  loading_charge_per_quintal: number;
  enam_linked: boolean;
  storage_capacity_mt: number;
}

export interface CommodityPrice {
  id: number;
  crop_code: string;
  crop_name: string;
  crop_name_hi: string;
  mandi_code: string;
  mandi_name: string;
  district: string;
  state: string;
  variety: string;
  min_price: number;
  max_price: number;
  modal_price: number;
  unit: string;
  market_date: string;
  arrivals_quintals: number | null;
  source: string;
  data_mode: string;
  data_quality: string;
  fetched_at: string;
}

export interface HistoricalPoint {
  date: string;
  min_price: number;
  max_price: number;
  modal_price: number;
  arrivals_quintals?: number | null;
}

export interface HistoricalSeries {
  crop_code: string;
  crop_name: string;
  mandi_code: string;
  mandi_name: string;
  state: string;
  unit: string;
  source: string;
  data_mode: string;
  points: HistoricalPoint[];
  stats: {
    latest: number;
    period_min: number;
    period_max: number;
    period_avg: number;
    change_pct: number;
  };
}

export interface ForecastPoint {
  date: string;
  expected_price: number;
  lower_bound: number;
  upper_bound: number;
}

export interface ForecastResponse {
  crop_code: string;
  crop_name: string;
  mandi_code: string;
  mandi_name: string;
  current_modal_price: number;
  horizon_days: number;
  expected_price: number;
  lower_bound: number;
  upper_bound: number;
  expected_change_pct: number;
  model_name: string;
  model_version?: string;
  baseline_model_name: string;
  mae: number | null;
  rmse: number | null;
  mape: number | null;
  wape?: number | null;
  baseline_mae: number | null;
  seasonal_naive_mae?: number | null;
  training_observations?: number | null;
  observation_count?: number | null;
  validation_period?: string | null;
  history_start_date?: string | null;
  history_end_date?: string | null;
  last_observation_date?: string | null;
  source_id?: string | null;
  source_url?: string | null;
  beats_baseline: boolean;
  data_sufficiency: string;
  confidence_note: string;
  limitations: string[];
  trend_direction: "upward" | "downward" | "sideways";
  seasonality_detected: boolean;
  source: string;
  data_mode: string;
  historical_tail: HistoricalPoint[];
  forecast_points: ForecastPoint[];
}

export interface CostBreakdown {
  transport_inr: number;
  handling_and_loading_inr: number;
  storage_inr: number;
  spoilage_loss_value_inr: number;
  market_fee_inr: number;
  commission_inr: number;
  other_charges_inr: number;
  total_expenses_inr: number;
}

export interface StrategyCalculation {
  strategy_key: StrategyKey;
  label: string;
  market_name: string;
  rank: number;
  initial_quantity_quintals: number;
  effective_quantity_quintals: number;
  loss_percent: number;
  selling_price_per_quintal: number;
  gross_revenue_inr: number;
  expenses: CostBreakdown;
  net_return_inr: number;
  net_return_per_quintal_inr: number;
  downside_net_return_inr: number;
  base_net_return_inr: number;
  upside_net_return_inr: number;
  difference_vs_sell_now_inr: number;
  roi_vs_immediate_pct: number;
  risk_level: RiskLevel;
  assumptions: string[];
  calculation_audit: string[];
}

export interface ProfitCalculationResponse {
  currency: string;
  quantity_quintals: number;
  input_unit: UnitType;
  strategies: StrategyCalculation[];
  best_strategy_key: StrategyKey;
  best_net_return_inr: number;
  gain_over_sell_now_inr: number;
  disclaimer: string;
}

export interface AgentExecutionLog {
  agent_id: string;
  agent_name: string;
  step_order: number;
  status: "queued" | "running" | "completed" | "warning" | "failed";
  task_description: string;
  summary: string;
  started_at?: string | null;
  completed_at?: string | null;
  duration_ms?: number | null;
  tools_used_json: string[];
  output_json: Record<string, any>;
  warnings_json: string[];
  error_message?: string | null;
}

export interface StrategyResult {
  strategy_key: StrategyKey;
  label: string;
  rank: number;
  market_name: string;
  effective_quantity_quintals: number;
  expected_price_per_quintal: number;
  gross_revenue_inr: number;
  total_expenses_inr: number;
  net_return_inr: number;
  downside_net_return_inr: number;
  upside_net_return_inr: number;
  risk_level: RiskLevel;
  breakdown_json: Record<string, any>;
  assumptions_json: string[];
}

export interface AnalysisDetail {
  analysis_uid: string;
  crop_code: string;
  crop_name: string;
  quantity_quintals: number;
  origin_location: string;
  local_mandi_code: string;
  destination_mandi_code: string | null;
  storage_days: number;
  storage_type: StorageType;
  data_mode: string;
  ai_provider: string;
  status: string;
  recommended_strategy: StrategyKey | null;
  recommended_net_return_inr: number | null;
  evidence_quality: string | null;
  farmer_confirmed: boolean;
  request_payload: Record<string, any>;
  recommendation_payload: Record<string, any> | null;
  warnings_json: string[];
  created_at: string;
  completed_at: string | null;
  strategies: StrategyResult[];
  agent_logs: AgentExecutionLog[];
}

export interface AnalysisSummary {
  analysis_uid: string;
  crop_code: string;
  crop_name: string;
  quantity_quintals: number;
  origin_location: string;
  local_mandi_code: string;
  destination_mandi_code: string | null;
  storage_days: number;
  data_mode: string;
  ai_provider: string;
  status: string;
  recommended_strategy: string | null;
  recommended_net_return_inr: number | null;
  evidence_quality: string | null;
  farmer_confirmed: boolean;
  created_at: string;
  completed_at: string | null;
}

export interface DataSourceStatus {
  key: string;
  name: string;
  category: string;
  mode: string;
  status: string;
  last_checked_at: string;
  last_updated_at: string | null;
  notes: string;
}

export interface AIStatus {
  gemini_configured: boolean;
  model: string;
  active_mode: string;
  data_mode: string;
  datagovin_configured: boolean;
  setup_instructions: string[];
  last_error: string | null;
}

export interface AnalysisRequestPayload {
  crop_code: string;
  quantity: number;
  unit: UnitType;
  origin_location: string;
  local_mandi_code: string;
  destination_mandi_code?: string | null;
  storage_days: number;
  storage_type: StorageType;
  user_transport_quote_inr?: number | null;
  custom_storage_cost_per_q_month?: number | null;
  risk_tolerance: "conservative" | "balanced" | "growth";
  language: Language;
}

export interface StorageOption {
  crop_code: string;
  crop_name: string;
  storage_type: StorageType;
  cost_per_quintal_per_month_inr: number;
  base_loss_rate_per_30d: number;
  ideal_temp_c: string;
  ideal_humidity_pct: string;
  max_recommended_days: number;
  reference_note: string;
}
