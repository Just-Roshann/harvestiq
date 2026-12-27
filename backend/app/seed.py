"""Realistic, clearly labelled DEMO dataset seeder for HARVESTIQ.

All seeded price records are explicitly marked `data_mode='demo'` and attributed
to `HARVESTIQ Simulated Reference Dataset (DEMO)`. Never presented as live prices.
"""
from __future__ import annotations

import math
import random
from datetime import date, datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models import (
    CommodityPrice,
    Crop,
    DataSource,
    HistoricalPrice,
    Mandi,
    StorageAssumption,
    User,
    FarmerProfile,
)

CROPS_SEED = [
    {
        "code": "wheat",
        "name": "Wheat",
        "name_hi": "गेहूं",
        "category": "cereal",
        "variety": "Sharbati / Lokwan",
        "perishability": "low",
        "msp_inr_per_quintal": 2425.0,
        "typical_season": "Rabi",
        "default_shelf_life_days": 180,
        "base_price": 2580.0,
        "volatility": 0.011,
        "trend_slope": 0.0014,
        "seasonal_amp": 0.055,
    },
    {
        "code": "soybean",
        "name": "Soybean",
        "name_hi": "सोयाबीन",
        "category": "oilseed",
        "variety": "JS-335 Yellow",
        "perishability": "low",
        "msp_inr_per_quintal": 4892.0,
        "typical_season": "Kharif",
        "default_shelf_life_days": 150,
        "base_price": 4620.0,
        "volatility": 0.016,
        "trend_slope": 0.0011,
        "seasonal_amp": 0.075,
    },
    {
        "code": "mustard",
        "name": "Mustard",
        "name_hi": "सरसों",
        "category": "oilseed",
        "variety": "Yellow / Pusa Bold",
        "perishability": "low",
        "msp_inr_per_quintal": 5950.0,
        "typical_season": "Rabi",
        "default_shelf_life_days": 180,
        "base_price": 5840.0,
        "volatility": 0.013,
        "trend_slope": 0.0012,
        "seasonal_amp": 0.06,
    },
    {
        "code": "onion",
        "name": "Onion",
        "name_hi": "प्याज",
        "category": "vegetable",
        "variety": "Red Nasik / Garwa",
        "perishability": "medium",
        "msp_inr_per_quintal": None,
        "typical_season": "Rabi / Late Kharif",
        "default_shelf_life_days": 90,
        "base_price": 2180.0,
        "volatility": 0.036,
        "trend_slope": 0.0020,
        "seasonal_amp": 0.19,
    },
    {
        "code": "tomato",
        "name": "Tomato",
        "name_hi": "टमाटर",
        "category": "vegetable",
        "variety": "Hybrid Desi",
        "perishability": "high",
        "msp_inr_per_quintal": None,
        "typical_season": "Year-round",
        "default_shelf_life_days": 14,
        "base_price": 1760.0,
        "volatility": 0.052,
        "trend_slope": -0.0008,
        "seasonal_amp": 0.24,
    },
]

