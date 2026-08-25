import os
import shutil
import tempfile
import time
import git
import zipfile
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, UploadFile, File, Form
from sqlalchemy.orm import Session

from app.database import get_db, SessionLocal
from app import models, schemas
from app.detection.scanner import detect_cryptography
from app.classification.classifier import classify_artefact
from app.risk.scoring import calculate_risk
from app.recommendation.engine import get_recommendation

# Configure route prefix for Scans
router = APIRouter(prefix="/scans", tags=["scans"])


def process_scan(scan_id: int, temp_dir: str, repo_url: Optional[str] = None, zip_path: Optional[str] = None):
    """
    Background worker simulating scanning progress.
    Triggers: queued -> scanning -> classifying -> done.
    """
    db = SessionLocal()
    try:
        # Update Scan status to scanning
        scan = db.query(models.Scan).filter(models.Scan.id == scan_id).first()
        if not scan:
            return
        
        scan.status = "scanning"
        db.commit()

        # Step 2: Perform cloning or zip extraction
        if repo_url:
            # FR-1: Shallow clone Git repository
            git.Repo.clone_from(repo_url, temp_dir, depth=1)
        elif zip_path:
            # FR-2: Extract source code ZIP package
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                zip_ref.extractall(temp_dir)
            # Remove temp zip payload
            os.remove(zip_path)
        else:
            # FR-3 (stretch): Container image pulling
            # TODO: Implement container pulling / layer extraction
            pass

        # FR-5 & FR-7: Run scanner on the temporary working directory
        findings = detect_cryptography(temp_dir)

        # Save findings as database artefacts linked to scan
        for f in findings:
            alg = None
            ks = None
            if f["type"] == "algorithm":
                alg = f["raw_match"]
            elif f["type"] == "key_size":
                ks = int(f["raw_match"])
            elif f["type"] == "library":
                alg = f["raw_match"]

            # FR-8 & FR-9: Classify finding using algorithm catalog and rules
            classification = classify_artefact(f["type"], f["raw_match"], f["file_path"])

            # FR-10 & FR-11: Risk Scoring using Mosca's inequality
            x_lifetime = classification["data_lifetime_years"]
            y_migration = 1.0  # default migration estimate
            z_horizon = scan.risk_horizon_years

            risk_tier, risk_reason = calculate_risk(
                classically_broken=classification["classically_broken"],
                quantum_vulnerable=classification["quantum_vulnerable"],
                x_lifetime=x_lifetime,
                y_migration=y_migration,
                z_horizon=z_horizon
            )

            # FR-13 & FR-14: Recommendation mapping for Critical/Elevated findings
            rec = get_recommendation(f["type"], f["raw_match"], risk_tier)
            rec_alt = rec["alternative"] if rec else None
            rec_rat = rec["rationale"] if rec else None

            db_art = models.Artefact(
                scan_id=scan_id,
                type=f["type"],
                algorithm=alg,
                key_size=ks,
                file_path=f["file_path"],
                line_number=f["line_number"],
                quantum_vulnerable=classification["quantum_vulnerable"],
                classically_broken=classification["classically_broken"],
                data_lifetime_years=x_lifetime,
                migration_time_estimate_years=y_migration,
                criticality=classification["criticality"],
                risk_tier=risk_tier,
                risk_reason=risk_reason,
                recommendation_alternative=rec_alt,
                recommendation_rationale=rec_rat
            )
            db.add(db_art)
        db.commit()

        # Transition status to classifying
        scan.status = "classifying"
        db.commit()

        # Simulate classification process delay
        time.sleep(1)

        # Transition status to done
        scan.status = "done"
        db.commit()

    except Exception as e:
        print(f"Error processing scan {scan_id}: {e}")
        scan = db.query(models.Scan).filter(models.Scan.id == scan_id).first()
        if scan:
            scan.status = "failed"
            db.commit()
    finally:
        db.close()
        # Ensure temporary directory is cleaned up to prevent leaking disk space
        shutil.rmtree(temp_dir, ignore_errors=True)


@router.post("/", response_model=schemas.Scan, status_code=201)
async def create_scan(
    background_tasks: BackgroundTasks,
    repo_url: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None),
    risk_horizon_years: Optional[float] = Form(None),
    db: Session = Depends(get_db)
):
    """
    POST /api/scans
    Accepts either a Git repository URL or a direct ZIP upload of source code.
    Initiates asynchronous scanning process.
    """
    if repo_url and file:
        raise HTTPException(
            status_code=400,
            detail="Provide either a Git repository URL (repo_url) or a ZIP file upload (file), but not both."
        )
    if not repo_url and not file:
        raise HTTPException(
            status_code=400,
            detail="Provide either a Git repository URL (repo_url) or a ZIP file upload (file)."
        )

    if file and not file.filename.lower().endswith(".zip"):
        raise HTTPException(
            status_code=400,
            detail="Unsupported file type. Only ZIP archives (.zip) are supported."
        )

    # Determine target representation
    if repo_url:
        target = repo_url
    else:
        target = f"uploaded_file: {file.filename}"

    # Determine risk horizon (Z) fallback: Form input -> Environment variable -> default 12.0
    env_horizon = os.getenv("RISK_HORIZON_YEARS")
    default_horizon = float(env_horizon) if env_horizon else 12.0
    horizon = risk_horizon_years if risk_horizon_years is not None else default_horizon

    # FR-4: Create Scan row in queued status with configured risk horizon
    scan = models.Scan(target=target, status="queued", risk_horizon_years=horizon)
    db.add(scan)
    db.commit()
    db.refresh(scan)

    # Setup temp working directory
    temp_dir = tempfile.mkdtemp()
    
    zip_path = None
    if file:
        zip_path = os.path.join(temp_dir, "upload.zip")
        with open(zip_path, "wb") as f:
            shutil.copyfileobj(file.file, f)

    # Kick off background scanning
    background_tasks.add_task(
        process_scan,
        scan.id,
        temp_dir,
        repo_url=repo_url,
        zip_path=zip_path
    )

    return scan


@router.get("/{scan_id}", response_model=schemas.Scan)
async def get_scan(scan_id: int, db: Session = Depends(get_db)):
    """
    GET /api/scans/{scan_id}
    Retrieves status and details of a specific scan.
    """
    scan = db.query(models.Scan).filter(models.Scan.id == scan_id).first()
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")
    return scan


@router.get("/{scan_id}/export")
async def export_scan_cbom(scan_id: int, db: Session = Depends(get_db)):
    """
    GET /api/scans/{scan_id}/export
    FR-17: Export scan findings as a CBOM-style JSON report.
    """
    scan = db.query(models.Scan).filter(models.Scan.id == scan_id).first()
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")

    components = []
    for art in scan.artefacts:
        comp = {
            "type": "cryptographic-asset",
            "name": art.algorithm or art.type,
            "implementation": "source-code",
            "location": {
                "file": art.file_path,
                "line": art.line_number
            },
            "properties": {
                "risk_tier": art.risk_tier,
                "quantum_vulnerable": art.quantum_vulnerable,
                "criticality": art.criticality,
                "data_lifetime_years": art.data_lifetime_years,
                "migration_time_estimate_years": art.migration_time_estimate_years
            }
        }
        if art.recommendation_alternative:
            comp["recommendation"] = {
                "alternative": art.recommendation_alternative,
                "rationale": art.recommendation_rationale
            }
        components.append(comp)

    return {
        "bomFormat": "CBOM",
        "specVersion": "1.0",
        "scan_target": scan.target,
        "risk_horizon_years": scan.risk_horizon_years,
        "components": components
    }
