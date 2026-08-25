# run_demo_scan.py
# Standalone CLI script to run the full ECDAT scanning, classification, risk scoring,
# and recommendation pipeline against the seeded demo repository fixture.

import os
import sys

# Ensure backend directory is in system path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

# Set environment variable to force in-memory SQLite database
os.environ["DATABASE_URL"] = "sqlite:///:memory:"

from app.database import Base, engine, SessionLocal
from app.models import Scan, Artefact
from app.detection.scanner import detect_cryptography
from app.classification.classifier import classify_artefact
from app.risk.scoring import calculate_risk_tier
from app.recommendation.engine import get_recommendation

FIXTURE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "tests", "fixtures", "demo_repo"))

def run_scan():
    print("=" * 115)
    print("                    ECDAT — ENTERPRISE CRYPTOGRAPHIC DISCOVERY & ANALYSIS PIPELINE                    ")
    print("=" * 115)
    print(f"Scanning target directory: {FIXTURE_DIR}")
    
    # 1. Initialize DB tables
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    
    # Configure Q-day risk horizon (Z) to 3.0 years for the demo
    risk_horizon_z = 3.0
    print(f"Setting Q-Day Risk Horizon Z = {risk_horizon_z} years (env/scan parameter)\n")

    try:
        # 2. Create Scan row
        scan = Scan(target=FIXTURE_DIR, status="scanning", risk_horizon_years=risk_horizon_z)
        db.add(scan)
        db.commit()
        db.refresh(scan)

        # 3. Run Detection Module
        findings = detect_cryptography(FIXTURE_DIR)
        print(f"Detected {len(findings)} cryptographic elements in codebase.")
        
        # Transition status
        scan.status = "classifying"
        db.commit()

        # 4. Save and process each finding with classification, overrides, risk, and recommendations
        db_artefacts = []
        for f in findings:
            alg = None
            ks = None
            if f["type"] == "algorithm":
                alg = f["raw_match"]
            elif f["type"] == "key_size":
                ks = int(f["raw_match"])
            elif f["type"] == "library":
                alg = f["raw_match"]

            # Run classifier defaults
            classification = classify_artefact(f["type"], f["raw_match"], f["file_path"])
            
            x_lifetime = classification["data_lifetime_years"]
            y_migration = 1.0  # default migration estimate

            # Apply specific simulation overrides to show Q-day risk variation
            if "signing_authority.py" in f["file_path"]:
                # Long-lived root signature keys
                x_lifetime = 15.0
            elif "session_manager.py" in f["file_path"]:
                # Short-lived session keys
                x_lifetime = 0.1

            # Run Mosca Risk Scoring
            risk_tier = calculate_risk_tier(
                quantum_vulnerable=classification["quantum_vulnerable"],
                x_lifetime=x_lifetime,
                y_migration=y_migration,
                z_horizon=risk_horizon_z
            )

            # Get PQC Recommendations
            rec = get_recommendation(f["type"], f["raw_match"], risk_tier)
            rec_alt = rec["alternative"] if rec else "N/A (Monitored)"
            rec_rat = rec["rationale"] if rec else "No immediate migration required."

            db_art = Artefact(
                scan_id=scan.id,
                type=f["type"],
                algorithm=alg,
                key_size=ks,
                file_path=f["file_path"],
                line_number=f["line_number"],
                quantum_vulnerable=classification["quantum_vulnerable"],
                data_lifetime_years=x_lifetime,
                migration_time_estimate_years=y_migration,
                criticality=classification["criticality"],
                risk_tier=risk_tier,
                recommendation_alternative=rec_alt if rec else None,
                recommendation_rationale=rec_rat if rec else None
            )
            db.add(db_art)
            db_artefacts.append(db_art)

        scan.status = "done"
        db.commit()

        # 5. Output Summary Table
        print("\n" + "-" * 115)
        print(f"{'FILE : LINE':<35} | {'TYPE':<8} | {'MATCH':<10} | {'MOSCA MATH':<20} | {'RISK':<9} | {'PQC RECOMMENDATION'}")
        print("-" * 115)

        for art in db_artefacts:
            location = f"{art.file_path}:{art.line_number}"
            match_val = f"{art.key_size} bits" if art.type == "key_size" else (art.algorithm or "N/A")
            rec_str = art.recommendation_alternative if art.recommendation_alternative else "N/A (Monitored)"
            
            # Pad outputs for table alignment
            print(f"{location:<35} | {art.type:<8} | {match_val:<10} | {art.mosca_math:<20} | {art.risk_tier:<9} | {rec_str}")

        print("-" * 115)

        # Print Executive Plain-Language Summary (NFR-2 / FR-18)
        crit_count = sum(1 for a in db_artefacts if a.risk_tier == "Critical")
        elev_count = sum(1 for a in db_artefacts if a.risk_tier == "Elevated")
        mon_count = sum(1 for a in db_artefacts if a.risk_tier == "Monitored")
        
        print("\nEXECUTIVE SUMMARY REPORT:")
        print(f"Total Cryptographic Assets: {len(db_artefacts)}")
        print(f"  [-] Critical Risk (Urgent Action): {crit_count}")
        print(f"  [-] Elevated Risk (Schedule Action): {elev_count}")
        print(f"  [-] Monitored (Symmetric / Safe): {mon_count}")
        
        if crit_count > 0:
            print("\nWARNING: Your codebase contains cryptographic assets that are highly vulnerable to future quantum computers.")
            print("Action item: Upgrade MD5/SHA-1 and 1024-bit asymmetric signing keys to NIST-standardized PQC (SHA-256, ML-DSA).")
        else:
            print("\nSTATUS SECURE: All found assets are quantum-resistant or lie within safe time boundaries.")

    except Exception as e:
        print(f"\nScan Execution Error: {e}")
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)
        print("=" * 115)

if __name__ == "__main__":
    run_scan()
