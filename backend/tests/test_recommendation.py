import os
# Configure the DATABASE_URL environment variable BEFORE importing app modules
# to force the database engine to use the local test SQLite database.
TEST_DB_PATH = "test_recommendation.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH}"

import io
import zipfile
import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine, SessionLocal
from app.main import app
from app.recommendation.engine import get_recommendation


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


def test_get_recommendation_standalone():
    """
    Test recommendation generation logic directly.
    """
    # 1. MD5 at Critical tier -> SHA-256 or SHA-3
    r1 = get_recommendation("algorithm", "MD5", "Critical")
    assert r1 is not None
    assert r1["alternative"] == "SHA-256 or SHA-3"
    assert "collision attacks" in r1["rationale"]

    # 2. RSA at Elevated tier -> ML-KEM/ML-DSA
    r2 = get_recommendation("algorithm", "RSA", "Elevated")
    assert r2 is not None
    assert "ML-KEM" in r2["alternative"]
    assert "Shor's algorithm" in r2["rationale"]

    # 3. Key size at Elevated tier -> Asymmetric recommendation
    r3 = get_recommendation("key_size", "1024", "Elevated")
    assert r3 is not None
    assert "ML-KEM" in r3["alternative"]
    assert "vulnerable key sizes" in r3["rationale"]

    # 4. AES at Monitored tier -> No recommendation
    r4 = get_recommendation("algorithm", "AES", "Monitored")
    assert r4 is None


def test_recommendation_pipeline_integration(client, db_session):
    """
    Test E2E scan with recommendations populated for Critical findings and empty for Monitored.
    """
    # Zip payload with RSA keygen
    dummy_zip = io.BytesIO()
    with zipfile.ZipFile(dummy_zip, "w") as z:
        z.writestr("auth.py", "from Crypto.PublicKey import RSA\ndef g():\n  return RSA.generate(1024)")
    dummy_zip.seek(0)

    # 1. First Scan: Custom low Z = 2.0 (Making RSA Critical: X=10.0, Y=1.0, X+Y = 11.0 >= 2.0)
    # Recommendations should be populated.
    response1 = client.post(
        "/api/scans/",
        data={"risk_horizon_years": 2.0},
        files={"file": ("auth1.zip", dummy_zip, "application/zip")}
    )
    assert response1.status_code == 201
    scan1_id = response1.json()["id"]

    res1 = client.get(f"/api/scans/{scan1_id}").json()
    assert res1["status"] == "done"
    rsa_art1 = next(a for a in res1["artefacts"] if a["type"] == "key_size" and a["key_size"] == 1024)
    
    assert rsa_art1["risk_tier"] == "Critical"
    assert rsa_art1["recommendation"] is not None
    assert "ML-KEM" in rsa_art1["recommendation"]["alternative"]

    # 2. Second Scan: Custom high Z = 99.0 (Making RSA Monitored: X+Y = 11.0 < 59.4)
    # Recommendations should be None / omitted.
    dummy_zip.seek(0)
    response2 = client.post(
        "/api/scans/",
        data={"risk_horizon_years": 99.0},
        files={"file": ("auth2.zip", dummy_zip, "application/zip")}
    )
    assert response2.status_code == 201
    scan2_id = response2.json()["id"]

    res2 = client.get(f"/api/scans/{scan2_id}").json()
    rsa_art2 = next(a for a in res2["artefacts"] if a["type"] == "key_size" and a["key_size"] == 1024)
    
    assert rsa_art2["risk_tier"] == "Monitored"
    assert rsa_art2["recommendation"] is None
