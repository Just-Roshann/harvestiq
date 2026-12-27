"""Deterministic Decimal-safe financial calculation engine for HARVESTIQ.

All currency calculations use Python `decimal.Decimal` with ROUND_HALF_UP precision.
The LLM NEVER performs arithmetic; this engine is the single source of truth for
comparing:
  - Strategy A: Sell Now (Immediate Local Mandi Sale)
  - Strategy B: Store and Sell Later
  - Strategy C: Transport to Another Mandi
"""
from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, List, Optional, Tuple

from app.schemas import (
    CostBreakdown,
    ProfitCalculationRequest,
    ProfitCalculationResponse,
    RiskLevel,
    StrategyCalculation,
    UnitType,
)

TWO_DP = Decimal("0.01")
FOUR_DP = Decimal("0.0001")


def D(val: float | int | str | Decimal) -> Decimal:
    return Decimal(str(val))


def money(val: Decimal) -> Decimal:
    return val.quantize(TWO_DP, rounding=ROUND_HALF_UP)


def to_quintals(quantity: float, unit: UnitType) -> Decimal:
    """Convert supported units to quintals (1 quintal = 100 kg, 1 metric ton = 10 quintals)."""
    q = D(quantity)
    if q <= Decimal("0"):
        raise ValueError("Quantity must be greater than zero.")
    if unit == "quintal":
        return q
    if unit == "kg":
        return (q / D("100")).quantize(FOUR_DP, rounding=ROUND_HALF_UP)
    if unit == "metric_ton":
        return (q * D("10")).quantize(FOUR_DP, rounding=ROUND_HALF_UP)
    raise ValueError(f"Unsupported unit: {unit}")


def _calc_strategy_sell_now(
    qty_q: Decimal,
    local_price: Decimal,
    local_transport: Decimal,
    handling_per_q: Decimal,
    market_fee_pct: Decimal,
    commission_pct: Decimal,
    local_market_name: str,
) -> StrategyCalculation:
    gross = money(qty_q * local_price)
    handling = money(qty_q * handling_per_q)
    transport = money(local_transport)
    market_fee = money(gross * (market_fee_pct / D("100")))
    commission = money(gross * (commission_pct / D("100")))
    total_exp = money(transport + handling + market_fee + commission)
    net = money(gross - total_exp)

    # Immediate sale carries minimal price execution variance (±1.5% spot swing)
    downside_gross = money(qty_q * local_price * D("0.985"))
    upside_gross = money(qty_q * local_price * D("1.015"))
    downside_net = money(
        downside_gross
        - transport
        - handling
        - money(downside_gross * ((market_fee_pct + commission_pct) / D("100")))
    )
    upside_net = money(
        upside_gross
        - transport
        - handling
        - money(upside_gross * ((market_fee_pct + commission_pct) / D("100")))
    )

    net_per_q = money(net / qty_q)
    return StrategyCalculation(
        strategy_key="sell_now",
        label="Sell Immediately",
        market_name=local_market_name,
        rank=1,
        initial_quantity_quintals=float(money(qty_q)),
        effective_quantity_quintals=float(money(qty_q)),
        loss_percent=0.0,
        selling_price_per_quintal=float(money(local_price)),
        gross_revenue_inr=float(gross),
        expenses=CostBreakdown(
            transport_inr=float(transport),
            handling_and_loading_inr=float(handling),
            storage_inr=0.0,
            spoilage_loss_value_inr=0.0,
            market_fee_inr=float(market_fee),
            commission_inr=float(commission),
            other_charges_inr=0.0,
            total_expenses_inr=float(total_exp),
        ),
        net_return_inr=float(net),
        net_return_per_quintal_inr=float(net_per_q),
        downside_net_return_inr=float(downside_net),
        base_net_return_inr=float(net),
        upside_net_return_inr=float(upside_net),
        difference_vs_sell_now_inr=0.0,
        roi_vs_immediate_pct=0.0,
        risk_level="low",
        assumptions=[
            f"Spot modal price of INR {money(local_price)}/qtl realized at {local_market_name}.",
            f"Local haulage of INR {money(transport)} and handling of INR {money(handling_per_q)}/qtl.",
            f"Statutory market fee ({market_fee_pct}%) and commission ({commission_pct}%) applied to gross revenue.",
            "No storage duration or post-harvest deterioration applied (±1.5% same-day auction variance).",
        ],
        calculation_audit=[
            f"Gross = {money(qty_q)} qtl × INR {money(local_price)} = INR {gross}",
            f"Expenses = Transport ({transport}) + Handling ({handling}) + Fee ({market_fee}) + Comm ({commission}) = INR {total_exp}",
            f"Net Return A = INR {gross} - INR {total_exp} = INR {net}",
        ],
    )


