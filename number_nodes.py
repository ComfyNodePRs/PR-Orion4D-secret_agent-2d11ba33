import re

# ==============================================================================
# ENCODEUR : CHIFFRES -> LETTRES
# ==============================================================================
class NumberToFullText:
    """
    V3 : Convertit des chaînes de chiffres en toutes lettres.
    - Supporte jusqu'à 999 999 999.
    """
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "text_input": ("STRING", {"multiline": True, "forceInput": True, "default": "123.45"}),
                "language": (["Français", "English"], {"default": "Français"}),
                "mode": (["Standard", "Year (No 'Thousand')"], {"default": "Standard"}),
            }
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("full_text",)
    FUNCTION = "convert_text_numbers"
    CATEGORY = "Orion4D_SecretAgent/Text-Military"

    def convert_text_numbers(self, text_input, language, mode):
        sanitized_chars = []
        for char in text_input:
            if char.isdigit() or char in [".", ",", " ", "\n"]:
                sanitized_chars.append(char)
            else:
                sanitized_chars.append("0")
        
        sanitized_text = "".join(sanitized_chars)
        tokens = sanitized_text.replace("\n", " ").split(" ")
        converted_tokens = []
        
        for token in tokens:
            if not token: continue
            clean_token = token.replace(",", ".")
            try:
                float(clean_token)
                text_ver = self._convert_single_number(clean_token, language, mode)
                converted_tokens.append(text_ver)
            except ValueError:
                pass

        return (" ".join(converted_tokens),)

    def _convert_single_number(self, str_num, language, mode):
        if "." in str_num:
            parts = str_num.split(".")
            integer_str = parts[0]
            decimal_str = parts[1]
        else:
            integer_str = str_num
            decimal_str = ""

        if not integer_str: integer_str = "0"
        n = int(integer_str)
        text_int = ""

        if mode == "Year (No 'Thousand')" and 1000 < n < 3000 and language == "English":
            century = n // 100
            year = n % 100
            text_int = f"{self._int_to_en(century)} {self._int_to_en(year)}"
        else:
            text_int = self._int_to_fr(n) if language == "Français" else self._int_to_en(n)

        if decimal_str:
            sep = " virgule " if language == "Français" else " point "
            fr_digits = ["zéro", "un", "deux", "trois", "quatre", "cinq", "six", "sept", "huit", "neuf"]
            en_digits = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]
            target_map = fr_digits if language == "Français" else en_digits
            
            decimals_text_list = [target_map[int(d)] for d in decimal_str]
            text_dec = " ".join(decimals_text_list)
            return text_int + sep + text_dec
        else:
            return text_int

    def _int_to_fr(self, n):
        if n < 0: return "moins " + self._int_to_fr(-n)
        if n == 0: return "zéro"
        units = ["", "un", "deux", "trois", "quatre", "cinq", "six", "sept", "huit", "neuf"]
        teens = ["dix", "onze", "douze", "treize", "quatorze", "quinze", "seize", "dix-sept", "dix-huit", "dix-neuf"]
        tens = ["", "", "vingt", "trente", "quarante", "cinquante", "soixante", "soixante-dix", "quatre-vingts", "quatre-vingt-dix"]
        
        if n < 10: return units[n]
        if n < 20: return teens[n-10]
        if n < 100:
            t_digit = n // 10
            u_digit = n % 10
            if t_digit == 7: return f"soixante-{teens[u_digit] if u_digit < 10 else self._int_to_fr(10 + u_digit)}"
            if t_digit == 8: return f"quatre-vingts" if u_digit == 0 else f"quatre-vingt-{units[u_digit]}"
            if t_digit == 9: return f"quatre-vingt-{teens[u_digit] if u_digit < 10 else self._int_to_fr(10 + u_digit)}"
            base = tens[t_digit]
            return f"{base}-et-un" if u_digit == 1 else f"{base}-{units[u_digit]}" if u_digit > 0 else base
        if n < 1000:
            h = n // 100; r = n % 100
            base = "cent" if h == 1 else f"{units[h]} cents" if r == 0 else f"{units[h]} cent"
            return base if r == 0 else f"{base} {self._int_to_fr(r)}"
        if n < 1000000:
            t = n // 1000; r = n % 1000
            base = "mille" if t == 1 else f"{self._int_to_fr(t)} mille"
            return base if r == 0 else f"{base} {self._int_to_fr(r)}"
        if n < 1000000000:
            m = n // 1000000; r = n % 1000000
            base = "un million" if m == 1 else f"{self._int_to_fr(m)} millions"
            return base if r == 0 else f"{base} {self._int_to_fr(r)}"
        return str(n)

    def _int_to_en(self, n):
        if n < 0: return "minus " + self._int_to_en(-n)
        if n == 0: return "zero"
        units = ["", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", 
                 "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"]
        tens = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]
        if n < 20: return units[n]
        if n < 100:
            t = n // 10; u = n % 10
            return tens[t] if u == 0 else f"{tens[t]}-{units[u]}"
        if n < 1000:
            h = n // 100; r = n % 100
            base = f"{units[h]} hundred"
            return base if r == 0 else f"{base} {self._int_to_en(r)}"
        if n < 1000000:
            t = n // 1000; r = n % 1000
            base = f"{self._int_to_en(t)} thousand"
            return base if r == 0 else f"{base} {self._int_to_en(r)}"
        if n < 1000000000:
            m = n // 1000000; r = n % 1000000
            base = f"{self._int_to_en(m)} million"
            return base if r == 0 else f"{base} {self._int_to_en(r)}"
        return str(n)


