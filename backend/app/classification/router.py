from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app import models, schemas
from app.risk.scoring import calculate_risk
from app.recommendation.engine import get_recommendation

# Configure route prefix for Artefacts
router = APIRouter(prefix="/artefacts", tags=["artefacts"])

@router.patch("/{artefact_id}", response_model=schemas.Artefact)
async def update_artefact(
    artefact_id: int,
    payload: schemas.ArtefactUpdate,
    db: Session = Depends(get_db)
):
    """
    PATCH /api/artefacts/{artefact_id}
    FR-8: Expose as editable fields so a user can override lifetime/criticality manually in the UI later.
    """
    db_art = db.query(models.Artefact).filter(models.Artefact.id == artefact_id).first()
    if not db_art:
        raise HTTPException(status_code=404, detail="Artefact not found")

    if payload.criticality is not None:
        if payload.criticality not in ("Low", "Medium", "High"):
            raise HTTPException(status_code=400, detail="criticality must be one of: Low, Medium, High")
        db_art.criticality = payload.criticality

    if payload.data_lifetime_years is not None:
        if payload.data_lifetime_years < 0:
            raise HTTPException(status_code=400, detail="data_lifetime_years must be non-negative")
        db_art.data_lifetime_years = payload.data_lifetime_years

    # Dynamically recalculate Mosca math, risk tier, and risk reason on override
    z_horizon = db_art.scan.risk_horizon_years if db_art.scan else 12.0
    x_lifetime = db_art.data_lifetime_years if db_art.data_lifetime_years is not None else 0.0
    y_migration = db_art.migration_time_estimate_years if db_art.migration_time_estimate_years is not None else 1.0

    risk_tier, risk_reason = calculate_risk(
        classically_broken=db_art.classically_broken,
        quantum_vulnerable=db_art.quantum_vulnerable,
        x_lifetime=x_lifetime,
        y_migration=y_migration,
        z_horizon=z_horizon
    )
    db_art.risk_tier = risk_tier
    db_art.risk_reason = risk_reason

    # Re-evaluate recommendations
    raw_match = str(db_art.key_size) if db_art.type == "key_size" else db_art.algorithm
    rec = get_recommendation(db_art.type, raw_match or "", risk_tier)
    if rec:
        db_art.recommendation_alternative = rec["alternative"]
        db_art.recommendation_rationale = rec["rationale"]
    else:
        db_art.recommendation_alternative = None
        db_art.recommendation_rationale = None

    db.commit()
    db.refresh(db_art)
    return db_art
