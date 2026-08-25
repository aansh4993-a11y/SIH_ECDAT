import os
# Configure the DATABASE_URL environment variable BEFORE importing app modules
# to force the database engine to use the local test SQLite database.
TEST_DB_PATH = "test_export.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH}"

import io
import zipfile
import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine, SessionLocal
from app.main import app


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


def test_export_cbom_endpoint(client, db_session):
    """
    Test that the GET /api/scans/{scan_id}/export endpoint returns a valid CBOM structure.
    """
    # 1. Post a scan
    dummy_zip = io.BytesIO()
    with zipfile.ZipFile(dummy_zip, "w") as z:
        z.writestr("auth.py", "import hashlib\ndef h(p): return hashlib.md5(p)")
    dummy_zip.seek(0)

    response = client.post(
        "/api/scans/",
        data={"risk_horizon_years": 2.0},
        files={"file": ("auth.zip", dummy_zip, "application/zip")}
    )
    assert response.status_code == 201
    scan_id = response.json()["id"]

    # 2. Hit export endpoint
    export_response = client.get(f"/api/scans/{scan_id}/export")
    assert export_response.status_code == 200
    cbom = export_response.json()
    
    # 3. Assert CBOM specification fields
    assert cbom["bomFormat"] == "CBOM"
    assert cbom["specVersion"] == "1.0"
    assert "auth.zip" in cbom["scan_target"]
    
    components = cbom["components"]
    assert len(components) >= 2
    
    # Check that MD5 details are in the exported components list
    md5_comp = next(c for c in components if c["name"].upper() == "MD5")
    assert md5_comp["type"] == "cryptographic-asset"
    assert md5_comp["location"]["file"] == "auth.py"
    assert md5_comp["properties"]["risk_tier"] == "Critical"
    assert md5_comp["properties"]["quantum_vulnerable"] is True
    assert md5_comp["recommendation"]["alternative"] == "SHA-256 or SHA-3"
