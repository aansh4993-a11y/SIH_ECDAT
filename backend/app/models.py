from sqlalchemy import Column, Integer, String, Boolean, Float, DateTime, ForeignKey, func
from sqlalchemy.orm import relationship
from app.database import Base

class Scan(Base):
    __tablename__ = "scans"

    id = Column(Integer, primary_key=True, autoincrement=True)
    target = Column(String, nullable=False)
    status = Column(String, nullable=False)  # e.g., queued, scanning, classifying, done
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    risk_horizon_years = Column(Float, nullable=False, default=12.0)

    # Relationship to Artefacts (one-to-many)
    # Cascade ensures that deleting a scan automatically deletes its associated artefacts.
    artefacts = relationship("Artefact", back_populates="scan", cascade="all, delete-orphan")


class Artefact(Base):
    __tablename__ = "artefacts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    scan_id = Column(Integer, ForeignKey("scans.id", ondelete="CASCADE"), nullable=False)
    type = Column(String, nullable=False)  # e.g., algorithm, key, certificate, protocol, library
    algorithm = Column(String, nullable=True)
    key_size = Column(Integer, nullable=True)
    file_path = Column(String, nullable=False)
    line_number = Column(Integer, nullable=False)
    
    # X in Mosca's inequality
    data_lifetime_years = Column(Float, nullable=True)
    # Y in Mosca's inequality
    migration_time_estimate_years = Column(Float, nullable=True, default=1.0)
    
    criticality = Column(String, nullable=True)  # Low / Medium / High
    risk_tier = Column(String, nullable=True)    # Critical / Elevated / Monitored
    quantum_vulnerable = Column(Boolean, nullable=False, default=False)
    classically_broken = Column(Boolean, nullable=False, default=False)
    risk_reason = Column(String, nullable=True)
    
    # Flattened representation of recommendation { alternative, rationale }
    recommendation_alternative = Column(String, nullable=True)
    recommendation_rationale = Column(String, nullable=True)

    scan = relationship("Scan", back_populates="artefacts")

    @property
    def recommendation(self):
        if self.recommendation_alternative or self.recommendation_rationale:
            return {
                "alternative": self.recommendation_alternative,
                "rationale": self.recommendation_rationale
            }
        return None

    @recommendation.setter
    def recommendation(self, value):
        if value:
            # Handle both dictionary and Pydantic object
            if hasattr(value, "alternative") or hasattr(value, "rationale"):
                self.recommendation_alternative = getattr(value, "alternative", None)
                self.recommendation_rationale = getattr(value, "rationale", None)
            else:
                self.recommendation_alternative = value.get("alternative")
                self.recommendation_rationale = value.get("rationale")
        else:
            self.recommendation_alternative = None
            self.recommendation_rationale = None

    @property
    def mosca_math(self) -> str:
        z = self.scan.risk_horizon_years if self.scan else 12.0
        x = self.data_lifetime_years if self.data_lifetime_years is not None else 0.0
        y = self.migration_time_estimate_years if self.migration_time_estimate_years is not None else 1.0
        return f"X ({x}) + Y ({y}) vs Z ({z})"
