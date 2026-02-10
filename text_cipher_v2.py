import base64
import os
import random
from typing import Tuple

# --- Gestion propre de la dépendance ---
try:
    from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    CRYPTOGRAPHY_AVAILABLE = True
except ImportError:
    CRYPTOGRAPHY_AVAILABLE = False

CATEGORY = "Orion4D_SecretAgent/Encryption/AES-GCM"
DISPLAY_NAME = "🔐 AES-GCM Cipher"
NODE_NAME = "text_cipher_v2"

def _b64e(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).decode("utf-8").rstrip("=")

def _b64d(s: str) -> bytes:
    pad = "=" * (-len(s) % 4)
    return base64.urlsafe_b64decode(s + pad)

def _derive_key(passphrase: str, salt: bytes, length: int = 32) -> bytes:
    # N=2^14 est un bon compromis perf/sécurité pour une UI interactive
    kdf = Scrypt(salt=salt, length=length, n=2**14, r=8, p=1)
    return kdf.derive(passphrase.encode("utf-8"))

def _encrypt(plaintext: str, passphrase: str, associated_data: str = "") -> str:
    if not isinstance(plaintext, str):
        raise TypeError("Le texte doit être une chaîne (STRING).")
    if not passphrase:
        raise ValueError("Le mot de passe ne peut pas être vide.")

    salt = os.urandom(16)
    key = _derive_key(passphrase, salt)
    aes = AESGCM(key)
    nonce = os.urandom(12)
    aad = associated_data.encode("utf-8") if associated_data else None
    
    ct = aes.encrypt(nonce, plaintext.encode("utf-8"), aad)
    return f"aesgcm-scrypt.v1${_b64e(salt)}${_b64e(nonce)}${_b64e(ct)}"

def _parse_armored(armored: str) -> Tuple[bytes, bytes, bytes]:
    parts = armored.split("$")
    if len(parts) != 4 or parts[0] != "aesgcm-scrypt.v1":
        raise ValueError("Format invalide ou version inconnue.")
    salt = _b64d(parts[1])
    nonce = _b64d(parts[2])
    cipher = _b64d(parts[3])
    return salt, nonce, cipher

def _decrypt(armored: str, passphrase: str, associated_data: str = "") -> str:
    if not passphrase:
        raise ValueError("Le mot de passe est vide.")

    salt, nonce, cipher = _parse_armored(armored)
    key = _derive_key(passphrase, salt)
    aes = AESGCM(key)
    aad = associated_data.encode("utf-8") if associated_data else None
    
    pt = aes.decrypt(nonce, cipher, aad)
    return pt.decode("utf-8")

class TextCipher:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "text": ("STRING", {"multiline": True, "default": ""}),
                "passphrase": ("STRING", {"multiline": False, "default": "", "password": True}), # password=True masque l'entrée
                "mode": (["encrypt", "decrypt"], {"default": "encrypt"}),
            },
            "optional": {
                "associated_data": ("STRING", {"multiline": False, "default": ""}),
                # Une graine optionnelle pour forcer le recalcul si besoin
                "force_update": ("INT", {"default": 0, "min": 0, "max": 0xffffffffffffffff}), 
            }
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("text",)
    FUNCTION = "run"
    CATEGORY = CATEGORY
    
    # Cette méthode dit à ComfyUI : "Si je suis en mode encrypt, le résultat change tout le temps"
    @classmethod
    def IS_CHANGED(cls, text, passphrase, mode, associated_data, force_update):
        if mode == "encrypt":
            return float("NaN") # Force le recalcul à chaque fois (nouveau Sel/Nonce)
        return "" # En decrypt, on ne recalcule que si les entrées changent

    def run(self, text: str, passphrase: str, mode: str, associated_data: str = "", force_update=0):
        if not CRYPTOGRAPHY_AVAILABLE:
            return ("ERREUR CRITIQUE: Module 'cryptography' manquant. Installez-le avec: pip install cryptography",)

        try:
            if mode == "encrypt":
                out = _encrypt(text, passphrase, associated_data)
            else:
                out = _decrypt(text, passphrase, associated_data)
            return (out,)
        except Exception as e:
            return (f"ERREUR Cipher: {str(e)}",)

NODE_CLASS_MAPPINGS = {NODE_NAME: TextCipher}
NODE_DISPLAY_NAME_MAPPINGS = {NODE_NAME: DISPLAY_NAME}