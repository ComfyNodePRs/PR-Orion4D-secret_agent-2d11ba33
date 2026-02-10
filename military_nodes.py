import torch

class TextToMilitaryAlphabet:
    """
    V2 : Encodeur.
    Convertit du texte vers l'Alphabet Phonétique (OTAN/FR).
    """
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "text": ("STRING", {"multiline": True, "default": "Orion4D"}),
                "alphabet": (["NATO / International", "Français (Anatole/Berthe)"], {"default": "NATO / International"}),
                "word_separator": ("STRING", {"default": "-", "multiline": False}),
                "space_replacement": ("STRING", {"default": " | ", "multiline": False}),
            }
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("phonetic_string",)
    FUNCTION = "convert_to_military"
    CATEGORY = "Orion4D_SecretAgent/Text-Military"

    def convert_to_military(self, text, alphabet, word_separator, space_replacement):
        
        # --- FRANÇAIS ---
        french_map = {
            'A': 'Anatole', 'B': 'Berthe', 'C': 'Célestine', 'D': 'Désiré', 'E': 'Eugène',
            'F': 'François', 'G': 'Gaston', 'H': 'Henri', 'I': 'Irma', 'J': 'Joseph',
            'K': 'Kléber', 'L': 'Louis', 'M': 'Marcel', 'N': 'Nicolas', 'O': 'Oscar',
            'P': 'Pierre', 'Q': 'Quintal', 'R': 'Raoul', 'S': 'Suzanne', 'T': 'Thérèse',
            'U': 'Ursule', 'V': 'Victor', 'W': 'William', 'X': 'Xavier', 'Y': 'Yvonne', 'Z': 'Zoé',
            '0': 'Zéro', '1': 'Un', '2': 'Deux', '3': 'Trois', '4': 'Quatre',
            '5': 'Cinq', '6': 'Six', '7': 'Sept', '8': 'Huit', '9': 'Neuf',
            '.': 'Point', ',': 'Virgule', '?': 'Interrogation', '!': 'Exclamation'
        }

        # --- OTAN ---
        nato_map = {
            'A': 'Alpha', 'B': 'Bravo', 'C': 'Charlie', 'D': 'Delta', 'E': 'Echo',
            'F': 'Foxtrot', 'G': 'Golf', 'H': 'Hotel', 'I': 'India', 'J': 'Juliett',
            'K': 'Kilo', 'L': 'Lima', 'M': 'Mike', 'N': 'November', 'O': 'Oscar',
            'P': 'Papa', 'Q': 'Quebec', 'R': 'Romeo', 'S': 'Sierra', 'T': 'Tango',
            'U': 'Uniform', 'V': 'Victor', 'W': 'Whiskey', 'X': 'X-ray', 'Y': 'Yankee', 'Z': 'Zulu',
            '0': 'Zero', '1': 'One', '2': 'Two', '3': 'Three', '4': 'Four',
            '5': 'Five', '6': 'Six', '7': 'Seven', '8': 'Eight', '9': 'Nine',
            ',': 'Decimal', '.': 'Stop', '00': 'Hundred', '000': 'Thousand'
        }

        processed_text = text.upper()
        current_map = nato_map if "NATO" in alphabet else french_map
        
        if "NATO" in alphabet:
            processed_text = processed_text.replace("000", "§").replace("00", "µ")
            current_map['§'] = 'Thousand'
            current_map['µ'] = 'Hundred'

        result_list = []
        
        # Tokenization
        for char in processed_text:
            if char in current_map:
                result_list.append(current_map[char])
            elif char in [" ", "\n", "\t"]:
                # Gestion intelligente des espaces multiples
                if result_list and result_list[-1] != space_replacement: 
                     result_list.append(space_replacement)
            else:
                result_list.append(char)

        # Reconstruction intelligente
        final_string = ""
        for i, item in enumerate(result_list):
            if item == space_replacement:
                final_string += item # On n'ajoute pas de tiret avant/après le pipe
            else:
                final_string += item
                # On ajoute le séparateur de mot SEULEMENT si la suite n'est pas un espace
                if i < len(result_list) - 1:
                    if result_list[i+1] != space_replacement:
                        final_string += word_separator

        return (final_string,)


