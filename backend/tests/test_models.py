import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database import Base
from app.models import Scan, Artefact

# Configure an in-memory SQLite database for testing
DATABASE_URL = "sqlite:///:memory:"

@pytest.fixture(name="db_session")
def fixture_db_session():
    # Setup test database
    engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    
    # Create tables
    Base.metadata.create_all(bind=engine)
    
    # Provide session
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        # Teardown tables
        Base.metadata.drop_all(bind=engine)


def test_scan_artefact_relationship(db_session):
    # 1. Create a Scan
    scan = Scan(
        target="https://github.com/example/secure-app.git",
        status="scanning"
    )
    db_session.add(scan)
    db_session.commit()
    db_session.refresh(scan)

    # 2. Create two associated Artefacts
    artefact_1 = Artefact(
        scan_id=scan.id,
        type="algorithm",
        algorithm="MD5",
        key_size=None,
        file_path="app/auth.py",
        line_number=42,
        data_lifetime_years=5.0,
        migration_time_estimate_years=6.0,
        criticality="High",
        risk_tier="Critical",
        quantum_vulnerable=True,
    )
    # Test setting recommendation property directly
    artefact_1.recommendation = {
        "alternative": "SHA-256",
        "rationale": "MD5 is broken; use SHA-256 instead."
    }

    artefact_2 = Artefact(
        scan_id=scan.id,
        type="algorithm",
        algorithm="RSA",
        key_size=1024,
        file_path="app/crypto.py",
        line_number=88,
        data_lifetime_years=10.0,
        migration_time_estimate_years=5.0,
        criticality="Medium",
        risk_tier="Elevated",
        quantum_vulnerable=True,
    )
    artefact_2.recommendation = {
        "alternative": "CRYSTALS-Kyber (ML-KEM)",
        "rationale": "RSA-1024 is vulnerable to Shor's algorithm; migrate to PQC alternative."
    }

    db_session.add_all([artefact_1, artefact_2])
    db_session.commit()

    # 3. Query the Scan back and assert relationship round-trips correctly
    retrieved_scan = db_session.query(Scan).filter(Scan.id == scan.id).first()
    
    assert retrieved_scan is not None
    assert retrieved_scan.target == "https://github.com/example/secure-app.git"
    assert retrieved_scan.status == "scanning"
    assert len(retrieved_scan.artefacts) == 2

    # Verify first artefact details
    art1 = next(a for a in retrieved_scan.artefacts if a.algorithm == "MD5")
    assert art1.type == "algorithm"
    assert art1.file_path == "app/auth.py"
    assert art1.line_number == 42
    assert art1.criticality == "High"
    assert art1.risk_tier == "Critical"
    assert art1.quantum_vulnerable is True
    assert art1.recommendation == {
        "alternative": "SHA-256",
        "rationale": "MD5 is broken; use SHA-256 instead."
    }

    # Verify second artefact details
    art2 = next(a for a in retrieved_scan.artefacts if a.algorithm == "RSA")
    assert art2.key_size == 1024
    assert art2.criticality == "Medium"
    assert art2.risk_tier == "Elevated"
    assert art2.quantum_vulnerable is True
    assert art2.recommendation == {
        "alternative": "CRYSTALS-Kyber (ML-KEM)",
        "rationale": "RSA-1024 is vulnerable to Shor's algorithm; migrate to PQC alternative."
    }

    # 4. Verify cascade delete behavior
    db_session.delete(retrieved_scan)
    db_session.commit()

    # Querying artefacts should yield empty results
    remaining_artefacts = db_session.query(Artefact).filter(Artefact.scan_id == scan.id).all()
    assert len(remaining_artefacts) == 0
