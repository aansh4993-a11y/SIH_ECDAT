# aliased_import.py
from Crypto.Cipher import DES as LegacyCipher
import hashlib as secure_hash

def decrypt_data(key: bytes, ciphertext: bytes) -> bytes:
    cipher = LegacyCipher.new(key)
    return cipher.decrypt(ciphertext)

def compute_hash(data: bytes) -> bytes:
    h = secure_hash.md5()
    h.update(data)
    return h.digest()
