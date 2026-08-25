import hashlib

def hash_password(password):
    # MD5 is weak
    hasher = hashlib.md5()
    hasher.update(password.encode('utf-8'))
    return hasher.hexdigest()
