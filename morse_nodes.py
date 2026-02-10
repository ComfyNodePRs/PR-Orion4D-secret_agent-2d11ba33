import torch
import numpy as np
import unicodedata

# --- Dictionnaire Morse International Étendu (V4) ---
MORSE_CODE_DICT = {
    'A': '.-', 'B': '-...', 'C': '-.-.', 'D': '-..', 'E': '.', 'F': '..-.',
    'G': '--.', 'H': '....', 'I': '..', 'J': '.---', 'K': '-.-', 'L': '.-..',
    'M': '--', 'N': '-.', 'O': '---', 'P': '.--.', 'Q': '--.-', 'R': '.-.',
    'S': '...', 'T': '-', 'U': '..-', 'V': '...-', 'W': '.--', 'X': '-..-',
    'Y': '-.--', 'Z': '--..',
    '1': '.----', '2': '..---', '3': '...--', '4': '....-', '5': '.....',
    '6': '-....', '7': '--...', '8': '---..', '9': '----.', '0': '-----',
    'À': '.--.-', 'Å': '.--.-', 'Ä': '.-.-', 'Æ': '.-.-', 'Ç': '-.-..',
    'É': '..-..', 'È': '.-..-', 'Ê': '-..-', 'Ö': '---.', 'Ü': '..--',
    '.': '.-.-.-', ',': '--..--', '?': '..--..', "'": '.----.', '!': '-.-.--',
    '/': '-..-.', '(': '-.--.', ')': '-.--.-', '&': '.-...', ':': '---...',
    ';': '-.-.-.', '=': '-...-', '+': '.-.-.', '-': '-....-', '_': '..--.-',
    '"': '.-..-.', '$': '...-..-', '@': '.--.-.', ' ': '/'
}

REVERSE_MORSE_DICT = {v: k for k, v in MORSE_CODE_DICT.items()}

def remove_accents(input_str):
    nfkd_form = unicodedata.normalize('NFKD', input_str)
    return "".join([c for c in nfkd_form if not unicodedata.combining(c)])

class TextToMorse:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "text": ("STRING", {"multiline": True, "default": "SOS"}),
                "compact_binary_mode": ("BOOLEAN", {"default": False}),
            }
        }
    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("morse_code",)
    FUNCTION = "encode"
    CATEGORY = "Orion4D_SecretAgent/Audio/Morse"
    
    def encode(self, text, compact_binary_mode):
        if compact_binary_mode:
            morse_output = ""
            for char in text:
                if char == '0': morse_output += "."
                elif char == '1': morse_output += "-"
                elif char == ' ' or char == '\n': morse_output += " / "
            return (morse_output.strip(),)

        clean_text = text.upper()
        morse_list = []
        for char in clean_text:
            if char in MORSE_CODE_DICT:
                morse_list.append(MORSE_CODE_DICT[char])
            elif char == ' ':
                morse_list.append('/') 
            elif char == '\n':
                morse_list.append('/')
            else:
                normalized = unicodedata.normalize('NFKD', char).encode('ASCII', 'ignore').decode('utf-8')
                if normalized in MORSE_CODE_DICT:
                    morse_list.append(MORSE_CODE_DICT[normalized])
        
        return (" ".join(morse_list),)


class MorseToText:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "morse_code": ("STRING", {"multiline": True, "default": "... --- ..."}),
                "compact_binary_mode": ("BOOLEAN", {"default": False}),
            }
        }
    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("text",)
    FUNCTION = "decode"
    CATEGORY = "Orion4D_SecretAgent/Audio/Morse"
    
    def decode(self, morse_code, compact_binary_mode):
        if compact_binary_mode:
            binary_output = ""
            clean_code = morse_code.replace(' / ', ' ').replace('/', ' ')
            for char in clean_code:
                if char == '.': binary_output += "0"
                elif char == '-' or char == '_': binary_output += "1"
                elif char == ' ': binary_output += " "
            return (binary_output.strip(),)

        morse_code = morse_code.replace('_', '-') 
        clean_code = morse_code.replace(' / ', ' # ').replace('/', ' # ')
        words = clean_code.split('#')
        decoded_message = []
        for word in words:
            decoded_word = []
            chars = word.strip().split(' ')
            for char in chars:
                if char in REVERSE_MORSE_DICT:
                    decoded_word.append(REVERSE_MORSE_DICT[char])
            decoded_message.append("".join(decoded_word))
        return (" ".join(decoded_message),)


