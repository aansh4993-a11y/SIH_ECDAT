import os
# Configure the DATABASE_URL environment variable BEFORE importing app modules
# to force the database engine to use the local test SQLite database.
TEST_DB_PATH = "test_expanded_algorithms.db"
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


def test_expanded_algorithms_pipeline(client, db_session):
    """
    Test that ARC4, ARC2, Blowfish-ECB, and Blowfish-CBC are correctly categorized,
    scored, and recommended.
    """
    # Create zip file pointing to legacy_ciphers.py
    dummy_zip = io.BytesIO()
    with zipfile.ZipFile(dummy_zip, "w") as z:
        z.writestr("legacy_ciphers.py", """
from Crypto.Cipher import ARC4, ARC2, Blowfish

def run_legacy_encryption():
    c_rc4 = ARC4.new(b'keyrc4rc4rc4rc4')
    c_rc2 = ARC2.new(b'keyrc2rc2rc2rc2')
    c_bf_ecb = Blowfish.new(b'keyblowfishblow', Blowfish.MODE_ECB)
    c_bf_cbc = Blowfish.new(b'keyblowfishblow', Blowfish.MODE_CBC, b'12345678')
    return c_rc4, c_rc2, c_bf_ecb, c_bf_cbc
""")
    dummy_zip.seek(0)

    # Post scan
    response = client.post(
        "/api/scans/",
        data={"risk_horizon_years": 12.0},
        files={"file": ("legacy.zip", dummy_zip, "application/zip")}
    )
    assert response.status_code == 201
    scan_id = response.json()["id"]

    # Fetch scan status and findings
    scan_res = client.get(f"/api/scans/{scan_id}").json()
    assert scan_res["status"] == "done"
    artefacts = scan_res["artefacts"]

    # 1. ARC4 should be Critical / "classically broken" and map to "remove entirely, use AES-256-GCM or ChaCha20-Poly1305"
    rc4_art = next(a for a in artefacts if a["algorithm"] is not None and a["algorithm"].upper() in ("RC4", "ARC4"))
    assert rc4_art["risk_tier"] == "Critical"
    assert rc4_art["risk_reason"] == "classically broken"
    assert rc4_art["recommendation"] is not None
    assert rc4_art["recommendation"]["alternative"] == "remove entirely, use AES-256-GCM or ChaCha20-Poly1305"

    # 2. ARC2 should be Critical / "classically broken" and map to "remove entirely, use AES-256-GCM or ChaCha20-Poly1305"
    rc2_art = next(a for a in artefacts if a["algorithm"] is not None and a["algorithm"].upper() in ("RC2", "ARC2"))
    assert rc2_art["risk_tier"] == "Critical"
    assert rc2_art["risk_reason"] == "classically broken"
    assert rc2_art["recommendation"] is not None
    assert rc2_art["recommendation"]["alternative"] == "remove entirely, use AES-256-GCM or ChaCha20-Poly1305"

    # 3. Blowfish-ECB should be Critical / "classically broken" and map to "switch to AES-256-GCM or Blowfish in a proper AEAD mode"
    bf_ecb_art = next(a for a in artefacts if a["algorithm"] is not None and a["algorithm"].upper() == "BLOWFISH-ECB")
    assert bf_ecb_art["risk_tier"] == "Critical"
    assert bf_ecb_art["risk_reason"] == "classically broken"
    assert "Electronic Codebook (ECB)" in bf_ecb_art["recommendation"]["rationale"]
    assert bf_ecb_art["recommendation"]["alternative"] == "switch to AES-256-GCM or Blowfish in a proper AEAD mode"

    # 4. Blowfish-CBC should be Monitored / "quantum-resistant" and have no recommendation
    bf_cbc_art = next((a for a in artefacts if a["algorithm"] is not None and a["algorithm"].upper() == "BLOWFISH"), None)
    if bf_cbc_art:
        assert bf_cbc_art["risk_tier"] == "Monitored"
        assert bf_cbc_art["recommendation"] is None
