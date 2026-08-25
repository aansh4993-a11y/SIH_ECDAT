import os
# Configure the DATABASE_URL environment variable BEFORE importing app modules
# to force the database engine to use the local test SQLite database.
TEST_DB_PATH = "test_risk.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH}"

import io
import zipfile
import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine, SessionLocal
from app.main import app
from app.risk.scoring import calculate_risk_tier


@pytest.fixture(name="db_session")
def fixture_db_session():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)
        if os.path.exists(TEST_DB_PATH):
            try:
                os.remove(TEST_DB_PATH)
            except Exception:
                pass


@pytest.fixture(name="client")
def fixture_client(db_session):
    with TestClient(app) as c:
        yield c


def test_calculate_risk_tier():
    """
    Test calculate_risk_tier scenarios.
    """
    # 1. Non-quantum-vulnerable algorithms must be Monitored regardless of timelines (e.g. AES-256)
    assert calculate_risk_tier(quantum_vulnerable=False, x_lifetime=10.0, y_migration=5.0, z_horizon=12.0) == "Monitored"
    assert calculate_risk_tier(quantum_vulnerable=False, x_lifetime=20.0, y_migration=20.0, z_horizon=5.0) == "Monitored"

    # 2. Critical: X + Y >= Z
    # 5.0 + 8.0 = 13.0 >= 12.0 -> Critical
    assert calculate_risk_tier(quantum_vulnerable=True, x_lifetime=5.0, y_migration=8.0, z_horizon=12.0) == "Critical"
    
    # 3. Elevated: X + Y >= Z * 0.6
    # 4.0 + 4.0 = 8.0 >= 7.2 -> Elevated
    assert calculate_risk_tier(quantum_vulnerable=True, x_lifetime=4.0, y_migration=4.0, z_horizon=12.0) == "Elevated"

    # 4. Monitored: X + Y < Z * 0.6
    # 1.0 + 1.0 = 2.0 < 7.2 -> Monitored
    assert calculate_risk_tier(quantum_vulnerable=True, x_lifetime=1.0, y_migration=1.0, z_horizon=12.0) == "Monitored"


def test_risk_scoring_integration(client, db_session):
    """
    Test E2E scan with custom risk horizon and API returns transparent Mosca math.
    """
    # Create in-memory zip payload of MD5 (data_lifetime = 2.0, migration_time = 1.0)
    dummy_zip = io.BytesIO()
    with zipfile.ZipFile(dummy_zip, "w") as z:
        z.writestr("auth.py", "import hashlib\ndef h(p): return hashlib.md5(p)")
    dummy_zip.seek(0)

    # Post a scan with a custom Z parameter (e.g., Z = 3.0 years to Q-day)
    # MD5 is quantum_vulnerable=True
    # X = 2.0 (hash default), Y = 1.0 (default)
    # X + Y = 3.0 >= Z (3.0) -> should be Critical!
    response = client.post(
        "/api/scans/",
        data={"risk_horizon_years": 3.0},
        files={"file": ("auth.zip", dummy_zip, "application/zip")}
    )
    assert response.status_code == 201
    scan_data = response.json()
    assert scan_data["risk_horizon_years"] == 3.0
    scan_id = scan_data["id"]

    # Fetch scan status and artefacts
    status_response = client.get(f"/api/scans/{scan_id}")
    assert status_response.status_code == 200
    scan_result = status_response.json()
    assert scan_result["status"] == "done"
    
    artefacts = scan_result["artefacts"]
    assert len(artefacts) >= 2

    # Check that MD5 was scored as Critical due to X + Y >= Z (2.0 + 1.0 >= 3.0)
    md5_art = next(a for a in artefacts if a["algorithm"] is not None and a["algorithm"].upper() == "MD5")
    assert md5_art["quantum_vulnerable"] is True
    assert md5_art["risk_tier"] == "Critical"
    
    # Assert that raw numbers are stored and mosca_math is transparently shown
    assert md5_art["data_lifetime_years"] == 2.0
    assert md5_art["migration_time_estimate_years"] == 1.0
    assert md5_art["mosca_math"] == "X (2.0) + Y (1.0) vs Z (3.0)"
