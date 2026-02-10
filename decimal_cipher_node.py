import os
import base64
import random
import struct
import zlib
import sys
from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305
from argon2.low_level import hash_secret_raw, Type

# ==============================================================================
# FIX: DÉSACTIVATION DE LA LIMITE DE TAILLE DES ENTIERS PYTHON
# ==============================================================================
try:
    sys.set_int_max_str_digits(0)
except AttributeError:
    pass

class DecimalCipherV9:
    """
    Decimal Cipher V9.4 (Clean UI)
    - Action: Encrypt / Decrypt only.
    - Smart Convert: Handles the "Text -> ASCII Numbers" logic separately.
    - Security: Argon2id + ChaCha20-Poly1305 + Compression + Integer Fix.
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "text_or_decimal": ("STRING", {"multiline": True, "default": "Texte..."}),
                "passphrase": ("STRING", {"multiline": False, "password": True}),
                
                # MENU 1 : L'ACTION
                "action": (["Encrypt", "Decrypt"],),
                
                # MENU 2 : LE TRAITEMENT
                "smart_convert": (["Enabled (Text <-> Scrambled Numbers)", "Disabled (Raw Data)"],),
                
                # MENU 3 : LA COMPRESSION
                "compress": ("BOOLEAN", {"default": True, "label_on": "Compression ON", "label_off": "Compression OFF"}),
                
                # MENU 4 : LE FORMAT DE SORTIE
                "output_fmt": ([
                    "Decimal Numbers (0-9 Only)",
                    "Base64 (Standard - Mixte)"
                ],),
                
                "seed": ("INT", {"default": 0, "min": 0, "max": 0xffffffffffffffff}),
            }
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("result",)
    FUNCTION = "process"
    CATEGORY = "Orion4D_SecretAgent/Encryption/Decimal"

    # =========================
    # CRYPTO CORE (Inchangé)
    # =========================

    def _derive_key(self, passphrase: str, salt: bytes) -> bytes:
        return hash_secret_raw(
            secret=passphrase.encode(),
            salt=salt,
            time_cost=2,
            memory_cost=64 * 1024,
            parallelism=1,
            hash_len=32,
            type=Type.ID
        )

    def _encrypt(self, data: bytes, passphrase: str, rng: random.Random, do_compress: bool, fmt_decimal: bool) -> str:
        if do_compress:
            processed_data = zlib.compress(data, level=9)
            flag_byte = b'\x01'
        else:
            processed_data = data
            flag_byte = b'\x00'

        salt = os.urandom(16)
        nonce = os.urandom(12)
        key = self._derive_key(passphrase, salt)
        cipher = ChaCha20Poly1305(key)

        data_len = struct.pack('>I', len(processed_data))
        pad_size = rng.randint(16, 64)
        padding = os.urandom(pad_size)

        payload = flag_byte + data_len + processed_data + padding
        ciphertext = cipher.encrypt(nonce, payload, None)
        full_blob = salt + nonce + ciphertext

        if fmt_decimal:
            num = int.from_bytes(full_blob, 'big')
            return "NUM|" + str(num)
        else:
            return "DC9|" + base64.b64encode(full_blob).decode()

    def _decrypt(self, payload: str, passphrase: str) -> bytes:
        payload = payload.strip()
        try:
            if payload.startswith("NUM|"):
                num = int(payload[4:])
                byte_len = (num.bit_length() + 7) // 8
                raw = num.to_bytes(byte_len, 'big')
            elif payload.startswith("DC9|"):
                raw = base64.b64decode(payload[4:])
            else:
                if payload.isdigit():
                     num = int(payload)
                     byte_len = (num.bit_length() + 7) // 8
                     raw = num.to_bytes(byte_len, 'big')
                else:
                    raise ValueError("Format inconnu")
        except Exception:
            raise ValueError("Erreur format entrée")

        try:
            salt = raw[:16]
            nonce = raw[16:28]
            ciphertext = raw[28:]
            key = self._derive_key(passphrase, salt)
            cipher = ChaCha20Poly1305(key)

            decrypted_block = cipher.decrypt(nonce, ciphertext, None)

            flag_byte = decrypted_block[0]
            real_len = struct.unpack('>I', decrypted_block[1:5])[0]
            payload_data = decrypted_block[5 : 5 + real_len]

            if flag_byte == 1:
                return zlib.decompress(payload_data)
            else:
                return payload_data
        except Exception as e:
            raise ValueError(f"Échec déchiffrement : {e}")

    # =========================
    # NODE LOGIC (Mise à jour pour UI Simplifiée)
    # =========================

    def process(self, text_or_decimal, passphrase, action, smart_convert, compress, output_fmt, seed):
        if not passphrase: return ("Erreur: Mot de passe requis",)
        rng = random.Random(seed)
        
        use_decimal_output = "Decimal Numbers" in output_fmt
        use_smart_convert = "Enabled" in smart_convert

        try:
            # --- ENCRYPT ---
            if action == "Encrypt":
                if use_smart_convert:
                    # Logique: Texte -> ASCII Numbers -> Encrypt
                    decimal_str = " ".join(str(ord(c)) for c in text_or_decimal)
                    data_bytes = decimal_str.encode("ascii")
                else:
                    # Logique: Raw
                    data_bytes = text_or_decimal.strip().encode("utf-8")

                return (self._encrypt(data_bytes, passphrase, rng, compress, use_decimal_output),)

            # --- DECRYPT ---
            else:
                decrypted_bytes = self._decrypt(text_or_decimal.strip(), passphrase)
                decrypted_text = decrypted_bytes.decode("utf-8", errors="ignore")

                if use_smart_convert:
                    # Logique: Decrypted Numbers -> Text
                    try:
                        tokens = decrypted_text.split(" ")
                        chars = [chr(int(t)) for t in tokens if t.strip().isdigit()]
                        return ("".join(chars),)
                    except:
                        # Si la conversion échoue (ex: on a déchiffré du Raw alors que l'option Smart était active)
                        # on retourne le texte brut par sécurité.
                        return (decrypted_text,)

                return (decrypted_text,)

        except Exception as e:
            return (f"ERREUR: {str(e)}",)

NODE_CLASS_MAPPINGS = {"DecimalCipherV9": DecimalCipherV9}
NODE_DISPLAY_NAME_MAPPINGS = {"DecimalCipherV9": "🔢 Decimal Cipher"}