# Real Indian APMC mandi locations with approximate geographic coordinates
MANDIS_SEED = [
    {"code": "indore", "name": "Indore Mandi", "district": "Indore", "state": "Madhya Pradesh", "latitude": 22.7196, "longitude": 75.8577, "fee": 1.5, "comm": 2.0, "load": 18.0, "enam": True, "cap": 28000, "bias": 1.02},
    {"code": "ujjain", "name": "Ujjain Mandi", "district": "Ujjain", "state": "Madhya Pradesh", "latitude": 23.1765, "longitude": 75.7885, "fee": 1.5, "comm": 1.8, "load": 16.0, "enam": True, "cap": 18000, "bias": 0.99},
    {"code": "dewas", "name": "Dewas Mandi", "district": "Dewas", "state": "Madhya Pradesh", "latitude": 22.9676, "longitude": 76.0534, "fee": 1.5, "comm": 1.9, "load": 16.0, "enam": True, "cap": 14000, "bias": 0.97},
    {"code": "bhopal", "name": "Bhopal Karond Mandi", "district": "Bhopal", "state": "Madhya Pradesh", "latitude": 23.2599, "longitude": 77.4126, "fee": 1.5, "comm": 2.0, "load": 18.0, "enam": True, "cap": 22000, "bias": 1.04},
    {"code": "sehore", "name": "Sehore Mandi", "district": "Sehore", "state": "Madhya Pradesh", "latitude": 23.2032, "longitude": 77.0844, "fee": 1.5, "comm": 1.75, "load": 15.0, "enam": True, "cap": 16000, "bias": 1.06},
    {"code": "lasalgaon", "name": "Lasalgaon APMC", "district": "Nashik", "state": "Maharashtra", "latitude": 20.1419, "longitude": 74.2392, "fee": 1.0, "comm": 2.2, "load": 20.0, "enam": True, "cap": 32000, "bias": 1.05},
    {"code": "pune", "name": "Pune Market Yard", "district": "Pune", "state": "Maharashtra", "latitude": 18.4876, "longitude": 73.8689, "fee": 1.0, "comm": 2.5, "load": 24.0, "enam": True, "cap": 35000, "bias": 1.09},
    {"code": "nagpur", "name": "Nagpur Kalamna APMC", "district": "Nagpur", "state": "Maharashtra", "latitude": 21.1686, "longitude": 79.1337, "fee": 1.05, "comm": 2.0, "load": 20.0, "enam": True, "cap": 26000, "bias": 1.03},
    {"code": "ludhiana", "name": "Ludhiana Grain Market", "district": "Ludhiana", "state": "Punjab", "latitude": 30.9010, "longitude": 75.8573, "fee": 2.0, "comm": 2.5, "load": 19.0, "enam": True, "cap": 40000, "bias": 1.01},
    {"code": "khanna", "name": "Khanna Grain Market", "district": "Ludhiana", "state": "Punjab", "latitude": 30.7046, "longitude": 76.2217, "fee": 2.0, "comm": 2.5, "load": 19.0, "enam": True, "cap": 45000, "bias": 1.03},
    {"code": "karnal", "name": "Karnal Anaj Mandi", "district": "Karnal", "state": "Haryana", "latitude": 29.6857, "longitude": 76.9905, "fee": 2.0, "comm": 2.5, "load": 18.0, "enam": True, "cap": 30000, "bias": 1.00},
    {"code": "hisar", "name": "Hisar Mandi", "district": "Hisar", "state": "Haryana", "latitude": 29.1492, "longitude": 75.7217, "fee": 2.0, "comm": 2.5, "load": 18.0, "enam": True, "cap": 24000, "bias": 0.98},
    {"code": "kota", "name": "Kota Bhamashah Mandi", "district": "Kota", "state": "Rajasthan", "latitude": 25.1462, "longitude": 75.8620, "fee": 1.6, "comm": 2.25, "load": 17.0, "enam": True, "cap": 27000, "bias": 1.03},
    {"code": "alwar", "name": "Alwar Mandi", "district": "Alwar", "state": "Rajasthan", "latitude": 27.5530, "longitude": 76.6346, "fee": 1.6, "comm": 2.25, "load": 17.0, "enam": True, "cap": 21000, "bias": 1.05},
    {"code": "jaipur", "name": "Jaipur Muhana Mandi", "district": "Jaipur", "state": "Rajasthan", "latitude": 26.8229, "longitude": 75.7478, "fee": 1.6, "comm": 2.25, "load": 20.0, "enam": True, "cap": 36000, "bias": 1.07},
    {"code": "agra", "name": "Agra Mandi", "district": "Agra", "state": "Uttar Pradesh", "latitude": 27.1767, "longitude": 78.0081, "fee": 1.5, "comm": 2.0, "load": 18.0, "enam": True, "cap": 22000, "bias": 0.99},
    {"code": "kanpur", "name": "Kanpur Nauvasta Mandi", "district": "Kanpur", "state": "Uttar Pradesh", "latitude": 26.4499, "longitude": 80.3319, "fee": 1.5, "comm": 2.0, "load": 18.0, "enam": True, "cap": 25000, "bias": 1.01},
    {"code": "azadpur", "name": "Azadpur Mandi (Delhi)", "district": "North Delhi", "state": "Delhi", "latitude": 28.7077, "longitude": 77.1786, "fee": 1.0, "comm": 2.5, "load": 26.0, "enam": True, "cap": 55000, "bias": 1.12},
]

