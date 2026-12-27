"""Normalized SQLAlchemy ORM schema for HARVESTIQ (15 tables)."""
from __future__ import annotations

from datetime import datetime, date, timezone
from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(160), nullable=False)
    role: Mapped[str] = mapped_column(String(40), default="farmer", nullable=False)  # farmer | fpo | advisor
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    profile: Mapped[FarmerProfile | None] = relationship("FarmerProfile", back_populates="user", uselist=False)


class FarmerProfile(Base):
    __tablename__ = "farmer_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    state: Mapped[str] = mapped_column(String(80), nullable=False)
    district: Mapped[str] = mapped_column(String(100), nullable=False)
    preferred_language: Mapped[str] = mapped_column(String(10), default="en")
    preferred_unit: Mapped[str] = mapped_column(String(20), default="quintal")
    farm_size_acres: Mapped[float | None] = mapped_column(Float, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    user: Mapped[User] = relationship("User", back_populates="profile")


class Crop(Base):
    __tablename__ = "crops"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(40), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    name_hi: Mapped[str] = mapped_column(String(80), nullable=False)
    category: Mapped[str] = mapped_column(String(40), nullable=False)  # cereal | oilseed | vegetable
    variety: Mapped[str] = mapped_column(String(80), default="FAQ / Standard")
    perishability: Mapped[str] = mapped_column(String(20), default="low")  # low | medium | high
    msp_inr_per_quintal: Mapped[float | None] = mapped_column(Float, nullable=True)
    typical_season: Mapped[str] = mapped_column(String(60), default="Rabi")
    default_shelf_life_days: Mapped[int] = mapped_column(Integer, default=120)


class Mandi(Base):
    __tablename__ = "mandis"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(40), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    district: Mapped[str] = mapped_column(String(100), nullable=False)
    state: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    market_fee_percent: Mapped[float] = mapped_column(Float, default=1.5)
    commission_percent: Mapped[float] = mapped_column(Float, default=2.0)
    loading_charge_per_quintal: Mapped[float] = mapped_column(Float, default=18.0)
    enam_linked: Mapped[bool] = mapped_column(Boolean, default=True)
    storage_capacity_mt: Mapped[int] = mapped_column(Integer, default=12000)


class DataSource(Base):
    __tablename__ = "data_sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    key: Mapped[str] = mapped_column(String(60), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    category: Mapped[str] = mapped_column(String(40), nullable=False)  # prices | routing | weather | storage | ai
    mode: Mapped[str] = mapped_column(String(20), default="demo")  # live | demo | unavailable
    status: Mapped[str] = mapped_column(String(30), default="operational")
    last_checked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    last_updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[str] = mapped_column(Text, default="")


class CommodityPrice(Base):
    __tablename__ = "commodity_prices"
    __table_args__ = (
        UniqueConstraint("crop_id", "mandi_id", "market_date", "data_mode", name="uq_price_crop_mandi_date_mode"),
        Index("ix_commodity_prices_lookup", "crop_id", "mandi_id", "market_date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    crop_id: Mapped[int] = mapped_column(ForeignKey("crops.id", ondelete="CASCADE"), nullable=False)
    mandi_id: Mapped[int] = mapped_column(ForeignKey("mandis.id", ondelete="CASCADE"), nullable=False)
    variety: Mapped[str] = mapped_column(String(80), default="Standard")
    min_price: Mapped[float] = mapped_column(Float, nullable=False)
    max_price: Mapped[float] = mapped_column(Float, nullable=False)
    modal_price: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[str] = mapped_column(String(30), default="INR/quintal")
    market_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    arrivals_quintals: Mapped[float | None] = mapped_column(Float, nullable=True)
    source: Mapped[str] = mapped_column(String(120), nullable=False)
    data_mode: Mapped[str] = mapped_column(String(20), default="demo")
    data_quality: Mapped[str] = mapped_column(String(30), default="validated")
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    crop: Mapped[Crop] = relationship("Crop")
    mandi: Mapped[Mandi] = relationship("Mandi")


class HistoricalPrice(Base):
    __tablename__ = "historical_prices"
    __table_args__ = (
        UniqueConstraint("crop_id", "mandi_id", "price_date", name="uq_hist_crop_mandi_date"),
        Index("ix_historical_prices_series", "crop_id", "mandi_id", "price_date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    crop_id: Mapped[int] = mapped_column(ForeignKey("crops.id", ondelete="CASCADE"), nullable=False)
    mandi_id: Mapped[int] = mapped_column(ForeignKey("mandis.id", ondelete="CASCADE"), nullable=False)
    price_date: Mapped[date] = mapped_column(Date, nullable=False)
    min_price: Mapped[float] = mapped_column(Float, nullable=False)
    max_price: Mapped[float] = mapped_column(Float, nullable=False)
    modal_price: Mapped[float] = mapped_column(Float, nullable=False)
    arrivals_quintals: Mapped[float | None] = mapped_column(Float, nullable=True)
    source: Mapped[str] = mapped_column(String(120), default="HARVESTIQ Simulated Historical Series (DEMO)")
    data_mode: Mapped[str] = mapped_column(String(20), default="demo")


class MarketForecast(Base):
    __tablename__ = "market_forecasts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    crop_id: Mapped[int] = mapped_column(ForeignKey("crops.id", ondelete="CASCADE"), nullable=False)
    mandi_id: Mapped[int] = mapped_column(ForeignKey("mandis.id", ondelete="CASCADE"), nullable=False)
    horizon_days: Mapped[int] = mapped_column(Integer, nullable=False)
    model_name: Mapped[str] = mapped_column(String(100), nullable=False)
    expected_price: Mapped[float] = mapped_column(Float, nullable=False)
    lower_bound: Mapped[float] = mapped_column(Float, nullable=False)
    upper_bound: Mapped[float] = mapped_column(Float, nullable=False)
    mae: Mapped[float | None] = mapped_column(Float, nullable=True)
    mape: Mapped[float | None] = mapped_column(Float, nullable=True)
    baseline_mae: Mapped[float | None] = mapped_column(Float, nullable=True)
    data_sufficiency: Mapped[str] = mapped_column(String(30), default="adequate")
    points_json: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class TransportEstimate(Base):
    __tablename__ = "transport_estimates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    origin_label: Mapped[str] = mapped_column(String(160), nullable=False)
    destination_mandi_id: Mapped[int] = mapped_column(ForeignKey("mandis.id", ondelete="CASCADE"), nullable=False)
    distance_km: Mapped[float] = mapped_column(Float, nullable=False)
    vehicle_type: Mapped[str] = mapped_column(String(60), nullable=False)
    trips: Mapped[int] = mapped_column(Integer, default=1)
    transport_cost_inr: Mapped[float] = mapped_column(Float, nullable=False)
    handling_cost_inr: Mapped[float] = mapped_column(Float, nullable=False)
    total_cost_inr: Mapped[float] = mapped_column(Float, nullable=False)
    source: Mapped[str] = mapped_column(String(120), default="Estimated Road Factor")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class StorageAssumption(Base):
    __tablename__ = "storage_assumptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    crop_id: Mapped[int] = mapped_column(ForeignKey("crops.id", ondelete="CASCADE"), nullable=False)
    storage_type: Mapped[str] = mapped_column(String(50), nullable=False)  # ambient | warehouse | cold_storage | hermetic
    cost_per_quintal_per_month_inr: Mapped[float] = mapped_column(Float, nullable=False)
    base_loss_rate_per_30d: Mapped[float] = mapped_column(Float, nullable=False)
    ideal_temp_c: Mapped[str] = mapped_column(String(40), nullable=False)
    ideal_humidity_pct: Mapped[str] = mapped_column(String(40), nullable=False)
    max_recommended_days: Mapped[int] = mapped_column(Integer, nullable=False)
    reference_note: Mapped[str] = mapped_column(Text, default="")

    crop: Mapped[Crop] = relationship("Crop")


class SellingAnalysis(Base):
    __tablename__ = "selling_analyses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    analysis_uid: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    crop_code: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    crop_name: Mapped[str] = mapped_column(String(80), nullable=False)
    quantity_quintals: Mapped[float] = mapped_column(Float, nullable=False)
    origin_location: Mapped[str] = mapped_column(String(160), nullable=False)
    local_mandi_code: Mapped[str] = mapped_column(String(40), nullable=False)
    destination_mandi_code: Mapped[str | None] = mapped_column(String(40), nullable=True)
    storage_days: Mapped[int] = mapped_column(Integer, default=30)
    storage_type: Mapped[str] = mapped_column(String(40), default="warehouse")
    data_mode: Mapped[str] = mapped_column(String(20), default="demo")
    ai_provider: Mapped[str] = mapped_column(String(60), default="deterministic_demo")
    status: Mapped[str] = mapped_column(String(30), default="pending", index=True)
    recommended_strategy: Mapped[str | None] = mapped_column(String(40), nullable=True)
    recommended_net_return_inr: Mapped[float | None] = mapped_column(Float, nullable=True)
    evidence_quality: Mapped[str | None] = mapped_column(String(30), nullable=True)
    farmer_confirmed: Mapped[bool] = mapped_column(Boolean, default=False)
    owner_session_id: Mapped[str | None] = mapped_column(String(80), nullable=True, index=True)
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    confirmed_by: Mapped[str | None] = mapped_column(String(120), nullable=True)
    confirmation_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    request_payload: Mapped[dict] = mapped_column(JSON, default=dict)
    recommendation_payload: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    warnings_json: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    strategies: Mapped[list[StrategyResult]] = relationship(
        "StrategyResult", back_populates="analysis", cascade="all, delete-orphan"
    )
    agent_logs: Mapped[list[AgentExecutionLog]] = relationship(
        "AgentExecutionLog", back_populates="analysis", cascade="all, delete-orphan"
    )


class StrategyResult(Base):
    __tablename__ = "strategy_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    analysis_id: Mapped[int] = mapped_column(ForeignKey("selling_analyses.id", ondelete="CASCADE"), nullable=False, index=True)
    strategy_key: Mapped[str] = mapped_column(String(40), nullable=False)  # sell_now | store_later | transport_alt
    label: Mapped[str] = mapped_column(String(100), nullable=False)
    rank: Mapped[int] = mapped_column(Integer, default=1)
    market_name: Mapped[str] = mapped_column(String(120), nullable=False)
    effective_quantity_quintals: Mapped[float] = mapped_column(Float, nullable=False)
    expected_price_per_quintal: Mapped[float] = mapped_column(Float, nullable=False)
    gross_revenue_inr: Mapped[float] = mapped_column(Float, nullable=False)
    total_expenses_inr: Mapped[float] = mapped_column(Float, nullable=False)
    net_return_inr: Mapped[float] = mapped_column(Float, nullable=False)
    downside_net_return_inr: Mapped[float] = mapped_column(Float, nullable=False)
    upside_net_return_inr: Mapped[float] = mapped_column(Float, nullable=False)
    risk_level: Mapped[str] = mapped_column(String(20), default="medium")
    breakdown_json: Mapped[dict] = mapped_column(JSON, default=dict)
    assumptions_json: Mapped[list] = mapped_column(JSON, default=list)

    analysis: Mapped[SellingAnalysis] = relationship("SellingAnalysis", back_populates="strategies")


class AgentExecutionLog(Base):
    __tablename__ = "agent_execution_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    analysis_id: Mapped[int] = mapped_column(ForeignKey("selling_analyses.id", ondelete="CASCADE"), nullable=False, index=True)
    agent_id: Mapped[str] = mapped_column(String(40), nullable=False)
    agent_name: Mapped[str] = mapped_column(String(100), nullable=False)
    step_order: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False)  # queued | running | completed | warning | failed
    task_description: Mapped[str] = mapped_column(Text, default="")
    summary: Mapped[str] = mapped_column(Text, default="")
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    tools_used_json: Mapped[list] = mapped_column(JSON, default=list)
    output_json: Mapped[dict] = mapped_column(JSON, default=dict)
    warnings_json: Mapped[list] = mapped_column(JSON, default=list)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    analysis: Mapped[SellingAnalysis] = relationship("SellingAnalysis", back_populates="agent_logs")


class SavedReport(Base):
    __tablename__ = "saved_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    analysis_id: Mapped[int] = mapped_column(ForeignKey("selling_analyses.id", ondelete="CASCADE"), nullable=False, index=True)
    format: Mapped[str] = mapped_column(String(20), default="pdf")
    file_name: Mapped[str] = mapped_column(String(180), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, default=0)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ApplicationSetting(Base):
    __tablename__ = "application_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    key: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    value_json: Mapped[dict] = mapped_column(JSON, default=dict)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    action: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    actor: Mapped[str] = mapped_column(String(120), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(60), nullable=False)
    resource_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    outcome: Mapped[str] = mapped_column(String(30), nullable=False)
    ip_address: Mapped[str] = mapped_column(String(64), default="local")
    details_json: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class KnowledgeDocument(Base):
    __tablename__ = "knowledge_documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    doc_key: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    issuing_org: Mapped[str] = mapped_column(String(160), nullable=False)
    publication_date: Mapped[str] = mapped_column(String(40), default="")
    source_url: Mapped[str] = mapped_column(String(500), default="")
    crop_tags: Mapped[str] = mapped_column(String(200), default="all")
    license_note: Mapped[str] = mapped_column(String(240), default="Public educational/technical guidance summary")
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    chunks: Mapped[list[KnowledgeChunk]] = relationship(
        "KnowledgeChunk", back_populates="document", cascade="all, delete-orphan"
    )


class KnowledgeChunk(Base):
    __tablename__ = "knowledge_chunks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("knowledge_documents.id", ondelete="CASCADE"), nullable=False, index=True)
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    page_ref: Mapped[str] = mapped_column(String(80), default="Section 1")
    crop_code: Mapped[str] = mapped_column(String(40), default="general", index=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)

    document: Mapped[KnowledgeDocument] = relationship("KnowledgeDocument", back_populates="chunks")
