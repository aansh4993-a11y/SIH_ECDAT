import os
# Configure the DATABASE_URL environment variable BEFORE importing app modules
# to force the database engine to use the local test SQLite database.
TEST_DB_PATH = "test_detection.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH}"

import io
import zipfile
import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine, SessionLocal
from app.main import app
from app.detection.scanner import detect_cryptography

FIXTURE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "fixtures", "sample_weak_crypto"))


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


def test_scanner_standalone():
    """
    Test that the detect_cryptography helper correctly identifies weak crypto.
    """
    findings = detect_cryptography(FIXTURE_DIR)
    
    # Assert findings exist
    assert len(findings) >= 3
    
    # Check for MD5
    md5_finding = next((f for f in findings if f["raw_match"].upper() == "MD5"), None)
    assert md5_finding is not None
    assert md5_finding["type"] == "algorithm"
    
    # Check for DES
    des_finding = next((f for f in findings if f["raw_match"].upper() == "DES"), None)
    assert des_finding is not None
    assert des_finding["type"] == "algorithm"
    
    # Check for 1024-bit RSA key_size
    rsa_key_finding = next((f for f in findings if f["type"] == "key_size" and f["raw_match"] == "1024"), None)
    assert rsa_key_finding is not None
    assert rsa_key_finding["confidence"] == "high"


def test_detection_integration_zip(client, db_session):
    """
    Test that calling POST /api/scans with a zip file containing the weak crypto fixtures
    correctly extracts, detects, and saves artefacts to the database.
    """
    # Create in-memory zip payload of our fixtures
    dummy_zip = io.BytesIO()
    with zipfile.ZipFile(dummy_zip, "w") as z:
        for file in ["md5_hash.py", "des_cipher.py", "rsa_key.py"]:
            file_path = os.path.join(FIXTURE_DIR, file)
            with open(file_path, "r", encoding="utf-8") as f:
                z.writestr(file, f.read())
    dummy_zip.seek(0)

    response = client.post(
        "/api/scans/",
        files={"file": ("weak_crypto.zip", dummy_zip, "application/zip")}
    )
    assert response.status_code == 201
    scan_data = response.json()
    scan_id = scan_data["id"]
    
    # Query database to confirm scan status is 'done' (TestClient runs background tasks synchronously)
    status_response = client.get(f"/api/scans/{scan_id}")
    assert status_response.status_code == 200
    assert status_response.json()["status"] == "done"
    
    # Query database for generated artefacts
    artefacts = status_response.json()["artefacts"]
    assert len(artefacts) >= 3
    
    # We should have MD5, DES, and 1024-bit RSA
    algs = [a["algorithm"].upper() for a in artefacts if a["algorithm"] is not None]
    assert any("MD5" in a for a in algs)
    assert any("DES" in a for a in algs)
    
    key_sizes = [a["key_size"] for a in artefacts if a["key_size"] is not None]
    assert 1024 in key_sizes