# ==============================================================================
# DECODEUR : LETTRES -> CHIFFRES (FIX V5: Pluriels & "Trois")
# ==============================================================================
class FullTextToNumber:
    """
    Convertit du texte vers nombre.
    - Fix V5 : Support correct des mots finissant par 's' (Trois, Millions, Cents).
    """
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "full_text": ("STRING", {"multiline": True, "forceInput": True, "default": "un million deux"}),
                "language": (["Français", "English"], {"default": "Français"}),
            }
        }

    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("number_string", "log_status")
    FUNCTION = "convert_back_to_number"
    CATEGORY = "Orion4D_SecretAgent/Text-Military"

    def convert_back_to_number(self, full_text, language):
        # 0. Dictionnaires Étendus (Pluriels inclus)
        if language == "Français":
            word_map = {
                'zero': 0, 'zéro': 0, 'un': 1, 'une': 1, 'deux': 2, 'trois': 3, 'quatre': 4, 'cinq': 5,
                'six': 6, 'sept': 7, 'huit': 8, 'neuf': 9, 'dix': 10, 'onze': 11, 'douze': 12,
                'treize': 13, 'quatorze': 14, 'quinze': 15, 'seize': 16,
                'vingt': 20, 'trente': 30, 'quarante': 40, 'cinquante': 50, 'soixante': 60,
                'soixante-dix': 70, 
                'quatre-vingt': 80, 'quatre-vingts': 80, # Singulier et Pluriel
                'quatre-vingt-dix': 90,
            }
            # Multiplicateurs avec pluriels
            multipliers = {
                'cent': 100, 'cents': 100, 
                'mille': 1000, 
                'million': 1000000, 'millions': 1000000,
                'milliard': 1000000000, 'milliards': 1000000000
            }
            separators = ['virgule', 'point']
        else:
            word_map = {
                'zero': 0, 'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5,
                'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10, 'eleven': 11,
                'twelve': 12, 'thirteen': 13, 'fourteen': 14, 'fifteen': 15, 'sixteen': 16,
                'seventeen': 17, 'eighteen': 18, 'nineteen': 19,
                'twenty': 20, 'thirty': 30, 'forty': 40, 'fifty': 50, 'sixty': 60,
                'seventy': 70, 'eighty': 80, 'ninety': 90
            }
            multipliers = {
                'hundred': 100, 'thousand': 1000, 
                'million': 1000000, 'millions': 1000000,
                'billion': 1000000000, 'billions': 1000000000
            }
            separators = ['point', 'dot']

        # 1. Nettoyage Doux (Ne supprime plus les 's' finaux aveuglément)
        clean_txt = full_text.lower().replace("-", " ") 
        
        # 2. Séparation Entier / Décimal
        integer_part_words = []
        decimal_part_words = []
        is_decimal = False
        
        tokens = clean_txt.split()
        
        for token in tokens:
            if token in separators:
                is_decimal = True
                continue
            
            # Gestion basique des pluriels non gérés par le dict (ex: typo "milless")
            # Mais "trois" ne sera pas touché car il est dans le dict
            
            if is_decimal:
                decimal_part_words.append(token)
            else:
                integer_part_words.append(token)

        try:
            # 3. Parsing Partie Entière
            final_int = 0
            current_chunk = 0
            
            for word in integer_part_words:
                if word in word_map:
                    current_chunk += word_map[word]
                
                elif word in multipliers:
                    mult = multipliers[word]
                    
                    if mult == 100: # Cent / Hundred
                        current_chunk = (current_chunk if current_chunk > 0 else 1) * 100
                    
                    elif mult >= 1000: # Mille / Million
                        to_add = (current_chunk if current_chunk > 0 else 1) * mult
                        final_int += to_add
                        current_chunk = 0
                
                elif word == "et": continue 
                else:
                    return ("", f"❌ Erreur : Mot inconnu '{word}'")

            final_int += current_chunk 

            # 4. Parsing Partie Décimale
            final_dec_str = ""
            if decimal_part_words:
                for word in decimal_part_words:
                    if word in word_map and word_map[word] < 10:
                        final_dec_str += str(word_map[word])
                    else:
                        if word in word_map: final_dec_str += str(word_map[word])
                        else: return ("", f"❌ Erreur Décimale : Mot '{word}' invalide")
            
            result_str = str(final_int)
            if final_dec_str:
                result_str += "." + final_dec_str
            
            return (result_str, "✅ Succès")

        except Exception as e:
            return ("", f"❌ Exception critique : {str(e)}")

NODE_CLASS_MAPPINGS = {
    "NumberToFullText": NumberToFullText,
    "FullTextToNumber": FullTextToNumber
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "NumberToFullText": "🔢 Number to Full Text",
    "FullTextToNumber": "🔢 Full Text to Number"
}