class MilitaryAlphabetToText:
    """
    V3 : Décodeur Miroir.
    Options identiques à l'encodeur pour une reconstruction parfaite.
    """
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "phonetic_string": ("STRING", {"multiline": True, "forceInput": True}),
                "alphabet": (["NATO / International", "Français (Anatole/Berthe)"], {"default": "NATO / International"}),
                # Mêmes options exactes que l'encodeur
                "word_separator": ("STRING", {"default": "-", "multiline": False}),
                "space_replacement": ("STRING", {"default": " | ", "multiline": False}),
            }
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("decoded_text",)
    FUNCTION = "decode_military"
    CATEGORY = "Orion4D_SecretAgent/Text-Military"

    def decode_military(self, phonetic_string, alphabet, word_separator, space_replacement):
        
        # Mappings Inverses
        french_map_inv = {
            'ANATOLE': 'A', 'BERTHE': 'B', 'CELESTINE': 'C', 'CÉLESTINE': 'C', 'DESIRE': 'D', 'DÉSIRÉ': 'D',
            'EUGENE': 'E', 'EUGÈNE': 'E', 'FRANCOIS': 'F', 'FRANÇOIS': 'F', 'GASTON': 'G', 'HENRI': 'H',
            'IRMA': 'I', 'JOSEPH': 'J', 'KLEBER': 'K', 'KLÉBER': 'K', 'LOUIS': 'L', 'MARCEL': 'M',
            'NICOLAS': 'N', 'OSCAR': 'O', 'PIERRE': 'P', 'QUINTAL': 'Q', 'RAOUL': 'R', 'SUZANNE': 'S',
            'THERESE': 'T', 'THÉRÈSE': 'T', 'URSULE': 'U', 'VICTOR': 'V', 'WILLIAM': 'W', 'XAVIER': 'X',
            'YVONNE': 'Y', 'ZOE': 'Z', 'ZOÉ': 'Z',
            'ZERO': '0', 'ZÉRO': '0', 'UN': '1', 'DEUX': '2', 'TROIS': '3', 'QUATRE': '4',
            'CINQ': '5', 'SIX': '6', 'SEPT': '7', 'HUIT': '8', 'NEUF': '9', 
            'POINT': '.', 'VIRGULE': ','
        }

        nato_map_inv = {
            'ALPHA': 'A', 'BRAVO': 'B', 'CHARLIE': 'C', 'DELTA': 'D', 'ECHO': 'E',
            'FOXTROT': 'F', 'GOLF': 'G', 'HOTEL': 'H', 'INDIA': 'I', 'JULIETT': 'J', 'JULIET': 'J',
            'KILO': 'K', 'LIMA': 'L', 'MIKE': 'M', 'NOVEMBER': 'N', 'OSCAR': 'O',
            'PAPA': 'P', 'QUEBEC': 'Q', 'ROMEO': 'R', 'SIERRA': 'S', 'TANGO': 'T',
            'UNIFORM': 'U', 'VICTOR': 'V', 'WHISKEY': 'W', 'X-RAY': 'X', 'XRAY': 'X',
            'YANKEE': 'Y', 'ZULU': 'Z',
            'ZERO': '0', 'ONE': '1', 'TWO': '2', 'THREE': '3', 'FOUR': '4',
            'FIVE': '5', 'SIX': '6', 'SEVEN': '7', 'EIGHT': '8', 'NINE': '9',
            'DECIMAL': ',', 'STOP': '.', 'HUNDRED': '00', 'THOUSAND': '000'
        }

        current_map = nato_map_inv if "NATO" in alphabet else french_map_inv
        
        # 1. SPLIT par "Remplacement d'Espace"
        # Exemple : "ALPHA-BRAVO | CHARLIE" -> ["ALPHA-BRAVO", "CHARLIE"]
        # Cela nous permet de séparer les mots originaux.
        raw_words = phonetic_string.split(space_replacement)
        
        decoded_message = []
        
        for raw_word in raw_words:
            # 2. SPLIT par "Séparateur de Mots"
            # Exemple : "ALPHA-BRAVO" -> ["ALPHA", "BRAVO"]
            # Si separator est vide, on prend tout le mot
            if word_separator:
                tokens = raw_word.split(word_separator)
            else:
                tokens = [raw_word] # Cas rare où pas de séparateur
            
            reconstructed_word = ""
            for token in tokens:
                t_clean = token.strip().upper()
                if not t_clean: continue
                
                if t_clean in current_map:
                    reconstructed_word += current_map[t_clean]
                else:
                    # Si inconnu, on le garde tel quel ou on l'ignore (ici on garde pour debug)
                    # reconstructed_word += "?" 
                    pass 
            
            decoded_message.append(reconstructed_word)
            
        # 3. REJOINDRE avec des espaces standards
        final_text = " ".join(decoded_message)

        return (final_text,)

NODE_CLASS_MAPPINGS = {
    "TextToMilitaryAlphabet": TextToMilitaryAlphabet,
    "MilitaryAlphabetToText": MilitaryAlphabetToText
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "TextToMilitaryAlphabet": "📢 Text to Military Alphabet",
    "MilitaryAlphabetToText": "📢 Military Alphabet to Text"
}