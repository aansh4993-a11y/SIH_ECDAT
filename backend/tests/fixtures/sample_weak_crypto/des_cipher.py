# Uses pycryptodome-like DES cipher
from Crypto.Cipher import DES

def encrypt_data(key, data):
    # DES is weak
    cipher = DES.new(key, DES.MODE_ECB)
    return cipher.encrypt(data)
