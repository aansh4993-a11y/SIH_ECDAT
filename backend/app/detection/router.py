from fastapi import APIRouter

router = APIRouter(prefix="/detection", tags=["detection"])

@router.post("/scan")
async def scan_target(scan_id: str):
    """
    FR-5: Parse source files (start with Python, Java, JavaScript/TypeScript) using AST/regex to detect:
      - Import/use of crypto libraries (openssl, cryptography, javax.crypto, crypto-js, bcrypt, etc.)
      - Hardcoded algorithm names (MD5, SHA-1, DES, RC4, RSA-1024, etc.)
      - Key generation calls and key sizes where visible
      - TLS/certificate configuration files
      
    FR-6: For binaries/libraries (stretch): symbol/string matching for known crypto library signatures.
    
    FR-7: Every detection records: file path, line number, artefact type, raw match, confidence.
    """
    return {
        "message": "Detection scanning placeholder",
        "scan_id": scan_id,
        "findings": [
            {
                "file_path": "app/auth.py",
                "line_number": 42,
                "artefact_type": "algorithm",
                "raw_match": "MD5",
                "confidence": "high"
            }
        ]
    }
