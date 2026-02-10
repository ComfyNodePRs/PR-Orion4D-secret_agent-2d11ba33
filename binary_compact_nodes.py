class BinaryToCompactMorse:
    """
    Convertit une chaîne binaire (01010) en pseudo-Morse compact.
    0 devient '.'
    1 devient '-'
    """
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"binary_text": ("STRING", {"multiline": True, "default": "01000010"})}}
    
    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("morse_code",)
    FUNCTION = "convert"
    CATEGORY = "Orion4D_SecretAgent/Audio/Morse"
    
    def convert(self, binary_text):
        # On nettoie l'entrée pour ne garder que 0, 1 et espace
        compact_morse = ""
        for char in binary_text:
            if char == '0':
                compact_morse += "."
            elif char == '1':
                compact_morse += "-"
            elif char == ' ':
                compact_morse += " / " # Séparateur d'octet
            elif char == '\n':
                compact_morse += " / "
        
        return (compact_morse.strip(),)

class CompactMorseToBinary:
    """
    L'inverse : Retrouve le binaire depuis le pseudo-Morse.
    '.' devient 0
    '-' devient 1
    """
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"morse_code": ("STRING", {"multiline": True, "default": ".-...--."})}}
    
    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("binary_text",)
    FUNCTION = "convert"
    CATEGORY = "Orion4D_SecretAgent/Audio/Morse"
    
    def convert(self, morse_code):
        binary_out = ""
        
        # Nettoyage des séparateurs larges générés par l'audio
        clean_code = morse_code.replace(' / ', ' ')
        clean_code = clean_code.replace('/', ' ')
        
        for char in clean_code:
            if char == '.':
                binary_out += "0"
            elif char == '-' or char == '_': # Tolérance pour le décodage audio
                binary_out += "1"
            elif char == ' ':
                binary_out += " "
        
        return (binary_out.strip(),)

NODE_CLASS_MAPPINGS = {
    "BinaryToCompactMorse": BinaryToCompactMorse,
    "CompactMorseToBinary": CompactMorseToBinary,
}
NODE_DISPLAY_NAME_MAPPINGS = {
    "BinaryToCompactMorse": "📦 Binary to Compact Morse",
    "CompactMorseToBinary": "📦 Compact Morse to Binary",
}