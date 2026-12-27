# HARVESTIQ — Ten Documented Test Scenarios

All 10 scenarios are implemented as executable automated tests in `backend/tests/test_scenarios.py` (plus dedicated `test_security.py`, `test_rag.py`, `test_lineage.py`, `test_financial_engine.py`, `test_forecasting.py`, `test_agents.py`, `test_api.py`).

| Test ID | Scenario | Input | Expected Behavior | Validation & Safety |
|---|---|---|---|---|
| **TEST 01** | Normal Selling Analysis | Wheat, 100 qtl, Indore → Azadpur, 30d dry warehouse | All 6 agents execute; 3 strategies ranked; explainable recommendation & disclaimer generated | Decimal consistency audit PASSED; owner session cookie issued |
| **TEST 02** | Alternative Crop | Soybean, 60 qtl, Ujjain → Indore | Crop-specific storage assumptions & ICAR RAG citations attached | `rag_citations_count >= 1` verified |
| **TEST 03** | Incomplete User Input | `{"crop_code": "wheat"}` | Structured validation rejection without fabricating missing inputs | HTTP `422 Unprocessable Content` |
| **TEST 04** | Invalid Input | Negative qty, unsupported crop, invalid unit (`bushel`) | Rejected safely without crashing orchestrator | HTTP `400` / `422` |
| **TEST 05** | High Storage Risk | Tomato, 50 qtl, ambient storage, 20 days | Storage Risk Agent flags `high` risk & `warning` status | Shelf-life warning emitted transparently |
| **TEST 06** | External Market API Failure | Mocked `httpx.TimeoutException` on `data.gov.in` | Bounded retry, graceful empty return, clear error message; zero silent DEMO mixing | `allow_demo_fallback=False` enforced |
| **TEST 07** | Gemini Unavailable | `GEMINI_API_KEY` empty | Deterministic Decimal math & local explanation complete cleanly | `active_mode == "deterministic_demo"` disclosed |
| **TEST 08** | Conflicting / Stale Market Data | Duplicate date w/ conflicting modal price, `INR/kg` unit, 10-day-old quote | Validator flags conflicts, removes unit mismatch, flags stale count | Explicit issue list returned |
| **TEST 09** | Low Forecast Confidence | Only 12 observations (<21 minimum) | EWMA fallback, wide intervals, `data_sufficiency="limited"`, `beats_baseline=False` | No overconfident prediction |
| **TEST 10** | Security & Human Confirmation | Anonymous confirm/delete, cross-user confirm/delete, tampered cookie, CSRF origin, valid owner confirm, admin settings | Unauthorized/tampered/CSRF rejected (`401`/`403`); valid owner confirm & admin write succeed (`200`) | Persisted in `AuditLog` |
