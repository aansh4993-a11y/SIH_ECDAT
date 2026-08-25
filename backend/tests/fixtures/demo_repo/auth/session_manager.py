from Crypto.PublicKey import RSA

def generate_session_token_key():
    # RSA-2048 key size is quantum-vulnerable but used for short-lived session tokens (Elevated/Monitored risk)
    # The default data lifetime (X) for session tokens is short, e.g. 0.1 years.
    key = RSA.generate(2048)
    return key.export_key()
