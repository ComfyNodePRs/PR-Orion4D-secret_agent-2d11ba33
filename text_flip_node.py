class OrionUnicodeFlip:
    """
    Transforme le texte en caractères "renversés" (Upside Down) via Unicode.
    - Mode Encode : Inverse l'ordre ET remplace les caractères (Anti-OCR).
    - Mode Decode : Remet le texte à l'endroit.
    Idéal pour obfusquer un mot de passe avant de l'injecter dans une image ou un QR.
    """
    def __init__(self):
        # Dictionnaire fourni par l'utilisateur
        self.FLIP_DICT = {
            'a': 'ɐ', 'b': 'q', 'c': 'ɔ', 'd': 'p', 'e': 'ǝ', 'f': 'ɟ', 'g': 'ɓ',
            'h': 'ɥ', 'i': 'ᴉ', 'j': 'ɾ', 'k': 'ʞ', 'l': 'l', 'm': 'ɯ', 'n': 'u',
            'o': 'o', 'p': 'd', 'q': 'b', 'r': 'ɹ', 's': 's', 't': 'ʇ', 'u': 'n',
            'v': 'ʌ', 'w': 'ʍ', 'x': 'x', 'y': 'ʎ', 'z': 'z',
            'A': '∀', 'B': '𐐒', 'C': 'Ɔ', 'D': 'ᗡ', 'E': 'Ǝ', 'F': 'Ⅎ', 'G': '⅁',
            'H': 'H', 'I': 'I', 'J': 'ſ', 'K': 'Ʞ', 'L': '˥', 'M': 'W', 'N': 'N',
            'O': 'O', 'P': 'Ԁ', 'Q': 'Q', 'R': 'ᴚ', 'S': 'S', 'T': '⊥', 'U': '∩',
            'V': 'Λ', 'W': 'M', 'X': 'X', 'Y': '⅄', 'Z': 'Z',
            '0': '0', '1': 'Ɩ', '2': 'ᄅ', '3': 'Ɛ', '4': 'ㄣ', '5': 'ϛ', '6': '9',
            '7': 'ㄥ', '8': '8', '9': '6', '.': '˙', ',': "'", '?': '¿', '!': '¡',
            ':': ':', ';': '؛', '"': '„', "'": ',', '(': ')', ')': '(', '[': ']', ']': '[',
            '{': '}', '}': '{', '<': '>', '>': '<', '_': '‾', '/': '\\', '\\': '/'
        }
        # Création du dictionnaire inverse pour le décodage
        # On inverse clé/valeur pour pouvoir revenir en arrière
        self.UNFLIP_DICT = {v: k for k, v in self.FLIP_DICT.items()}

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "text": ("STRING", {"multiline": True, "forceInput": True}),
                "operation": (["Flip (Obfuscate)", "Unflip (Restore)"], {"default": "Flip (Obfuscate)"}),
            }
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("flipped_text",)
    FUNCTION = "process_flip"
    CATEGORY = "Orion4D_SecretAgent/Obfuscation"

    def process_flip(self, text, operation):
        if not text:
            return ("",)

        if operation == "Flip (Obfuscate)":
            # 1. On inverse l'ordre de la chaîne (Reverse)
            # "Salut" -> "tulaS"
            reversed_text = text[::-1]
            
            # 2. On remplace chaque caractère par son équivalent retourné
            result_chars = []
            for char in reversed_text:
                # Si le char est dans le dict, on le remplace, sinon on le garde tel quel
                flipped_char = self.FLIP_DICT.get(char, char)
                result_chars.append(flipped_char)
            
            final_text = "".join(result_chars)

        else: # Unflip (Restore)
            # 1. On remplace les caractères retournés par les originaux
            restored_chars = []
            for char in text:
                # On utilise le dictionnaire inverse
                original_char = self.UNFLIP_DICT.get(char, char)
                restored_chars.append(original_char)
            
            # 2. On remet la chaîne dans le bon sens
            mapped_text = "".join(restored_chars)
            final_text = mapped_text[::-1]

        return (final_text,)

NODE_CLASS_MAPPINGS = {
    "OrionUnicodeFlip": OrionUnicodeFlip
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "OrionUnicodeFlip": "🙃 Orion Unicode Flip"
}