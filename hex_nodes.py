class DecodeHex:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"hex_str": ("STRING", {"multiline": True, "default": "43 6f 6d 66 79 55 49"})}}
    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("decoded_text",)
    FUNCTION = "decode"
    CATEGORY = "Orion4D_SecretAgent/Converters/Hex"
    
    def decode(self, hex_str):
        try:
            # Nettoyage : on enlève les espaces et les sauts de ligne pour avoir une chaîne pure
            clean_hex = "".join(hex_str.split())
            
            # Conversion Hex -> Bytes -> String
            decoded = bytes.fromhex(clean_hex).decode('utf-8')
            return (decoded,)
        except Exception as e:
            return (f"Erreur Hex: {str(e)}",)

class EncodeHex:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"text": ("STRING", {"multiline": True, "default": "ComfyUI"})}}
    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("hex_str",)
    FUNCTION = "encode"
    CATEGORY = "Orion4D_SecretAgent/Converters/Hex"
    
    def encode(self, text):
        # Conversion String -> Bytes -> Hex
        hex_output = text.encode('utf-8').hex()
        
        # Formatage joli : on ajoute un espace tous les 2 caractères (ex: "4a 2b 3c")
        formatted = " ".join(hex_output[i:i+2] for i in range(0, len(hex_output), 2))
        return (formatted,)

NODE_CLASS_MAPPINGS = {
    "DecodeHex": DecodeHex,
    "EncodeHex": EncodeHex,
}
NODE_DISPLAY_NAME_MAPPINGS = {
    "DecodeHex": "🔓 Decode Hex",
    "EncodeHex": "🔒 Encode Hex",
}