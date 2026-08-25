import os
# Configure the DATABASE_URL environment variable BEFORE importing app modules
# to force the database engine to use the local test SQLite database.
TEST_DB_PATH = "test_classically_broken.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH}"

import io
import zipfile
import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine, SessionLocal
from app.main import app
from app.risk.scoring import calculate_risk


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


def test_calculate_risk_classically_broken():
    """
    Test risk calculation function directly.
    """
    # Classically broken always Critical with reason
    t1, r1 = calculate_risk(classically_broken=True, quantum_vulnerable=False, x_lifetime=1.0, y_migration=1.0, z_horizon=12.0)
    assert t1 == "Critical"
    assert r1 == "classically broken"

    t2, r2 = calculate_risk(classically_broken=True, quantum_vulnerable=True, x_lifetime=0.1, y_migration=0.5, z_horizon=15.0)
    assert t2 == "Critical"
    assert r2 == "classically broken"

    # Quantum vulnerable triggers Mosca calculations
    # X+Y = 16.0 >= 12.0 -> Critical with Mosca reason
    t3, r3 = calculate_risk(classically_broken=False, quantum_vulnerable=True, x_lifetime=15.0, y_migration=1.0, z_horizon=12.0)
    assert t3 == "Critical"
    assert r3 == "quantum-vulnerable, X+Y exceeds Z"

    # X+Y = 8.0 >= 7.2 -> Elevated with Mosca reason
    t4, r4 = calculate_risk(classically_broken=False, quantum_vulnerable=True, x_lifetime=7.0, y_migration=1.0, z_horizon=12.0)
    assert t4 == "Elevated"
    assert r4 == "quantum-vulnerable, X+Y is within 60% of Z"

    # Neither classically broken nor quantum vulnerable -> Monitored
    t5, r5 = calculate_risk(classically_broken=False, quantum_vulnerable=False, x_lifetime=20.0, y_migration=20.0, z_horizon=1.0)
    assert t5 == "Monitored"
    assert r5 == "quantum-resistant"


def test_classically_broken_pipeline_integration(client, db_session):
    """
    Test pipeline end-to-end for MD5, DES, RSA-1024, and AES.
    """
    # Create zip file with a mix of algorithms
    dummy_zip = io.BytesIO()
    with zipfile.ZipFile(dummy_zip, "w") as z:
        # auth/db.py uses MD5 (classically broken) and DES (classically broken)
        z.writestr("auth/db.py", "import hashlib\nfrom Crypto.Cipher import DES\ndef check(p):\n  return hashlib.md5(p.encode())\nc = DES.new(b'12345678')")
        # cert.py uses RSA-1024 (quantum vulnerable, root key has long lifetime)
        z.writestr("cert.py", "from Crypto.PublicKey import RSA\ndef gen():\n  return RSA.generate(1024)")
        # store.py uses AES-256 (quantum resistant)
        z.writestr("store.py", "from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes\ndef crypt(k):\n  return Cipher(algorithms.AES(k), modes.CBC(b'iviviviviviviviv'))")
    dummy_zip.seek(0)

    # Post scan with Z = 12.0 (default)
    response = client.post(
        "/api/scans/",
        data={"risk_horizon_years": 12.0},
        files={"file": ("mix.zip", dummy_zip, "application/zip")}
    )
    assert response.status_code == 201
    scan_id = response.json()["id"]

    # Get results
    scan_res = client.get(f"/api/scans/{scan_id}").json()
    assert scan_res["status"] == "done"
    
    artefacts = scan_res["artefacts"]

    # 1. MD5 should be Critical / "classically broken"
    md5_art = next(a for a in artefacts if a["algorithm"] is not None and a["algorithm"].upper() == "MD5")
    assert md5_art["risk_tier"] == "Critical"
    assert md5_art["risk_reason"] == "classically broken"

    # 2. DES should be Critical / "classically broken"
    des_art = next(a for a in artefacts if a["algorithm"] is not None and a["algorithm"].upper() == "DES")
    assert des_art["risk_tier"] == "Critical"
    assert des_art["risk_reason"] == "classically broken"

    # 3. RSA-1024 is asymmetric, default lifetime = 10.0, Y=1.0. X+Y = 11.0.
    # Z = 12.0. Z*0.6 = 7.2. Since 11.0 >= 7.2 and 11.0 < 12.0, it is Elevated with Mosca reason
    rsa_art = next(a for a in artefacts if a["type"] == "key_size" and a["key_size"] == 1024)
    assert rsa_art["risk_tier"] == "Elevated"
    assert rsa_art["risk_reason"] == "quantum-vulnerable, X+Y is within 60% of Z"

    # Let's override RSA lifetime to 15.0 years (making X+Y = 16.0 >= 12.0)
    # Re-evaluates to Critical / "quantum-vulnerable, X+Y exceeds Z"
    patch_res = client.patch(
        f"/api/artefacts/{rsa_art['id']}",
        json={"data_lifetime_years": 15.0}
    )
    assert patch_res.status_code == 200
    patched_art = patch_res.json()
    assert patched_art["risk_tier"] == "Critical"
    assert patched_art["risk_reason"] == "quantum-vulnerable, X+Y exceeds Z"

    # 4. AES-256 must be Monitored / "quantum-resistant"
    aes_art = next(a for a in artefacts if a["algorithm"] is not None and a["algorithm"].upper() == "AES")
    assert aes_art["risk_tier"] == "Monitored"
    assert aes_art["risk_reason"] == "quantum-resistant"