def _calc_strategy_store_later(
    qty_q: Decimal,
    future_price: Decimal,
    future_low_price: Decimal,
    future_high_price: Decimal,
    storage_days: int,
    storage_cost_per_q_month: Decimal,
    loss_pct: Decimal,
    local_transport: Decimal,
    handling_per_q: Decimal,
    market_fee_pct: Decimal,
    commission_pct: Decimal,
    local_market_name: str,
    sell_now_net: Decimal,
    storage_risk_level: RiskLevel,
) -> StrategyCalculation:
    loss_fraction = loss_pct / D("100")
    effective_qty = (qty_q * (D("1") - loss_fraction)).quantize(FOUR_DP, rounding=ROUND_HALF_UP)
    lost_qty = qty_q - effective_qty

    gross_effective = money(effective_qty * future_price)
    spoilage_value = money(lost_qty * future_price)

    months = D(storage_days) / D("30")
    storage_cost = money(qty_q * storage_cost_per_q_month * months)
    # Extra in/out warehouse handling is modeled as 1.35x single-pass handling (no double-counting transport beyond final haulage)
    handling = money(qty_q * handling_per_q * D("1.35"))
    transport = money(local_transport)
    market_fee = money(gross_effective * (market_fee_pct / D("100")))
    commission = money(gross_effective * (commission_pct / D("100")))
    # Note: spoilage reduces effective quantity already, so DO NOT subtract spoilage_value again from gross_effective!
    cash_expenses = money(transport + handling + storage_cost + market_fee + commission)
    net = money(gross_effective - cash_expenses)

    # Downside: lower forecast price + 1.3x higher loss rate (capped at 60%)
    down_loss_frac = min(D("0.60"), loss_fraction * D("1.3"))
    down_eff_qty = qty_q * (D("1") - down_loss_frac)
    down_gross = money(down_eff_qty * future_low_price)
    down_net = money(
        down_gross
        - transport
        - handling
        - storage_cost
        - money(down_gross * ((market_fee_pct + commission_pct) / D("100")))
    )

    # Upside: upper forecast price + 0.7x loss rate
    up_loss_frac = loss_fraction * D("0.7")
    up_eff_qty = qty_q * (D("1") - up_loss_frac)
    up_gross = money(up_eff_qty * future_high_price)
    up_net = money(
        up_gross
        - transport
        - handling
        - storage_cost
        - money(up_gross * ((market_fee_pct + commission_pct) / D("100")))
    )

    diff = money(net - sell_now_net)
    roi_pct = money((diff / sell_now_net) * D("100")) if sell_now_net > Decimal("0") else Decimal("0.00")
    net_per_q = money(net / qty_q)

    return StrategyCalculation(
        strategy_key="store_later",
        label=f"Store {storage_days} Days & Sell",
        market_name=f"{local_market_name} (Post-Storage)",
        rank=2,
        initial_quantity_quintals=float(money(qty_q)),
        effective_quantity_quintals=float(money(effective_qty)),
        loss_percent=float(money(loss_pct)),
        selling_price_per_quintal=float(money(future_price)),
        gross_revenue_inr=float(gross_effective),
        expenses=CostBreakdown(
            transport_inr=float(transport),
            handling_and_loading_inr=float(handling),
            storage_inr=float(storage_cost),
            spoilage_loss_value_inr=float(spoilage_value),
            market_fee_inr=float(market_fee),
            commission_inr=float(commission),
            other_charges_inr=0.0,
            total_expenses_inr=float(cash_expenses),
        ),
        net_return_inr=float(net),
        net_return_per_quintal_inr=float(net_per_q),
        downside_net_return_inr=float(downside_net := down_net),
        base_net_return_inr=float(net),
        upside_net_return_inr=float(up_net),
        difference_vs_sell_now_inr=float(diff),
        roi_vs_immediate_pct=float(roi_pct),
        risk_level=storage_risk_level,
        assumptions=[
            f"Projected price INR {money(future_price)}/qtl (range INR {money(future_low_price)}–{money(future_high_price)}) in {storage_days} days.",
            f"Storage fee INR {money(storage_cost_per_q_month)}/qtl/month pro-rated over {storage_days} days.",
            f"Quantity loss of {money(loss_pct)}% reduces saleable volume to {money(effective_qty)} qtl (implied value INR {spoilage_value}; NOT double-counted in cash expenses).",
            "Downside stress-tests lower price bound with 1.3x spoilage loss rate.",
        ],
        calculation_audit=[
            f"Effective Qty = {money(qty_q)} × (1 - {loss_fraction.quantize(FOUR_DP)}) = {money(effective_qty)} qtl",
            f"Gross Effective = {money(effective_qty)} qtl × INR {money(future_price)} = INR {gross_effective}",
            f"Cash Expenses = Storage ({storage_cost}) + Handling ({handling}) + Transport ({transport}) + Fee ({market_fee}) + Comm ({commission}) = INR {cash_expenses}",
            f"Implied Spoilage Value (informational, already removed from qty) = INR {spoilage_value}",
            f"Net Return B = INR {gross_effective} - INR {cash_expenses} = INR {net}",
        ],
    )


