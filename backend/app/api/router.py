from fastapi import APIRouter

router = APIRouter(prefix="/reports", tags=["reports"])

@router.get("/dashboard")
async def get_dashboard_summary():
    """
    FR-15: Dashboard view: total artefacts found, risk breakdown (counts per tier), filterable/sortable table.
    """
    return {
        "total_artefacts": 1,
        "risk_breakdown": {
            "Critical": 1,
            "Elevated": 0,
            "Monitored": 0
        },
        "artefacts": [
            {
                "id": "art_001",
                "type": "algorithm",
                "algorithm": "MD5",
                "key_size": None,
                "file_path": "app/auth.py",
                "line_number": 42,
                "risk_tier": "Critical"
            }
        ]
    }

@router.get("/artefact/{artefact_id}")
async def get_artefact_detail(artefact_id: str):
    """
    FR-16: Detail view per artefact: location, classification, risk math shown, recommendation.
    """
    return {
        "id": artefact_id,
        "type": "algorithm",
        "algorithm": "MD5",
        "file_path": "app/auth.py",
        "line_number": 42,
        "data_lifetime_years": 5,
        "migration_time_estimate_years": 6,
        "criticality": "High",
        "risk_tier": "Critical",
        "quantum_vulnerable": True,
        "mosca_math": "X (5) + Y (6) > Z (10)",
        "recommendation": {
            "alternative": "SHA-256",
            "rationale": "MD5 is cryptographically broken and vulnerable to collision attacks; upgrade to SHA-256 for secure hashing."
        }
    }

@router.get("/cbom")
async def export_cbom():
    """
    FR-17: Export full findings as a CBOM-style JSON report.
    """
    return {
        "bomFormat": "CBOM",
        "specVersion": "1.0",
        "components": [
            {
                "type": "cryptographic-asset",
                "name": "MD5",
                "implementation": "source-code",
                "location": {
                    "file": "app/auth.py",
                    "line": 42
                }
            }
        ]
    }

@router.get("/summary")
async def get_non_technical_summary():
    """
    FR-18: Summary view suitable for a non-technical stakeholder (plain-language, no jargon).
    """
    return {
        "status": "Needs Attention",
        "explanation": "We scanned your application and found 1 cryptographic asset that is outdated and vulnerable to quantum computers. We recommend updating it to SHA-256."
    }
