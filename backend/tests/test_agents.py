"""Integration tests for the 6-agent LangGraph orchestrator."""
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.agents.orchestrator import execute_analysis
from app.database import Base
from app.models import SellingAnalysis
from app.seed import seed_database


def test_full_six_agent_orchestration(tmp_path: Path):
    db_file = tmp_path / "test_agents.db"
    engine = create_engine(f"sqlite:///{db_file.as_posix()}", connect_args={"check_same_thread": False})
    TestingSession = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    Base.metadata.create_all(bind=engine)
    with TestingSession() as db:
        seed_database(db)

    events = []
    uid = execute_analysis(
        {
            "crop_code": "wheat",
            "quantity": 100.0,
            "unit": "quintal",
            "origin_location": "Sanwer, Indore, MP",
            "local_mandi_code": "indore",
            "destination_mandi_code": "azadpur",
            "storage_days": 30,
            "storage_type": "warehouse",
            "risk_tolerance": "balanced",
            "language": "en",
        },
        db_factory=TestingSession,
        on_event=events.append,
    )

    assert uid.startswith("HIQ-")
    agent_completed_events = [e for e in events if e["event"] == "agent_completed"]
    assert len(agent_completed_events) == 6

    with TestingSession() as db:
        rec = db.query(SellingAnalysis).filter(SellingAnalysis.analysis_uid == uid).first()
        assert rec is not None
        assert rec.status == "completed"
        assert len(rec.strategies) == 3
        assert len(rec.agent_logs) == 6
        assert rec.recommended_strategy in ("sell_now", "store_later", "transport_alt")
        assert rec.recommendation_payload["consistency_ok"] is True
