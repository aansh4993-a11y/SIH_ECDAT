import os
import ast
import re
from typing import List, Dict, Any

class CryptoVisitor(ast.NodeVisitor):
    def __init__(self, relative_path: str):
        self.relative_path = relative_path
        self.findings: List[Dict[str, Any]] = []
        self.known_libraries = {"cryptography", "pycryptodome", "hashlib", "ssl", "jwt", "bcrypt", "pycrypto", "crypto"}
        self.known_algorithms = {
            "md5", "sha1", "sha-1", "des", "rc4", "arc4", 
            "rc2", "arc2", "blowfish", "blowfish-ecb", 
            "rsa", "ecdsa", "aes"
        }
        self.imported_symbols: Dict[str, str] = {}

    def _resolve_name(self, node) -> str:
        """
        Recursively resolves Name and Attribute nodes into their imported/absolute paths.
        """
        if isinstance(node, ast.Name):
            return self.imported_symbols.get(node.id, node.id)
        elif isinstance(node, ast.Attribute):
            val = self._resolve_name(node.value)
            return f"{val}.{node.attr}"
        return ""

    def _check_library_import(self, name: str, line_number: int):
        root_lib = name.split(".")[0].lower()
        if root_lib in self.known_libraries:
            self.findings.append({
                "file_path": self.relative_path,
                "line_number": line_number,
                "type": "library",
                "raw_match": name,
                "confidence": "high"
            })

    def _check_algorithm_name(self, text: str, line_number: int, confidence: str):
        text_lower = text.lower()
        segments = text_lower.replace("-", "").split(".")
        for alg in self.known_algorithms:
            alg_clean = alg.replace("-", "")
            if any(alg_clean == seg for seg in segments) or alg_clean in segments:
                self.findings.append({
                    "file_path": self.relative_path,
                    "line_number": line_number,
                    "type": "algorithm",
                    "raw_match": alg.upper(),
                    "confidence": confidence
                })
                continue
            # Word boundary check
            pattern = rf"\b{re.escape(alg)}\b"
            if re.search(pattern, text_lower):
                self.findings.append({
                    "file_path": self.relative_path,
                    "line_number": line_number,
                    "type": "algorithm",
                    "raw_match": alg.upper(),
                    "confidence": confidence
                })

    def visit_Import(self, node):
        for name in node.names:
            local_name = name.asname or name.name
            self.imported_symbols[local_name] = name.name
            self._check_library_import(name.name, node.lineno)
            self._check_algorithm_name(name.name, node.lineno, confidence="high")
        self.generic_visit(node)

    def visit_ImportFrom(self, node):
        if node.module:
            self._check_library_import(node.module, node.lineno)
            self._check_algorithm_name(node.module, node.lineno, confidence="high")
            for name in node.names:
                local_name = name.asname or name.name
                resolved_full = f"{node.module}.{name.name}"
                self.imported_symbols[local_name] = resolved_full
                self._check_algorithm_name(name.name, node.lineno, confidence="high")
        self.generic_visit(node)

    def visit_Call(self, node):
        resolved_func = self._resolve_name(node.func)
        resolved_func_lower = resolved_func.lower()
        
        # Check if function is a recognized crypto call
        func_segments = resolved_func_lower.split(".")
        is_crypto_call = any(seg in self.known_libraries for seg in func_segments)
        
        if is_crypto_call:
            # Check for Blowfish ECB mode usage specifically
            is_blowfish = "blowfish" in resolved_func_lower
            is_ecb = False
            if is_blowfish:
                for arg in node.args:
                    arg_res = self._resolve_name(arg).lower()
                    if "mode_ecb" in arg_res or arg_res.endswith("mode_ecb"):
                        is_ecb = True
                for kw in node.keywords:
                    kw_res = self._resolve_name(kw.value).lower()
                    if "mode_ecb" in kw_res or kw_res.endswith("mode_ecb"):
                        is_ecb = True

            if is_blowfish and is_ecb:
                self._check_algorithm_name("Blowfish-ECB", node.lineno, confidence="high")
            else:
                # 1. Check if the function name itself matches an algorithm
                self._check_algorithm_name(resolved_func, node.lineno, confidence="high")
            
            # 2. Inspect string arguments for algorithms
            for arg in node.args:
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                    self._check_algorithm_name(arg.value, arg.lineno, confidence="high")
                elif isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                    self._check_algorithm_name(arg.s, arg.lineno, confidence="high")
            for kw in node.keywords:
                if isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
                    self._check_algorithm_name(kw.value.value, kw.value.lineno, confidence="high")
                elif isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
                    self._check_algorithm_name(kw.value.s, kw.value.lineno, confidence="high")
                    
            # 3. Detect key size parameter
            func_base_name = func_segments[-1]
            if func_base_name in ("generate", "generate_private_key", "generate_key", "new"):
                # positional
                for arg in node.args:
                    val = None
                    if isinstance(arg, ast.Constant) and isinstance(arg.value, int):
                        val = arg.value
                    elif isinstance(arg, ast.Constant) and isinstance(arg.value, (int, float, complex)):
                        val = arg.n
                    if val in (512, 1024, 2048, 3072, 4096):
                        self.findings.append({
                            "file_path": self.relative_path,
                            "line_number": arg.lineno,
                            "type": "key_size",
                            "raw_match": str(val),
                            "confidence": "high"
                        })
                # keyword
                for kw in node.keywords:
                    if kw.arg in ("key_size", "bits", "size"):
                        val = None
                        if isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, int):
                            val = kw.value.value
                        elif isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, (int, float, complex)):
                            val = kw.value.n
                        if val:
                            self.findings.append({
                                "file_path": self.relative_path,
                                "line_number": kw.value.lineno,
                                "type": "key_size",
                                "raw_match": str(val),
                                "confidence": "high"
                            })
                            
        self.generic_visit(node)


