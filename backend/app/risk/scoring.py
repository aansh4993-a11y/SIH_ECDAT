# scoring.py
# FR-10 & FR-11 & FR-12: Mosca risk calculator

def calculate_risk(
    classically_broken: bool,
    quantum_vulnerable: bool,
    x_lifetime: float,
    y_migration: float,
    z_horizon: float
) -> tuple[str, str]:
    """
    Computes both the risk tier and the risk reason.
    
    1. If classically_broken is True -> Critical immediately, with reason "classically broken".
    2. If quantum_vulnerable is False -> Monitored, with reason "quantum-resistant".
    3. If quantum_vulnerable is True, compares X + Y vs Z:
       - X + Y >= Z       -> "Critical", "quantum-vulnerable, X+Y exceeds Z"
       - X + Y >= Z * 0.6 -> "Elevated", "quantum-vulnerable, X+Y is within 60% of Z"
       - Else             -> "Monitored", "quantum-vulnerable but timeline is safe"
    """
    if classically_broken:
        return "Critical", "classically broken"

    if not quantum_vulnerable:
        return "Monitored", "quantum-resistant"

    timeline = x_lifetime + y_migration
    if timeline >= z_horizon:
        return "Critical", "quantum-vulnerable, X+Y exceeds Z"
    elif timeline >= z_horizon * 0.6:
        return "Elevated", "quantum-vulnerable, X+Y is within 60% of Z"
    else:
        return "Monitored", "quantum-vulnerable but timeline is safe"


def calculate_risk_tier(quantum_vulnerable: bool, x_lifetime: float, y_migration: float, z_horizon: float) -> str:
    """
    Backward-compatible wrapper for test suite validation.
    """
    tier, _ = calculate_risk(
        classically_broken=False,
        quantum_vulnerable=quantum_vulnerable,
        x_lifetime=x_lifetime,
        y_migration=y_migration,
        z_horizon=z_horizon
    )
    return tier