STORAGE_MATRIX = {
    "wheat": [
        ("ambient", 12.0, 2.2, "20–32 °C", "50–65%", 90, "On-farm gunny bag storage; higher weevil & moisture risk beyond 60 days."),
        ("warehouse", 26.0, 0.85, "18–25 °C", "45–55%", 180, "Accredited dry warehouse (WDRA benchmark assumption, pest-treated)."),
        ("hermetic", 34.0, 0.35, "15–24 °C", "40–50%", 240, "Hermetic PICS/silo bag storage; minimal insect & weight loss."),
        ("cold_storage", 95.0, 0.25, "8–14 °C", "45–55%", 300, "Rarely economical for grain compared to dry warehousing."),
    ],
    "soybean": [
        ("ambient", 14.0, 2.5, "20–32 °C", "50–65%", 60, "Oilseed moisture uptake risk during humid spells."),
        ("warehouse", 28.0, 1.0, "16–24 °C", "45–55%", 150, "Standard WDRA-grade dry godown storage."),
        ("hermetic", 38.0, 0.45, "15–22 °C", "40–50%", 210, "Hermetic bags preserve oil content and germination quality."),
        ("cold_storage", 100.0, 0.3, "8–14 °C", "45–55%", 240, "High energy cost; typically reserved for seed lots."),
    ],
    "mustard": [
        ("ambient", 14.0, 1.8, "18–30 °C", "45–60%", 90, "Well-ventilated dry room storage."),
        ("warehouse", 27.0, 0.75, "16–24 °C", "45–55%", 180, "Covered dry warehouse with fumigation schedule."),
        ("hermetic", 36.0, 0.35, "14–22 °C", "40–50%", 240, "Sealed bags prevent rancidity and moisture ingress."),
        ("cold_storage", 95.0, 0.25, "8–14 °C", "45–55%", 300, "Not usually cost-effective vs dry warehouse."),
    ],
    "onion": [
        ("ambient", 18.0, 6.5, "24–30 °C", "65–70%", 45, "Open-mesh ventilated chawl; weight shrinkage & sprouting accelerate rapidly."),
        ("warehouse", 38.0, 3.8, "22–28 °C", "60–68%", 90, "Improved ventilated onion storage structure with air-ducts."),
        ("hermetic", 52.0, 8.5, "15–24 °C", "80–90%", 21, "Not recommended for onions due to trapped respiration moisture."),
        ("cold_storage", 125.0, 1.8, "0–2 °C", "65–70%", 150, "Controlled cold room curbs sprouting and moisture shrinkage."),
    ],
    "tomato": [
        ("ambient", 22.0, 22.0, "20–28 °C", "75–85%", 5, "Extremely perishable; rapid softening and bruising at ambient temperatures."),
        ("warehouse", 48.0, 16.0, "18–22 °C", "75–85%", 8, "Shaded packhouse offers only short holding buffer."),
        ("hermetic", 60.0, 26.0, "18–24 °C", "90%+", 4, "Unsuitable; anaerobic decay occurs rapidly."),
        ("cold_storage", 145.0, 5.5, "10–13 °C", "85–90%", 21, "Ripening-stage cold storage extends marketable life modestly."),
    ],
}


