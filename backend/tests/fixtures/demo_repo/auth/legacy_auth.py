import hashlib

def hash_legacy_password(password: str) -> str:
    # MD5 is classically broken and vulnerable (Critical risk under short horizon)
    hasher = hashlib.md5()
    hasher.update(password.encode('utf-8'))
    return hasher.hexdigest()

def hash_legacy_api_key(api_key: str) -> str:
    # SHA-1 is classically weak and vulnerable (Critical risk under short horizon)
    hasher = hashlib.sha1()
    hasher.update(api_key.encode('utf-8'))
    return hasher.hexdigest()
