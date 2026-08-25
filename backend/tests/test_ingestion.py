import os
# Configure the DATABASE_URL environment variable BEFORE importing app modules
# to force the database engine to use the local test SQLite database.
TEST_DB_PATH = "test_ingestion.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH}"

import io
import zipfile
import pytest
from unittest.mock import patch
from fastapi.testclient import TestClient

from app.database import Base, engine, SessionLocal
from app.main import app


@pytest.fixture(name="db_session")
def fixture_db_session():
    # Create the tables in the test SQLite database
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)
        # Clean up the test database file
        if os.path.exists(TEST_DB_PATH):
            try:
                os.remove(TEST_DB_PATH)
            except Exception:
                pass


@pytest.fixture(name="client")
def fixture_client(db_session):
    with TestClient(app) as c:
        yield c


def test_create_scan_validation_errors(client):
    # Case 1: Neither parameter provided
    response = client.post("/api/scans/")
    assert response.status_code == 400
    assert "Provide either" in response.json()["detail"]

    # Case 2: Both parameters provided
    dummy_zip = io.BytesIO()
    with zipfile.ZipFile(dummy_zip, "w") as z:
        z.writestr("test.txt", "dummy content")
    dummy_zip.seek(0)

    response = client.post(
        "/api/scans/",
        data={"repo_url": "https://github.com/test/repo.git"},
        files={"file": ("test.zip", dummy_zip, "application/zip")}
    )
    assert response.status_code == 400
    assert "both" in response.json()["detail"]

    # Case 3: Unsupported file type (non-ZIP)
    response = client.post(
        "/api/scans/",
        files={"file": ("test.txt", io.BytesIO(b"raw text"), "text/plain")}
    )
    assert response.status_code == 400
    assert "Unsupported file type" in response.json()["detail"]


@patch("git.Repo.clone_from")
def test_create_scan_git_success(mock_clone, client, db_session):
    # Mock Git clone to operate offline instantly
    mock_clone.return_value = None

    response = client.post(
        "/api/scans/",
        data={"repo_url": "https://github.com/dummy/repo.git"}
    )
    assert response.status_code == 201
    data = response.json()
    assert data["target"] == "https://github.com/dummy/repo.git"
    assert data["status"] == "queued"
    
    scan_id = data["id"]
    
    # In TestClient, background tasks run synchronously.
    # Therefore, the status should have transitioned through queued -> scanning -> classifying -> done.
    status_response = client.get(f"/api/scans/{scan_id}")
    assert status_response.status_code == 200
    assert status_response.json()["status"] == "done"


def test_create_scan_zip_success(client, db_session):
    # Create in-memory zip payload
    dummy_zip = io.BytesIO()
    with zipfile.ZipFile(dummy_zip, "w") as z:
        z.writestr("code.py", "print('hello')")
    dummy_zip.seek(0)

    response = client.post(
        "/api/scans/",
        files={"file": ("code.zip", dummy_zip, "application/zip")}
    )
    assert response.status_code == 201
    data = response.json()
    assert "uploaded_file: code.zip" in data["target"]
    assert data["status"] == "queued"
    
    scan_id = data["id"]
    status_response = client.get(f"/api/scans/{scan_id}")
    assert status_response.status_code == 200
    assert status_response.json()["status"] == "done"


def test_get_scan_not_found(client, db_session):
    response = client.get("/api/scans/99999")
    assert response.status_code == 404
