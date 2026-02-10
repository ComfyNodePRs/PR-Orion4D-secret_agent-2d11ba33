import base64

class DecodeBase64:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"text_b64": ("STRING", {"multiline": True})}}
    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("decoded_text",)
    FUNCTION = "decode"
    CATEGORY = "Orion4D_SecretAgent/Converters/Base64"
    
    def decode(self, text_b64):
        try:
            decoded = base64.b64decode(text_b64).decode('utf-8')
            return (decoded,)
        except Exception as e:
            return ("Erreur: " + str(e),)

class EncodeBase64:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"text": ("STRING", {"multiline": True})}}
    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("encoded_b64",)
    FUNCTION = "encode"
    CATEGORY = "Orion4D_SecretAgent/Converters/Base64"
    
    def encode(self, text):
        encoded = base64.b64encode(text.encode('utf-8')).decode('ascii')
        return (encoded,)

NODE_CLASS_MAPPINGS = {
    "DecodeBase64": DecodeBase64,
    "EncodeBase64": EncodeBase64,
}
NODE_DISPLAY_NAME_MAPPINGS = {
    "DecodeBase64": "🔓 Decode Base64",
    "EncodeBase64": "🔒 Encode Base64",
}
