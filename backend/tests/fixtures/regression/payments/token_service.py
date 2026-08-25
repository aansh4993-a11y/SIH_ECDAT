# token_service.py

AES_BUILDING_CODE = "AES-HQ-04"
DES_BUILDING_CODE = "DES-BUILDING"
RSA_STREET_ADDRESS = "RSA-OFFICE-8"
MD5_CONFIG_VAL = "MD5-DEFAULT-KEY"

def get_building_address(code: str) -> str:
    if code == AES_BUILDING_CODE:
        return "123 AES Way"
    return "Unknown"
