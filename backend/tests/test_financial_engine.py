"""Unit tests for the deterministic Decimal financial calculation engine."""
import pytest
from pydantic import ValidationError

from app.schemas import ProfitCalculationRequest
from app.services.financial_engine import calculate_strategies, to_quintals, verify_consistency


def _base_req(**overrides):
    data = {
        "crop_code": "wheat",
        "quantity": 100.0,
        "unit": "quintal",
        "current_local_price": 2500.0,
        "future_expected_price": 2720.0,
        "future_low_price": 2550.0,
        "future_high_price": 2890.0,
        "destination_price": 2860.0,
        "storage_days": 30,
        "storage_cost_per_q_per_month": 26.0,
        "estimated_loss_percent": 1.0,
        "local_transport_cost": 1800.0,
        "alt_transport_cost": 14000.0,
        "handling_cost_per_quintal": 18.0,
        "market_fee_percent": 1.5,
        "commission_percent": 2.0,
        "loading_unloading_alt_extra": 2200.0,
    }
    data.update(overrides)
    return ProfitCalculationRequest(**data)


def test_unit_conversions():
    assert float(to_quintals(100, "quintal")) == 100.0
    assert float(to_quintals(1000, "kg")) == 10.0
    assert float(to_quintals(5, "metric_ton")) == 50.0


def test_sell_now_exact_math():
    res = calculate_strategies(_base_req())
    sell_now = next(s for s in res.strategies if s.strategy_key == "sell_now")
    # Gross = 100 * 2500 = 250000
    # Fee (1.5%) = 3750, Comm (2.0%) = 5000, Transport = 1800, Handling = 1800 => Expenses = 12350
    # Net = 237650
    assert sell_now.gross_revenue_inr == 250000.0
    assert sell_now.expenses.total_expenses_inr == 12350.0
    assert sell_now.net_return_inr == 237650.0


def test_storage_does_not_double_count_spoilage():
    res = calculate_strategies(_base_req(estimated_loss_percent=2.0, storage_days=30, future_expected_price=2700.0))
    store = next(s for s in res.strategies if s.strategy_key == "store_later")
    assert store.effective_quantity_quintals == 98.0
    assert store.gross_revenue_inr == 98.0 * 2700.0
    # Cash expenses must NOT include spoilage_loss_value_inr again
    expected_cash = (
        store.expenses.transport_inr
        + store.expenses.handling_and_loading_inr
        + store.expenses.storage_inr
        + store.expenses.market_fee_inr
        + store.expenses.commission_inr
    )
    assert round(store.expenses.total_expenses_inr, 2) == round(expected_cash, 2)
    assert round(store.net_return_inr, 2) == round(store.gross_revenue_inr - expected_cash, 2)


def test_consistency_check_passes():
    res = calculate_strategies(_base_req())
    ok, issues = verify_consistency(res)
    assert ok, f"Unexpected issues: {issues}"
    assert [s.rank for s in res.strategies] == [1, 2, 3]
    assert res.strategies[0].net_return_inr >= res.strategies[1].net_return_inr >= res.strategies[2].net_return_inr


def test_invalid_inputs_rejected():
    with pytest.raises(ValidationError):
        _base_req(quantity=0)
    with pytest.raises(ValidationError):
        _base_req(quantity=-10)
    with pytest.raises(ValidationError):
        _base_req(current_local_price=-100)


def test_kg_and_metric_ton_equivalence():
    r_q = calculate_strategies(_base_req(quantity=10, unit="quintal"))
    r_kg = calculate_strategies(_base_req(quantity=1000, unit="kg"))
    r_mt = calculate_strategies(_base_req(quantity=1, unit="metric_ton"))
    assert r_q.best_net_return_inr == r_kg.best_net_return_inr == r_mt.best_net_return_inr
