# classifier.py
# FR-8: Tag every artefact with Category, X (lifetime), and Business Criticality.

from typing import Dict, Any
from app.classification.algorithm_catalog import ALGORITHM_CATALOG, DEFAULT_LIFETIMES, CRITICALITY_RULES

def classify_artefact(artefact_type: str, raw_match: str, file_path: str) -> Dict[str, Any]:
    """
    Looks up the cryptographic discovery in the static catalog
    and infers default metadata (lifetime, criticality) based on rules.
    """
    category = "symmetric"
    classically_broken = False
    quantum_vulnerable = False
    recommendation_alternative = None

    if artefact_type == "key_size":
        category = "asymmetric"
        try:
            val = int(raw_match)
            # Keys size <= 1024 bits are classically/quantum vulnerable
            if val <= 1024:
                quantum_vulnerable = True
        except ValueError:
            pass
    elif artefact_type == "library":
        category = "library"
        quantum_vulnerable = False
    elif artefact_type == "algorithm":
        norm_match = raw_match.strip().lower()
        if norm_match == "arc4":
            norm_match = "rc4"
        elif norm_match == "arc2":
            norm_match = "rc2"
        cat_info = ALGORITHM_CATALOG.get(norm_match)
        if cat_info:
            category = cat_info["category"]
            classically_broken = cat_info.get("classically_broken", False)
            quantum_vulnerable = cat_info["quantum_vulnerable"]
            recommendation_alternative = cat_info["default_alternative"]

    # Retrieve default lifetime (X)
    data_lifetime_years = DEFAULT_LIFETIMES.get(category, 5.0)

    # Determine business criticality based on file path matches
    criticality = "Medium"
    for rule in CRITICALITY_RULES:
        # Match empty pattern as a fallback (always matches)
        if rule["pattern"] == "" or rule["pattern"] in file_path:
            criticality = rule["criticality"]
            break

    return {
        "category": category,
        "classically_broken": classically_broken,
        "quantum_vulnerable": quantum_vulnerable,
        "data_lifetime_years": data_lifetime_years,
        "criticality": criticality,
        "recommendation_alternative": recommendation_alternative
    }
