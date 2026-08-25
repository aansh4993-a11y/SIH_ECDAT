from typing import Optional, Dict
from app.classification.algorithm_catalog import ALGORITHM_CATALOG

def get_recommendation(artefact_type: str, raw_match: str, risk_tier: str) -> Optional[Dict[str, str]]:
    """
    FR-13 & FR-14: For Critical/Elevated findings, return PQC recommendations.
    """
    if risk_tier not in ("Critical", "Elevated"):
        return None

    norm_match = raw_match.strip().lower()
    if norm_match == "arc4":
        norm_match = "rc4"
    elif norm_match == "arc2":
        norm_match = "rc2"
    
    # 1. Handle algorithm recommendations
    if artefact_type == "algorithm":
        cat_info = ALGORITHM_CATALOG.get(norm_match)
        if cat_info and cat_info["quantum_vulnerable"]:
            return {
                "alternative": cat_info["default_alternative"],
                "rationale": cat_info["rationale"]
            }
            
    # 2. Handle key_size recommendations (typically asymmetric keys like RSA/DH/ECDH)
    elif artefact_type == "key_size":
        return {
            "alternative": "Hybrid X25519 + ML-KEM (Kyber) or ML-DSA (Dilithium)",
            "rationale": "Asymmetric key generation with vulnerable key sizes is breakable by Shor's algorithm; migrate to Hybrid key exchange or NIST PQC standards."
        }
        
    # 3. Fallback for vulnerable libraries
    elif artefact_type == "library":
        return {
            "alternative": "Standard crypto library configured with PQC / Hybrid parameters",
            "rationale": "This cryptographic library may configure quantum-vulnerable parameters by default; audit usages and enforce PQC alternatives."
        }
        
    return None
