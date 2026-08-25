# password_reset.py
import hashlib
from Crypto.Cipher import DES, ARC4

def hash_pass(p: str) -> str:
    return hashlib.md5(p.encode()).hexdigest()

def crypt_legacy(k: bytes, d: bytes) -> bytes:
    c = DES.new(k)
    return c.encrypt(d)

def crypt_rc4(k: bytes, d: bytes) -> bytes:
    c = ARC4.new(k)
    return c.encrypt(d)