def _calc_strategy_transport_alt(
    qty_q: Decimal,
    dest_price: Decimal,
    alt_transport: Decimal,
    handling_per_q: Decimal,
    loading_unloading_extra: Decimal,
    market_fee_pct: Decimal,
    commission_pct: Decimal,
    dest_market_name: str,
    sell_now_net: Decimal,
    transit_loss_pct: Decimal = Decimal("0.25"),
) -> StrategyCalculation:
    eff_qty = (qty_q * (D("1") - transit_loss_pct / D("100"))).quantize(FOUR_DP, rounding=ROUND_HALF_UP)
    lost_qty = qty_q - eff_qty
    gross = money(eff_qty * dest_price)
    transit_loss_val = money(lost_qty * dest_price)

    transport = money(alt_transport)
    handling = money(qty_q * handling_per_q + loading_unloading_extra)
    market_fee = money(gross * (market_fee_pct / D("100")))
    commission = money(gross * (commission_pct / D("100")))
    total_exp = money(transport + handling + market_fee + commission)
    net = money(gross - total_exp)

    # Inter-mandi spot arrival risk (±3.0% price swing + 10% fuel/delay variance on freight)
    down_gross = money(eff_qty * dest_price * D("0.97"))
    up_gross = money(eff_qty * dest_price * D("1.03"))
    down_net = money(
        down_gross
        - money(transport * D("1.10"))
        - handling
        - money(down_gross * ((market_fee_pct + commission_pct) / D("100")))
    )
    up_net = money(
        up_gross
        - transport
        - handling
        - money(up_gross * ((market_fee_pct + commission_pct) / D("100")))
    )

    diff = money(net - sell_now_net)
    roi_pct = money((diff / sell_now_net) * D("100")) if sell_now_net > Decimal("0") else Decimal("0.00")
    net_per_q = money(net / qty_q)

    return StrategyCalculation(
        strategy_key="transport_alt",
        label="Transport to Alt Mandi",
        market_name=dest_market_name,
        rank=3,
        initial_quantity_quintals=float(money(qty_q)),
        effective_quantity_quintals=float(money(eff_qty)),
        loss_percent=float(money(transit_loss_pct)),
        selling_price_per_quintal=float(money(dest_price)),
        gross_revenue_inr=float(gross),
        expenses=CostBreakdown(
            transport_inr=float(transport),
            handling_and_loading_inr=float(handling),
            storage_inr=0.0,
            spoilage_loss_value_inr=float(transit_loss_val),
            market_fee_inr=float(market_fee),
            commission_inr=float(commission),
            other_charges_inr=0.0,
            total_expenses_inr=float(total_exp),
        ),
        net_return_inr=float(net),
        net_return_per_quintal_inr=float(net_per_q),
        downside_net_return_inr=float(down_net),
        base_net_return_inr=float(net),
        upside_net_return_inr=float(up_net),
        difference_vs_sell_now_inr=float(diff),
        roi_vs_immediate_pct=float(roi_pct),
        risk_level="medium",
        assumptions=[
            f"Destination modal price of INR {money(dest_price)}/qtl at {dest_market_name}.",
            f"Inter-mandi freight estimate of INR {money(transport)} plus loading/unloading charges of INR {money(loading_unloading_extra)}.",
            f"Minor transit shrinkage of {transit_loss_pct}% modeled (value INR {transit_loss_val}; not double-counted).",
            "Downside models -3% destination auction movement and +10% freight buffer.",
        ],
        calculation_audit=[
            f"Effective Qty = {money(qty_q)} × (1 - {transit_loss_pct}%) = {money(eff_qty)} qtl",
            f"Gross Revenue C = {money(eff_qty)} × INR {money(dest_price)} = INR {gross}",
            f"Expenses = Freight ({transport}) + Handling/Load ({handling}) + Fee ({market_fee}) + Comm ({commission}) = INR {total_exp}",
            f"Net Return C = INR {gross} - INR {total_exp} = INR {net}",
        ],
    )


