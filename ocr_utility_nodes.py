import torch
import numpy as np
import re
from PIL import Image, ImageDraw, ImageFont, ImageOps

try:
    import pytesseract
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False

class OrionTextToImage:
    """
    Générateur d'images de texte (V9).
    - Auto-Trim : Nettoie les espaces vides finaux.
    - Wrapping : Coupe les mots trop longs.
    """
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "text": ("STRING", {"multiline": True, "forceInput": True}),
                "width": ("INT", {"default": 1024, "min": 256, "max": 8192}),
                "height": ("INT", {"default": 1024, "min": 256, "max": 8192}),
                "font_size": ("INT", {"default": 28, "min": 10, "max": 200}), # Augmenté défaut
                "font_type": (["Sans-Serif (Arial)", "Monospace (Courier)"], {"default": "Monospace (Courier)"}),
                "margin": ("INT", {"default": 40, "min": 10, "max": 200}),
            }
        }

    RETURN_TYPES = ("IMAGE", "STRING")
    RETURN_NAMES = ("image", "status_log")
    FUNCTION = "generate_text_image"
    CATEGORY = "Orion4D_SecretAgent/OCR-Utilities"

    def generate_text_image(self, text, width, height, font_size, font_type, margin):
        # Nettoyage des lignes vides finales qui causent des faux positifs "Truncated"
        text = text.rstrip()
        
        img = Image.new('RGB', (width, height), color='white')
        draw = ImageDraw.Draw(img)
        
        # Sélection Police
        font = None
        if "Monospace" in font_type:
            monos = ["consola.ttf", "cour.ttf", "Courier New.ttf", "DejaVuSansMono.ttf", "lucon.ttf"]
            for f_name in monos:
                try: font = ImageFont.truetype(f_name, font_size); break
                except: continue
        else:
            sans = ["arial.ttf", "DejaVuSans.ttf", "seguiemj.ttf"]
            for f_name in sans:
                try: font = ImageFont.truetype(f_name, font_size); break
                except: continue
        if font is None: font = ImageFont.load_default()

        # Wrapping Logic
        max_line_width = width - (2 * margin)
        lines = []
        
        for paragraph in text.split('\n'):
            words = paragraph.split(' ')
            current_line = []
            for word in words:
                word_len = font.getlength(word)
                if word_len > max_line_width:
                    if current_line:
                        lines.append(' '.join(current_line))
                        current_line = []
                    sub_word = ""
                    for char in word:
                        if font.getlength(sub_word + char) <= max_line_width:
                            sub_word += char
                        else:
                            lines.append(sub_word)
                            sub_word = char
                    if sub_word: current_line = [sub_word]
                else:
                    test_line = ' '.join(current_line + [word])
                    if font.getlength(test_line) <= max_line_width:
                        current_line.append(word)
                    else:
                        lines.append(' '.join(current_line))
                        current_line = [word]
            if current_line: lines.append(' '.join(current_line))
        
        bbox = font.getbbox("Ay") 
        line_height = (bbox[3] - bbox[1]) + int(font_size * 0.5)
        
        y_text = margin
        lines_written = 0
        is_truncated = False
        
        for line in lines:
            if y_text + line_height > height - margin:
                is_truncated = True
                break
            draw.text((margin, y_text), line, font=font, fill="black")
            y_text += line_height
            lines_written += 1

        img_np = np.array(img).astype(np.float32) / 255.0
        
        # Log intelligent
        if is_truncated:
            status = f"⚠️ TRUNCATED (Manque {len(lines)-lines_written} lignes)\nAugmentez la hauteur ou réduisez la police."
        else:
            status = f"✅ FIT PERFECTLY ({lines_written} lignes)."
        
        return (torch.from_numpy(img_np).unsqueeze(0), status)