def seed_database(db: Session) -> None:
    """Idempotently populate reference crops, mandis, storage assumptions, data sources, and 180-day DEMO history."""
    now = datetime.now(timezone.utc)
    today = date.today()

    # Demo user profile
    if not db.query(User).filter(User.email == "demo@harvestiq.local").first():
        u = User(email="demo@harvestiq.local", full_name="Demo Farmer Profile", role="farmer")
        db.add(u)
        db.flush()
        db.add(FarmerProfile(user_id=u.id, state="Madhya Pradesh", district="Indore", preferred_language="en", preferred_unit="quintal", farm_size_acres=12.5))

    # Data sources
    sources_meta = [
        ("datagovin_agmarknet", "Open Government Data India (Agmarknet)", "prices", "demo", "ready_when_keyed", "Requires optional DATA_GOV_IN_API_KEY (resource 9ef84268-d588-465a-a308-a864a43d0070). Using labelled DEMO dataset locally."),
        ("harvestiq_demo_prices", "HARVESTIQ Simulated Reference Dataset (DEMO)", "prices", "demo", "operational", "Offline-first 180-day realistic simulated mandi dataset across 5 crops and 18 APMC mandis."),
        ("osm_osrm", "OpenStreetMap OSRM Routing", "routing", "live", "operational", "Public OSRM routing adapter with Haversine road-factor fallback (1.28x multiplier)."),
        ("open_meteo", "Open-Meteo Weather Context", "weather", "live", "operational", "Live ambient temperature/humidity lookup for post-harvest storage risk; seasonal baseline fallback."),
        ("storage_reference", "Commodity Storage Reference Tables", "storage", "demo", "operational", "Configurable WDRA/post-harvest loss & cost reference matrix."),
        ("google_gemini", "Google Gemini AI (google-genai SDK)", "ai", "demo", "needs_key", "Set GEMINI_API_KEY in .env to enable live LLM synthesis. Deterministic multi-agent mode active."),
    ]
    for key, name, cat, mode, status, notes in sources_meta:
        existing = db.query(DataSource).filter(DataSource.key == key).first()
        if not existing:
            db.add(DataSource(key=key, name=name, category=cat, mode=mode, status=status, last_checked_at=now, last_updated_at=now, notes=notes))

    # Crops
    crop_map: dict[str, Crop] = {}
    for c in CROPS_SEED:
        existing = db.query(Crop).filter(Crop.code == c["code"]).first()
        if not existing:
            existing = Crop(
                code=c["code"],
                name=c["name"],
                name_hi=c["name_hi"],
                category=c["category"],
                variety=c["variety"],
                perishability=c["perishability"],
                msp_inr_per_quintal=c["msp_inr_per_quintal"],
                typical_season=c["typical_season"],
                default_shelf_life_days=c["default_shelf_life_days"],
            )
            db.add(existing)
            db.flush()
        crop_map[c["code"]] = existing

    # Mandis
    mandi_map: dict[str, Mandi] = {}
    for m in MANDIS_SEED:
        existing = db.query(Mandi).filter(Mandi.code == m["code"]).first()
        if not existing:
            existing = Mandi(
                code=m["code"],
                name=m["name"],
                district=m["district"],
                state=m["state"],
                latitude=m["latitude"],
                longitude=m["longitude"],
                market_fee_percent=m["fee"],
                commission_percent=m["comm"],
                loading_charge_per_quintal=m["load"],
                enam_linked=m["enam"],
                storage_capacity_mt=m["cap"],
            )
            db.add(existing)
            db.flush()
        mandi_map[m["code"]] = existing

    # Storage assumptions
    if db.query(StorageAssumption).count() == 0:
        for crop_code, rows in STORAGE_MATRIX.items():
            crop = crop_map[crop_code]
            for stype, cost_m, loss_30, temp_c, hum, max_d, note in rows:
                db.add(
                    StorageAssumption(
                        crop_id=crop.id,
                        storage_type=stype,
                        cost_per_quintal_per_month_inr=cost_m,
                        base_loss_rate_per_30d=loss_30,
                        ideal_temp_c=temp_c,
                        ideal_humidity_pct=hum,
                        max_recommended_days=max_d,
                        reference_note=note,
                    )
                )

    # Historical & latest commodity prices (180 days, deterministic RNG for reproducible demos)
    if db.query(HistoricalPrice).count() == 0:
        rng = random.Random(20261226)
        hist_batch: list[HistoricalPrice] = []
        price_batch: list[CommodityPrice] = []

        days = 180
        mandi_bias = {m["code"]: m["bias"] for m in MANDIS_SEED}

        for c_meta in CROPS_SEED:
            crop = crop_map[c_meta["code"]]
            base = c_meta["base_price"]
            vol = c_meta["volatility"]
            slope = c_meta["trend_slope"]
            amp = c_meta["seasonal_amp"]

            for m_idx, m_meta in enumerate(MANDIS_SEED):
                mandi = mandi_map[m_meta["code"]]
                bias = mandi_bias[m_meta["code"]]
                # Give each mandi a slight commodity affinity spread so "alt mandi" comparisons are meaningful
                crop_mandi_affinity = 1.0 + ((hash((c_meta["code"], m_meta["code"])) % 9) - 4) * 0.011
                running = base * bias * crop_mandi_affinity
                phase = (m_idx % 5) * 0.35

                # Keep a slight upward bias for wheat/mustard/soybean in recent weeks for clear strategy trade-offs
                last_min = last_max = last_modal = running
                last_arr = 850.0

                for d_idx in range(days):
                    dt = today - timedelta(days=(days - 1 - d_idx))
                    seasonal = 1.0 + amp * math.sin((2.0 * math.pi * d_idx / 95.0) + phase)
                    drift = 1.0 + slope * ((d_idx - days * 0.45) / 10.0)
                    noise = rng.gauss(0.0, vol)
                    target = base * bias * crop_mandi_affinity * seasonal * drift
                    running = running * 0.72 + target * 0.28 * (1.0 + noise)
                    # Gentle floor
                    running = max(base * 0.52, running)

                    spread_pct = rng.uniform(0.035, 0.075)
                    modal_p = round(running, 2)
                    min_p = round(modal_p * (1.0 - spread_pct), 2)
                    max_p = round(modal_p * (1.0 + spread_pct * 0.9), 2)
                    arrivals = round(max(120.0, (1200.0 + m_idx * 90.0) * (1.0 + 0.3 * math.cos(d_idx / 11.0)) + rng.uniform(-180, 180)), 1)

                    hist_batch.append(
                        HistoricalPrice(
                            crop_id=crop.id,
                            mandi_id=mandi.id,
                            price_date=dt,
                            min_price=min_p,
                            max_price=max_p,
                            modal_price=modal_p,
                            arrivals_quintals=arrivals,
                            source="HARVESTIQ Simulated Historical Series (DEMO)",
                            data_mode="demo",
                        )
                    )
                    last_min, last_max, last_modal, last_arr = min_p, max_p, modal_p, arrivals

                price_batch.append(
                    CommodityPrice(
                        crop_id=crop.id,
                        mandi_id=mandi.id,
                        variety=c_meta["variety"],
                        min_price=last_min,
                        max_price=last_max,
                        modal_price=last_modal,
                        unit="INR/quintal",
                        market_date=today,
                        arrivals_quintals=last_arr,
                        source="HARVESTIQ Simulated Reference Dataset (DEMO)",
                        data_mode="demo",
                        data_quality="validated_demo",
                        fetched_at=now,
                    )
                )

        db.bulk_save_objects(hist_batch)
        db.bulk_save_objects(price_batch)

    db.commit()
