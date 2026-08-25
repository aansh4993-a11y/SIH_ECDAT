# legacy_ciphers.py
from Crypto.Cipher import ARC4, ARC2, Blowfish

def run_legacy_encryption():
    # 1. ARC4 stream cipher (classically broken)
    c_rc4 = ARC4.new(b'keyrc4rc4rc4rc4')
    
    # 2. ARC2 block cipher (classically broken)
    c_rc2 = ARC2.new(b'keyrc2rc2rc2rc2')
    
    # 3. Blowfish in Electronic Codebook mode (classically broken)
    c_bf_ecb = Blowfish.new(b'keyblowfishblow', Blowfish.MODE_ECB)
    
    # 4. Blowfish in Cipher Block Chaining mode (should land in Monitored)
    c_bf_cbc = Blowfish.new(b'keyblowfishblow', Blowfish.MODE_CBC, b'12345678')
    
    return c_rc4, c_rc2, c_bf_ecb, c_bf_cbc
