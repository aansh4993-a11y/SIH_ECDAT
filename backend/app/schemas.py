from pydantic import BaseModel, ConfigDict
from typing import Optional, List
from datetime import datetime

class Recommendation(BaseModel):
    alternative: Optional[str] = None
    rationale: Optional[str] = None


class ArtefactBase(BaseModel):
    type: str
    algorithm: Optional[str] = None
    key_size: Optional[int] = None
    file_path: str
    line_number: int
    data_lifetime_years: Optional[float] = None
    migration_time_estimate_years: Optional[float] = None
    criticality: Optional[str] = None  # Low / Medium / High
    risk_tier: Optional[str] = None    # Critical / Elevated / Monitored
    quantum_vulnerable: bool = False
    classically_broken: bool = False
    risk_reason: Optional[str] = None


class ArtefactCreate(ArtefactBase):
    recommendation: Optional[Recommendation] = None


class Artefact(ArtefactBase):
    id: int
    scan_id: int
    recommendation: Optional[Recommendation] = None
    mosca_math: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class ScanBase(BaseModel):
    target: str
    status: str
    risk_horizon_years: float = 12.0


class ScanCreate(ScanBase):
    pass


class Scan(ScanBase):
    id: int
    created_at: datetime
    artefacts: List[Artefact] = []

    model_config = ConfigDict(from_attributes=True)


class ArtefactUpdate(BaseModel):
    criticality: Optional[str] = None
    data_lifetime_years: Optional[float] = None
