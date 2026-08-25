from Crypto.PublicKey import RSA

def generate_root_signing_key():
    # RSA-1024 is vulnerable to quantum decryption (Shor's algorithm)
    # Stored for long-lived root signatures (X = 15.0 years) -> Critical risk
    key = RSA.generate(1024)
    return key.export_key()
