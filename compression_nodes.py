import base64
import zlib
import lzma
import sys

class OrionTextCompressor:
    """
    Compresse du texte pour réduire sa taille (idéal avant QR Code ou Modem).
    Sortie : Chaîne Base64 représentant les données compressées.
    Supporte ZLIB (Standard) et LZMA (Haute compression type 7zip).
    """
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "text": ("STRING", {"multiline": True, "forceInput": True}),
                "method": (["ZLIB (Standard)", "LZMA (Ultra/7z)"], {"default": "LZMA (Ultra/7z)"}),
                "level": ("INT", {"default": 9, "min": 1, "max": 9, "tooltip": "9 = Compression max"}),
            }
        }

    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("compressed_b64", "stats_info")
    FUNCTION = "compress_text"
    CATEGORY = "Orion4D_SecretAgent/Compression"

    def compress_text(self, text, method, level):
        # 1. Conversion Texte -> Bytes
        original_bytes = text.encode('utf-8')
        orig_len = len(original_bytes)
        
        compressed_bytes = None
        algo_name = ""

        # 2. Compression
        try:
            if "ZLIB" in method:
                algo_name = "zlib"
                # zlib.compress(data, level)
                compressed_bytes = zlib.compress(original_bytes, level=level)
            else:
                algo_name = "lzma"
                # LZMA preset
                compressed_bytes = lzma.compress(original_bytes, preset=level)
        except Exception as e:
            return ("", f"Erreur Compression: {e}")

        # 3. Encodage Base64 (Pour transport ComfyUI)
        b64_output = base64.b64encode(compressed_bytes).decode('utf-8')
        
        # 4. Stats
        comp_len = len(b64_output) # On mesure la taille du B64 final car c'est ce qu'on transmet
        ratio = (1 - (comp_len / orig_len)) * 100 if orig_len > 0 else 0
        
        stats = f"""--- RAPPORT COMPRESSION ({algo_name}) ---
Original : {orig_len} octets
Final (B64) : {comp_len} caractères
Gain : {ratio:.2f}%
"""
        # Si le fichier est plus gros après (ça arrive sur les textes très courts), on prévient
        if comp_len > orig_len:
            stats += "\n⚠️ ATTENTION : Le texte est trop court, la compression a grossi le fichier !"
            
        return (b64_output, stats)


class OrionTextDecompressor:
    """
    Décompresse le texte (Format Base64 -> Binaire -> Texte).
    Détecte automatiquement si c'est du ZLIB ou LZMA si possible, 
    sinon utilise la méthode sélectionnée.
    """
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "compressed_b64": ("STRING", {"multiline": True, "forceInput": True}),
                "method": (["Auto-Detect", "ZLIB", "LZMA"], {"default": "Auto-Detect"}),
            }
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("original_text",)
    FUNCTION = "decompress_text"
    CATEGORY = "Orion4D_SecretAgent/Compression"

    def decompress_text(self, compressed_b64, method):
        if not compressed_b64:
            return ("",)

        try:
            # 1. Décodage Base64
            # On nettoie les espaces/retours à la ligne éventuels
            clean_b64 = compressed_b64.strip().replace(" ", "").replace("\n", "")
            compressed_bytes = base64.b64decode(clean_b64)
            
            decompressed_bytes = None

            # 2. Décompression
            if method == "Auto-Detect":
                # On essaie LZMA d'abord (Header start usually with 0xFD 0x37 0x7A 0x58 0x5A 0x00)
                # ou ZLIB (Header varies, often 0x78)
                try:
                    decompressed_bytes = lzma.decompress(compressed_bytes)
                except:
                    try:
                        decompressed_bytes = zlib.decompress(compressed_bytes)
                    except:
                        return ("Erreur : Impossible de détecter le format de compression.",)
            
            elif method == "LZMA":
                decompressed_bytes = lzma.decompress(compressed_bytes)
            
            elif method == "ZLIB":
                decompressed_bytes = zlib.decompress(compressed_bytes)

            # 3. Conversion Bytes -> String
            original_text = decompressed_bytes.decode('utf-8')
            return (original_text,)

        except Exception as e:
            return (f"❌ ERREUR DECOMPRESSION : {e}",)

NODE_CLASS_MAPPINGS = {
    "OrionTextCompressor": OrionTextCompressor,
    "OrionTextDecompressor": OrionTextDecompressor
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "OrionTextCompressor": "🗜️ Text Compressor (Zlib/LZMA)",
    "OrionTextDecompressor": "🗜️ Text Decompressor"
}