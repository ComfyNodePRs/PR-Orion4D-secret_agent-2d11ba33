class DecodeBinary:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"binary_str": ("STRING", {"multiline": True, "default": "01010010 01100001 01110011 01110000"})}}  # "Rasp"
    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("decoded_text",)
    FUNCTION = "decode"
    CATEGORY = "Orion4D_SecretAgent/Converters/Binary"
    
    def decode(self, binary_str):
        try:
            # Nettoie espaces/nouvelles lignes
            clean_bin = ''.join(c for c in binary_str if c in '01')
            # Pad à multiple de 8
            pad_len = (8 - len(clean_bin) % 8) % 8
            clean_bin += '0' * pad_len
            # Découpe 8 bits
            bytes_list = [clean_bin[i:i+8] for i in range(0, len(clean_bin), 8)]
            text = ''.join(chr(int(b, 2)) for b in bytes_list)
            return (text,)
        except Exception as e:
            return ("Erreur binaire: " + str(e),)

class EncodeBinary:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"text": ("STRING", {"multiline": True, "default": "ComfyUI"})}}
    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("binary_str",)
    FUNCTION = "encode"
    CATEGORY = "Orion4D_SecretAgent/Converters/Binary"
    
    def encode(self, text):
        binary = ' '.join(format(ord(c), '08b') for c in text)
        return (binary,)

NODE_CLASS_MAPPINGS = {
    "DecodeBinary": DecodeBinary,
    "EncodeBinary": EncodeBinary,
}
NODE_DISPLAY_NAME_MAPPINGS = {
    "DecodeBinary": "🔓 Decode Binary",
    "EncodeBinary": "🔒 Encode Binary",
}