class OrionSimpleOCR:
    """
    Lecteur OCR V9.
    """
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": ("IMAGE",),
                "language": (["eng", "fra", "eng+fra"], {"default": "eng"}),
                "whitelist_mode": (["All Characters", "Numeric Only (0-9)"], {"default": "All Characters"}),
                # Clarification des options
                "format_output": (["Raw (Keep Linebreaks)", "Merge Lines (Add Space)", "Merge Hash (No Space)"], {"default": "Merge Lines (Add Space)"}),
            }
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("detected_text",)
    FUNCTION = "read_text"
    CATEGORY = "Orion4D_SecretAgent/OCR-Utilities"

    def read_text(self, image, language, whitelist_mode, format_output):
        if not OCR_AVAILABLE: return ("❌ ERREUR: 'pytesseract' manquant.",)

        img_tensor = image[0]
        i_255 = 255. * img_tensor.cpu().numpy()
        pil_img = Image.fromarray(np.clip(i_255, 0, 255).astype(np.uint8))
        
        # Binarisation
        pil_img = pil_img.convert('L')
        pil_img = pil_img.point(lambda x: 0 if x < 140 else 255, '1')

        try:
            custom_config = r'--oem 3 --psm 6'
            if whitelist_mode == "Numeric Only (0-9)":
                custom_config += r' -c tessedit_char_whitelist=0123456789'
            
            text = pytesseract.image_to_string(pil_img, lang=language, config=custom_config)
            
            # Post-Processing Sauts de Ligne
            if format_output == "Merge Lines (Add Space)":
                # Idéal pour du texte humain: remplace \n par Espace
                text = text.replace('\n', ' ').replace('\r', ' ')
                text = re.sub(' +', ' ', text)
                
            elif format_output == "Merge Hash (No Space)":
                # Idéal pour Base64/Hex: colle tout
                text = text.replace('\n', '').replace('\r', '').replace(' ', '')

            return (text.strip(),)
            
        except Exception as e:
            # Fallback
            if "parameter" in str(e):
                text = pytesseract.image_to_string(pil_img, lang=language, config=r'--oem 3 --psm 6')
                return (text.strip(),)
            return (f"❌ Erreur: {e}",)


class OrionTextComparator:
    """
    Comparateur de texte V9 (Visual Diff).
    """
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "text_a": ("STRING", {"multiline": True, "forceInput": True}),
                "text_b": ("STRING", {"multiline": True, "forceInput": True}),
                "mode": (["Strict", "Ignore Whitespaces"], {"default": "Strict"}),
            }
        }
    RETURN_TYPES = ("STRING", "BOOLEAN")
    RETURN_NAMES = ("diff_report", "match")
    FUNCTION = "compare"
    CATEGORY = "Orion4D_SecretAgent/OCR-Utilities"

    def compare(self, text_a, text_b, mode):
        ca, cb = text_a, text_b
        if mode == "Ignore Whitespaces":
            ca = re.sub(r'\s+', '', ca)
            cb = re.sub(r'\s+', '', cb)
        
        if ca == cb: return (f"✅ MATCH (Len: {len(ca)})", True)
        
        # Recherche première différence
        limit = min(len(ca), len(cb))
        diff_idx = -1
        for i in range(limit):
            if ca[i] != cb[i]:
                diff_idx = i
                break
        
        if diff_idx == -1:
            return (f"❌ LENGTH MISMATCH\nA: {len(ca)} chars\nB: {len(cb)} chars\n(Prefix matches)", False)
        
        # Contexte visuel (10 chars avant, 10 chars après)
        start = max(0, diff_idx - 10)
        end = min(limit, diff_idx + 10)
        
        ctx_a = ca[start:end].replace('\n', '↵')
        ctx_b = cb[start:end].replace('\n', '↵')
        pointer = " " * (diff_idx - start) + "^"
        
        report = f"❌ MISMATCH at index {diff_idx}\n"
        report += f"A: ...{ctx_a}...\n"
        report += f"B: ...{ctx_b}...\n"
        report += f"      {pointer} (Diff starts here)"
        
        return (report, False)

NODE_CLASS_MAPPINGS = {
    "OrionTextToImage": OrionTextToImage,
    "OrionSimpleOCR": OrionSimpleOCR,
    "OrionTextComparator": OrionTextComparator
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "OrionTextToImage": "📄 Text to Image",
    "OrionSimpleOCR": "👁️ Simple OCR",
    "OrionTextComparator": "⚖️ Text Comparator"
}