def calculate_strategies(
    req: ProfitCalculationRequest,
    local_market_name: str = "Local Mandi",
    dest_market_name: str = "Alternative Mandi",
    dest_market_fee_pct: Optional[float] = None,
    dest_commission_pct: Optional[float] = None,
    storage_risk_level: RiskLevel = "medium",
    transit_loss_pct: float = 0.25,
) -> ProfitCalculationResponse:
    """Calculate, compare, and rank all three post-harvest selling strategies deterministically."""
    qty_q = to_quintals(req.quantity, req.unit)
    local_price = D(req.current_local_price)
    future_price = D(req.future_expected_price)
    future_low = D(req.future_low_price) if req.future_low_price else future_price * D("0.92")
    future_high = D(req.future_high_price) if req.future_high_price else future_price * D("1.08")
    if future_low > future_price:
        future_low = future_price
    if future_high < future_price:
        future_high = future_price

    dest_price = D(req.destination_price)
    local_transport = D(req.local_transport_cost)
    alt_transport = D(req.alt_transport_cost)
    handling_q = D(req.handling_cost_per_quintal)
    fee_pct = D(req.market_fee_percent)
    comm_pct = D(req.commission_percent)
    dest_fee = D(dest_market_fee_pct) if dest_market_fee_pct is not None else fee_pct
    dest_comm = D(dest_commission_pct) if dest_commission_pct is not None else comm_pct

    strat_a = _calc_strategy_sell_now(
        qty_q=qty_q,
        local_price=local_price,
        local_transport=local_transport,
        handling_per_q=handling_q,
        market_fee_pct=fee_pct,
        commission_pct=comm_pct,
        local_market_name=local_market_name,
    )

    strat_b = _calc_strategy_store_later(
        qty_q=qty_q,
        future_price=future_price,
        future_low_price=future_low,
        future_high_price=future_high,
        storage_days=req.storage_days,
        storage_cost_per_q_month=D(req.storage_cost_per_q_per_month),
        loss_pct=D(req.estimated_loss_percent),
        local_transport=local_transport,
        handling_per_q=handling_q,
        market_fee_pct=fee_pct,
        commission_pct=comm_pct,
        local_market_name=local_market_name,
        sell_now_net=D(strat_a.net_return_inr),
        storage_risk_level=storage_risk_level,
    )

    strat_c = _calc_strategy_transport_alt(
        qty_q=qty_q,
        dest_price=dest_price,
        alt_transport=alt_transport,
        handling_per_q=handling_q,
        loading_unloading_extra=D(req.loading_unloading_alt_extra),
        market_fee_pct=dest_fee,
        commission_pct=dest_comm,
        dest_market_name=dest_market_name,
        sell_now_net=D(strat_a.net_return_inr),
        transit_loss_pct=D(transit_loss_pct),
    )

    ranked = sorted([strat_a, strat_b, strat_c], key=lambda s: s.net_return_inr, reverse=True)
    for idx, strat in enumerate(ranked, start=1):
        strat.rank = idx

    best = ranked[0]
    gain = float(money(D(best.net_return_inr) - D(strat_a.net_return_inr)))

    return ProfitCalculationResponse(
        currency="INR",
        quantity_quintals=float(money(qty_q)),
        input_unit=req.unit,
        strategies=ranked,
        best_strategy_key=best.strategy_key,
        best_net_return_inr=best.net_return_inr,
        gain_over_sell_now_inr=gain,
        disclaimer=(
            "Projected net returns are deterministic calculations based on stated assumptions and "
            "market/forecast inputs. Actual realized profits depend on auction grade, moisture, "
            "spot demand, and final logistics quotes. HARVESTIQ does not guarantee profits."
        ),
    )


def verify_consistency(response: ProfitCalculationResponse) -> Tuple[bool, List[str]]:
    """Audit arithmetic consistency across all calculated strategies."""
    issues: List[str] = []
    for s in response.strategies:
        recomputed_gross = money(D(s.effective_quantity_quintals) * D(s.selling_price_per_quintal))
        if abs(recomputed_gross - D(s.gross_revenue_inr)) > Decimal("2.0"):
            issues.append(f"{s.strategy_key}: gross revenue mismatch ({recomputed_gross} vs {s.gross_revenue_inr}).")
        recomputed_net = money(D(s.gross_revenue_inr) - D(s.expenses.total_expenses_inr))
        if abs(recomputed_net - D(s.net_return_inr)) > Decimal("1.0"):
            issues.append(f"{s.strategy_key}: net return mismatch ({recomputed_net} vs {s.net_return_inr}).")
        if not (s.downside_net_return_inr <= s.base_net_return_inr <= s.upside_net_return_inr):
            issues.append(f"{s.strategy_key}: scenario ordering invalid (downside/base/upside).")
    return len(issues) == 0, issues
