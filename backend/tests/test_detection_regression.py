import os
from app.detection.scanner import detect_cryptography

REGRESSION_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "fixtures", "regression"))

def test_regression_false_positives():
    """
    Verify that comments_trap.py and token_service.py generate ZERO findings.
    """
    findings = detect_cryptography(REGRESSION_DIR)
    
    # Filter findings by file path
    comments_findings = [f for f in findings if "comments_trap.py" in f["file_path"]]
    token_findings = [f for f in findings if "token_service.py" in f["file_path"]]
    
    assert len(comments_findings) == 0, f"Expected 0 findings in comments_trap.py, got: {comments_findings}"
    assert len(token_findings) == 0, f"Expected 0 findings in token_service.py, got: {token_findings}"


def test_regression_aliased_imports():
    """
    Verify that aliased_import.py detects DES and MD5.
    """
    findings = detect_cryptography(REGRESSION_DIR)
    alias_findings = [f for f in findings if "aliased_import.py" in f["file_path"]]
    
    # Extract matched algorithms
    algs = {f["raw_match"].upper() for f in alias_findings if f["type"] == "algorithm"}
    
    assert "DES" in algs, f"Expected DES in aliased_import.py findings, got: {algs}"
    assert "MD5" in algs, f"Expected MD5 in aliased_import.py findings, got: {algs}"


def test_regression_password_reset():
    """
    Verify that password_reset.py detects MD5, DES, and RC4 (ARC4).
    """
    findings = detect_cryptography(REGRESSION_DIR)
    reset_findings = [f for f in findings if "password_reset.py" in f["file_path"]]
    
    algs = {f["raw_match"].upper() for f in reset_findings if f["type"] == "algorithm"}
    
    assert "MD5" in algs, f"Expected MD5 in password_reset.py findings, got: {algs}"
    assert "DES" in algs, f"Expected DES in password_reset.py findings, got: {algs}"
    assert "RC4" in algs or "ARC4" in algs, f"Expected RC4/ARC4 in password_reset.py findings, got: {algs}"
