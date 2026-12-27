"""Tests proving strict LIVE/DEMO lineage isolation and no silent mixing."""
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config import reload_settings
from app.database import Base
from app.providers.registry import ProviderRegistry
from app.seed import seed_database


def test_live_mode_never_returns_demo_history(monkeypatch, tmp_path: Path):
    db_file = tmp_path / "lineage.db"
    engine = create_engine(f"sqlite:///{db_file.as_posix()}", connect_args={"check_same_thread": False})
    Session = sessionmaker(bind=engine)
    Base.metadata.create_all(bind=engine)
    with Session() as db:
        seed_database(db)

        # Force LIVE mode with no external credentials
        monkeypatch.setenv("DATA_MODE", "live")
        monkeypatch.setenv("DATA_GOV_IN_API_KEY", "")
        monkeypatch.setenv("CEDA_API_KEY", "")
        reload_settings()

        try:
            curr_provider = ProviderRegistry.get_current_price_provider()
            hist_provider = ProviderRegistry.get_historical_price_provider()

            assert curr_provider.get_latest_prices(db, crop_code="wheat") == []
            hist = hist_provider.get_historical_series(db, crop_code="wheat", mandi_code="indore", days=90)
            assert hist["data_mode"] == "live"
            assert hist["points"] == []  # Refused to return DEMO seeded rows!
        finally:
            monkeypatch.setenv("DATA_MODE", "demo")
            reload_settings()
