class EncodeDecimal:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"text": ("STRING", {"multiline": True, "default": "ComfyUI"})}}
    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("decimal_str",)
    FUNCTION = "encode"
    CATEGORY = "Orion4D_SecretAgent/Converters/Decimal"
    
    def encode(self, text):
        # Convertit chaque caractère en son code ASCII (ex: 'A' -> '65')
        # Séparé par des espaces
        encoded = " ".join(str(ord(c)) for c in text)
        return (encoded,)

class DecodeDecimal:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"decimal_str": ("STRING", {"multiline": True, "default": "67 111 109 102 121 85 73"})}}
    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("decoded_text",)
    FUNCTION = "decode"
    CATEGORY = "Orion4D_SecretAgent/Converters/Decimal"
    
    def decode(self, decimal_str):
        try:
            # Nettoyage et conversion
            # On accepte espaces, virgules ou sauts de ligne comme séparateurs
            clean_str = decimal_str.replace(",", " ").replace("\n", " ")
            parts = clean_str.split()
            
            decoded = "".join(chr(int(p)) for p in parts if p.strip().isdigit())
            return (decoded,)
        except Exception as e:
            return (f"Erreur Decimal: {str(e)}",)

NODE_CLASS_MAPPINGS = {
    "EncodeDecimal": EncodeDecimal,
    "DecodeDecimal": DecodeDecimal,
}
NODE_DISPLAY_NAME_MAPPINGS = {
    "EncodeDecimal": "🔢 Text to Decimal (ASCII)",
    "DecodeDecimal": "🔢 Decimal to Text",
}