# algorithm_catalog.py
# FR-9: Maintain a lookup catalog of known-weak vs. quantum-vulnerable vs. PQC algorithms.

ALGORITHM_CATALOG = {
    "md5": {
        "classically_broken": True,
        "quantum_vulnerable": True,
        "category": "hash",
        "default_alternative": "SHA-256 or SHA-3",
        "rationale": "MD5 is cryptographically broken and vulnerable to collision attacks; upgrade to SHA-256 or SHA-3."
    },
    "sha1": {
        "classically_broken": True,
        "quantum_vulnerable": True,
        "category": "hash",
        "default_alternative": "SHA-256 or SHA-3",
        "rationale": "SHA-1 is cryptographically weak and vulnerable to collision attacks; upgrade to SHA-256 or SHA-3."
    },
    "sha-1": {
        "classically_broken": True,
        "quantum_vulnerable": True,
        "category": "hash",
        "default_alternative": "SHA-256 or SHA-3",
        "rationale": "SHA-1 is cryptographically weak and vulnerable to collision attacks; upgrade to SHA-256 or SHA-3."
    },
    "des": {
        "classically_broken": True,
        "quantum_vulnerable": True,
        "category": "symmetric",
        "default_alternative": "AES-256",
        "rationale": "DES uses a short 56-bit key size vulnerable to brute-force attacks; upgrade to AES-256."
    },
    "rc4": {
        "classically_broken": True,
        "quantum_vulnerable": True,
        "category": "symmetric",
        "default_alternative": "AES-256",
        "rationale": "RC4 is a broken stream cipher with known statistical biases; upgrade to AES-256."
    },
    "rsa": {
        "classically_broken": False,
        "quantum_vulnerable": True,
        "category": "asymmetric",
        "default_alternative": "Hybrid X25519 + ML-KEM (Kyber) or ML-DSA (Dilithium)",
        "rationale": "RSA is breakable by Shor's algorithm on a sufficiently large quantum computer; Kyber is NIST's selected lattice-based replacement."
    },
    "ecdsa": {
        "classically_broken": False,
        "quantum_vulnerable": True,
        "category": "asymmetric",
        "default_alternative": "ML-DSA (Dilithium)",
        "rationale": "ECDSA signatures are breakable by Shor's algorithm; migrate to ML-DSA (Dilithium) which is NIST's primary standard for signatures."
    },
    "ecc": {
        "classically_broken": False,
        "quantum_vulnerable": True,
        "category": "asymmetric",
        "default_alternative": "Hybrid X25519 + ML-KEM (Kyber)",
        "rationale": "Elliptic Curve Cryptography is vulnerable to Shor's algorithm; migrate to Hybrid classical/post-quantum key exchange using X25519 and ML-KEM."
    },
    "aes": {
        "classically_broken": False,
        "quantum_vulnerable": False,
        "category": "symmetric",
        "default_alternative": "AES-256",
        "rationale": "AES with 256-bit key size is quantum-resistant against Grover's algorithm and does not require post-quantum replacement."
    },
    "rc4": {
        "classically_broken": True,
        "quantum_vulnerable": True,
        "category": "symmetric",
        "default_alternative": "remove entirely, use AES-256-GCM or ChaCha20-Poly1305",
        "rationale": "RC4 is a broken stream cipher with known statistical biases; upgrade to AES-256-GCM or ChaCha20-Poly1305."
    },
    "rc2": {
        "classically_broken": True,
        "quantum_vulnerable": True,
        "category": "symmetric",
        "default_alternative": "remove entirely, use AES-256-GCM or ChaCha20-Poly1305",
        "rationale": "RC2 is a legacy block cipher with key sizes vulnerable to brute-force and differential attacks; upgrade to AES-256-GCM or ChaCha20-Poly1305."
    },
    "blowfish-ecb": {
        "classically_broken": True,
        "quantum_vulnerable": True,
        "category": "symmetric",
        "default_alternative": "switch to AES-256-GCM or Blowfish in a proper AEAD mode",
        "rationale": "Electronic Codebook (ECB) mode leaks structural plaintext patterns; upgrade to AES-256-GCM or configure Blowfish with a secure mode."
    },
    "blowfish": {
        "classically_broken": False,
        "quantum_vulnerable": False,
        "category": "symmetric",
        "default_alternative": "AES-256",
        "rationale": "Blowfish is safe if configured with strong key size and secure modes."
    }
}

# Heuristics for data lifetime (X) based on algorithm/artefact category
DEFAULT_LIFETIMES = {
    "hash": 2.0,
    "symmetric": 5.0,
    "asymmetric": 10.0,
    "protocol": 1.0,
    "library": 5.0,
}

# FR-8: Configurable rules list for path-based criticality matching
# Matches the relative file path against key pattern substrings. First match wins.
CRITICALITY_RULES = [
    {"pattern": "/auth/", "criticality": "High"},
    {"pattern": "auth.py", "criticality": "High"},
    {"pattern": "/payments/", "criticality": "High"},
    {"pattern": "payments.py", "criticality": "High"},
    {"pattern": "secure", "criticality": "High"},
    {"pattern": "admin", "criticality": "High"},
    {"pattern": "", "criticality": "Medium"}  # Default fallback
]