class MorseToAudio:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "morse_code": ("STRING", {"multiline": True, "default": "... --- ..."}),
                "frequency": ("INT", {"default": 600, "min": 200, "max": 2000}), 
                "wpm": ("INT", {"default": 20, "min": 5, "max": 100}), 
                "sample_rate": ("INT", {"default": 44100, "min": 8000, "max": 48000}),
                "volume": ("FLOAT", {"default": 0.5, "min": 0.1, "max": 1.0}),
            }
        }
    RETURN_TYPES = ("AUDIO",)
    RETURN_NAMES = ("audio_data",)
    FUNCTION = "generate_audio"
    CATEGORY = "Orion4D_SecretAgent/Audio/Morse"

    def generate_audio(self, morse_code, frequency, wpm, sample_rate, volume):
        dot_duration = 1.2 / wpm
        t_dot = dot_duration
        t_dash = dot_duration * 3
        t_gap_symbol = dot_duration * 1
        t_gap_letter = dot_duration * 3
        t_gap_word = dot_duration * 7
        
        def make_tone(duration):
            num_samples = int(duration * sample_rate)
            t = np.linspace(0, duration, num_samples, endpoint=False)
            waveform = np.sin(2 * np.pi * frequency * t)
            fade_len = min(100, num_samples // 2)
            if fade_len > 0:
                waveform[:fade_len] *= np.linspace(0, 1, fade_len)
                waveform[-fade_len:] *= np.linspace(1, 0, fade_len)
            return waveform * volume

        def make_silence(duration):
            num_samples = int(duration * sample_rate)
            return np.zeros(num_samples)

        audio_parts = []
        morse_code = morse_code.strip()
        last_was_symbol = False
        
        i = 0
        while i < len(morse_code):
            char = morse_code[i]
            if char == '.':
                if last_was_symbol: audio_parts.append(make_silence(t_gap_symbol))
                audio_parts.append(make_tone(t_dot))
                last_was_symbol = True
            elif char == '-' or char == '_':
                if last_was_symbol: audio_parts.append(make_silence(t_gap_symbol))
                audio_parts.append(make_tone(t_dash))
                last_was_symbol = True
            elif char == ' ':
                audio_parts.append(make_silence(t_gap_letter))
                last_was_symbol = False
            elif char == '/':
                audio_parts.append(make_silence(t_gap_word))
                last_was_symbol = False
            i += 1
            
        if not audio_parts: full_audio = np.zeros(sample_rate)
        else: full_audio = np.concatenate(audio_parts)
            
        tensor_audio = torch.from_numpy(full_audio).float().unsqueeze(0).unsqueeze(0) 
        return ({"waveform": tensor_audio, "sample_rate": sample_rate},)


class AudioToMorse:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "audio": ("AUDIO",),
                "threshold": ("FLOAT", {"default": 0.2, "min": 0.01, "max": 0.9, "step": 0.05}),
                "smooth_window": ("INT", {"default": 100, "min": 1, "max": 1000}),
            },
            "optional": {
                # 0 = Auto-Calibration (Défaut)
                # >0 = Force la vitesse (ex: 20 WPM)
                "manual_wpm": ("INT", {"default": 0, "min": 0, "max": 100}), 
            }
        }
    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("decoded_text", "raw_morse")
    FUNCTION = "analyze_audio"
    CATEGORY = "Orion4D_SecretAgent/Audio/Morse"

    def analyze_audio(self, audio, threshold, smooth_window, manual_wpm=0):
        waveform = audio['waveform']
        sample_rate = audio['sample_rate']
        
        if waveform.dim() == 3: sig = waveform[0, 0, :].cpu().numpy()
        else: sig = waveform.cpu().numpy()

        # Enveloppe & Seuillage
        abs_sig = np.abs(sig)
        kernel = np.ones(smooth_window) / smooth_window
        envelope = np.convolve(abs_sig, kernel, mode='same')
        
        if np.max(envelope) > 0: envelope /= np.max(envelope)
        binary_sig = envelope > threshold
        
        changes = np.diff(binary_sig.astype(int))
        change_indices = np.where(changes != 0)[0]
        
        if len(change_indices) == 0: return ("", "")

        durations = np.diff(change_indices)
        current_state = binary_sig[change_indices[0]] 
        
        sequence = [] 
        on_durations = []
        for dur in durations:
            # Filtre de bruit minimum (5ms)
            if dur > sample_rate * 0.005: 
                current_state = not current_state
                sequence.append((current_state, dur))
                if current_state: on_durations.append(dur)

        if not on_durations: return ("Signal faible", "")

        # --- LOGIQUE DE CALIBRATION ---
        if manual_wpm > 0:
            # Mode Manuel : On calcule mathématiquement la durée d'un point
            # Dot duration = 1.2 / WPM
            dot_ref = (1.2 / manual_wpm) * sample_rate
        else:
            # Mode Auto : On devine via les centiles (Peut échouer sur des nombres)
            on_durations.sort()
            dot_ref = np.percentile(on_durations, 33)

        # Seuils
        dash_threshold = dot_ref * 2.0
        word_gap_threshold = dot_ref * 5.0
        letter_gap_threshold = dot_ref * 2.0
        
        morse_str = ""
        for is_on, dur in sequence:
            if is_on:
                if dur > dash_threshold: morse_str += "-"
                else: morse_str += "."
            else:
                if dur > word_gap_threshold: morse_str += " / "
                elif dur > letter_gap_threshold: morse_str += " "
        
        # Décodage Texte pour preview
        try:
            decoder = MorseToText()
            decoded_text = decoder.decode(morse_str, False)[0]
        except:
            decoded_text = "???"

        return (decoded_text, morse_str)


NODE_CLASS_MAPPINGS = {
    "TextToMorse": TextToMorse,
    "MorseToText": MorseToText,
    "MorseToAudio": MorseToAudio,
    "AudioToMorse": AudioToMorse,
}
NODE_DISPLAY_NAME_MAPPINGS = {
    "TextToMorse": "📡 Text to Morse",
    "MorseToText": "📡 Morse to Text",
    "MorseToAudio": "🔊 Morse to Audio",
    "AudioToMorse": "👂 Audio to Morse",
}