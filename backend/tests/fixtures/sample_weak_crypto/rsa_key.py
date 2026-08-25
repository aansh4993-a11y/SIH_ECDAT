from Crypto.PublicKey import RSA

def generate_weak_key():
    # RSA key size 1024 is weak and vulnerable to quantum computers
    key = RSA.generate(1024)
    return key.export_key()
