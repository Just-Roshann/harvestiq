# HARVESTIQ — Automated Test Execution Report

**Date:** 2026-12-28  
**Branch:** `feat/production-hardening`  
**Command:** `backend\.venv\Scripts\python.exe -m pytest -c backend\pytest.ini backend\tests -v`  
**Summary:** **27 passed, 0 failed** in `22.97s`

| Test Suite | Test Name | Status |
|---|---|---|
| `test_agents.py` | `test_full_six_agent_orchestration` | **PASSED** |
| `test_api.py` | `test_health_and_reference_endpoints` | **PASSED** |
| `test_api.py` | `test_analysis_history_and_pdf_report` | **PASSED** |
| `test_api.py` | `test_invalid_profit_and_analysis_rejected` | **PASSED** |
| `test_financial_engine.py` | `test_unit_conversions` | **PASSED** |
| `test_financial_engine.py` | `test_sell_now_exact_math` | **PASSED** |
| `test_financial_engine.py` | `test_storage_does_not_double_count_spoilage` | **PASSED** |
| `test_financial_engine.py` | `test_consistency_check_passes` | **PASSED** |
| `test_financial_engine.py` | `test_invalid_inputs_rejected` | **PASSED** |
| `test_financial_engine.py` | `test_kg_and_metric_ton_equivalence` | **PASSED** |
| `test_forecasting.py` | `test_forecast_normal_series` | **PASSED** |
| `test_forecasting.py` | `test_forecast_limited_history_fallback` | **PASSED** |
| `test_lineage.py` | `test_live_mode_never_returns_demo_history` | **PASSED** |
| `test_rag.py` | `test_rag_wheat_moisture_and_citations` | **PASSED** |
| `test_rag.py` | `test_rag_tomato_chilling_injury` | **PASSED** |
| `test_rag.py` | `test_rag_unrelated_query_returns_no_result` | **PASSED** |
| `test_scenarios.py` | `test_01_normal_wheat_100q_analysis` | **PASSED** |
| `test_scenarios.py` | `test_02_alternative_crop_soybean` | **PASSED** |
| `test_scenarios.py` | `test_03_incomplete_user_input_rejected` | **PASSED** |
| `test_scenarios.py` | `test_04_invalid_inputs_rejected` | **PASSED** |
| `test_scenarios.py` | `test_05_high_storage_risk_tomato_ambient` | **PASSED** |
| `test_scenarios.py` | `test_06_external_market_api_failure_handled` | **PASSED** |
| `test_scenarios.py` | `test_07_gemini_unavailable_fallback_completes` | **PASSED** |
| `test_scenarios.py` | `test_08_conflicting_and_stale_market_data_detected` | **PASSED** |
| `test_scenarios.py` | `test_09_low_forecast_confidence_disclosed` | **PASSED** |
| `test_scenarios.py` | `test_10_validation_and_human_confirmation_audit` | **PASSED** |
| `test_security.py` | `test_security_unauthorized_writes_blocked` | **PASSED** |