def scan_file_regex(content: str, relative_path: str) -> List[Dict[str, Any]]:
    findings = []
    lines = content.splitlines()
    
    known_libraries = ["cryptography", "pycryptodome", "hashlib", "ssl", "jwt", "bcrypt", "pycrypto", "crypto"]
    known_algorithms = [
        "MD5", "SHA1", "SHA-1", "DES", "RC4", "ARC4", 
        "RC2", "ARC2", "Blowfish", "Blowfish-ECB", 
        "RSA", "ECDSA", "AES"
    ]
    
    lib_pattern = re.compile(rf"\b({'|'.join(known_libraries)})\b", re.IGNORECASE)
    alg_pattern = re.compile(rf"\b({'|'.join(known_algorithms)})\b", re.IGNORECASE)
    keygen_pattern = re.compile(r"\b(?:generate|generate_private_key|generate_key)\s*\(\s*(?:key_size\s*=\s*)?(\d+)\b", re.IGNORECASE)

    for idx, line in enumerate(lines):
        line_num = idx + 1
        
        # Strip comments
        if "#" in line:
            line = line.split("#", 1)[0]
            
        if not line.strip() or line.strip() in ('"""', "'''"):
            continue

        # Detect libraries
        for lib in lib_pattern.findall(line):
            findings.append({
                "file_path": relative_path,
                "line_number": line_num,
                "type": "library",
                "raw_match": lib,
                "confidence": "medium"
            })
            
        # Detect algorithms
        line_lower = line.lower()
        if "import" in line_lower or "from" in line_lower or "(" in line_lower:
            for alg in alg_pattern.findall(line):
                alg_upper = alg.upper()
                if alg_upper == "BLOWFISH" and "mode_ecb" in line_lower:
                    alg_upper = "BLOWFISH-ECB"
                elif alg_upper == "ARC4":
                    alg_upper = "RC4"
                elif alg_upper == "ARC2":
                    alg_upper = "RC2"
                findings.append({
                    "file_path": relative_path,
                    "line_number": line_num,
                    "type": "algorithm",
                    "raw_match": alg_upper,
                    "confidence": "medium"
                })
            
        # Detect keygen calls
        for match in keygen_pattern.finditer(line):
            val = int(match.group(1))
            if val in (512, 1024, 2048, 3072, 4096):
                findings.append({
                    "file_path": relative_path,
                    "line_number": line_num,
                    "type": "key_size",
                    "raw_match": str(val),
                    "confidence": "medium"
                })
                
    return findings


def scan_file(file_path: str, relative_path: str) -> List[Dict[str, Any]]:
    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        content = f.read()

    findings = []
    try:
        tree = ast.parse(content)
        visitor = CryptoVisitor(relative_path)
        visitor.visit(tree)
        findings.extend(visitor.findings)
    except SyntaxError:
        # Fall back to regex scanning if Python AST parsing fails due to syntax issues
        findings.extend(scan_file_regex(content, relative_path))

    # Deduplicate findings on (line_number, type, raw_match)
    seen = set()
    unique_findings = []
    for f in findings:
        key = (f["line_number"], f["type"], f["raw_match"].strip().lower())
        if key not in seen:
            seen.add(key)
            unique_findings.append(f)
            
    return unique_findings


def detect_cryptography(working_dir: str) -> List[Dict[str, Any]]:
    """
    FR-5: Walks a working directory and parses all .py files using AST (with regex fallback)
    to discover cryptographic artefacts.
    """
    findings = []
    for root, _, files in os.walk(working_dir):
        for file in files:
            if file.endswith(".py"):
                full_path = os.path.join(root, file)
                relative_path = os.path.relpath(full_path, working_dir)
                # Normalize path separator for consistent cross-platform checks
                relative_path = relative_path.replace("\\", "/")
                findings.extend(scan_file(full_path, relative_path))
    return findings
