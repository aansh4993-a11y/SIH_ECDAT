import os
# Configure the DATABASE_URL environment variable BEFORE importing app modules
# to force the database engine to use the local test SQLite database.
TEST_DB_PATH = "test_classification.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH}"

import io
import zipfile
import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine, SessionLocal
from app.main import app
from app.classification.classifier import classify_artefact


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


def test_classifier_heuristics():
    """
    Test standalone classify_artefact rule matching and default parameters.
    """
    # 1. MD5 in app/auth.py -> High Criticality, Hash lifetime, Quantum Vulnerable
    c1 = classify_artefact("algorithm", "MD5", "app/auth.py")
    assert c1["quantum_vulnerable"] is True
    assert c1["category"] == "hash"
    assert c1["data_lifetime_years"] == 2.0
    assert c1["criticality"] == "High"

    # 2. AES in app/main.py -> Medium Criticality, Symmetric lifetime, Not Quantum Vulnerable
    c2 = classify_artefact("algorithm", "AES", "app/main.py")
    assert c2["quantum_vulnerable"] is False
    assert c2["category"] == "symmetric"
    assert c2["data_lifetime_years"] == 5.0
    assert c2["criticality"] == "Medium"

    # 3. RSA key size 1024 in app/payments/keys.py -> High Criticality, Asymmetric lifetime, Quantum Vulnerable
    c3 = classify_artefact("key_size", "1024", "app/payments/keys.py")
    assert c3["quantum_vulnerable"] is True
    assert c3["category"] == "asymmetric"
    assert c3["data_lifetime_years"] == 10.0
    assert c3["criticality"] == "High"


def test_classification_integration_and_patch(client, db_session):
    """
    E2E flow: Ingestion scan -> Check default classifications in DB -> PATCH override.
    """
    # 1. Zip payload with MD5 in auth.py
    dummy_zip = io.BytesIO()
    with zipfile.ZipFile(dummy_zip, "w") as z:
        z.writestr("auth.py", "import hashlib\ndef hash_pass(p): return hashlib.md5(p).hexdigest()")
    dummy_zip.seek(0)

    # Trigger scan
    response = client.post(
        "/api/scans/",
        files={"file": ("auth.zip", dummy_zip, "application/zip")}
    )
    assert response.status_code == 201
    scan_id = response.json()["id"]

    # Retrieve scan results (TestClient runs background tasks synchronously)
    status_response = client.get(f"/api/scans/{scan_id}")
    assert status_response.status_code == 200
    artefacts = status_response.json()["artefacts"]
    
    # Confirm default classification rules were applied
    assert len(artefacts) >= 2  # md5 and hashlib
    md5_art = next(a for a in artefacts if a["algorithm"] is not None and a["algorithm"].upper() == "MD5")
    
    assert md5_art["criticality"] == "High"  # due to auth.py path match
    assert md5_art["data_lifetime_years"] == 2.0  # due to hash category
    assert md5_art["quantum_vulnerable"] is True

    # 2. PATCH override: manually update md5 artefact values
    art_id = md5_art["id"]
    patch_response = client.patch(
        f"/api/artefacts/{art_id}",
        json={"criticality": "Low", "data_lifetime_years": 99.5}
    )
    assert patch_response.status_code == 200
    patched_data = patch_response.json()
    assert patched_data["criticality"] == "Low"
    assert patched_data["data_lifetime_years"] == 99.5

    # 3. Retrieve scan again and assert overrides are persisted
    verify_response = client.get(f"/api/scans/{scan_id}")
    verify_artefacts = verify_response.json()["artefacts"]
    v_md5_art = next(a for a in verify_artefacts if a["id"] == art_id)
    assert v_md5_art["criticality"] == "Low"
    assert v_md5_art["data_lifetime_years"] == 99.5
