import torch
import numpy as np
import scipy.signal

class TextToAFSK:
    """
    Encodeur AFSK V2.
    - Gestion intelligente des fréquences pour le 2400 bauds.
    - <= 1200 : Standard Bell 202 (1200/2200 Hz).
    - >= 2400 : Hautes fréquences (3000/5000 Hz) pour tenir la cadence.
    """
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "text": ("STRING", {"multiline": True, "default": "Orion4D Data Stream"}),
                "baud_rate": (["300 (Ultra Robust)", "600 (Balanced)", "1200 (Fast)", "2400 (Turbo)", "4800 (Experimental)"], {"default": "300 (Ultra Robust)"}),
                "sample_rate": ("INT", {"default": 44100, "min": 8000, "max": 48000}),
                "volume": ("FLOAT", {"default": 0.8, "min": 0.1, "max": 1.0}),
            }
        }

    RETURN_TYPES = ("AUDIO",)
    RETURN_NAMES = ("modem_audio",)
    FUNCTION = "encode_afsk"
    CATEGORY = "Orion4D_SecretAgent/Audio/AFSK"

    def encode_afsk(self, text, baud_rate, sample_rate, volume):
        baud = int(baud_rate.split(" ")[0])
        
        # --- LOGIQUE DE FREQUENCE ---
        if baud >= 2400:
            # Mode Haute Vitesse : Il faut des ondes courtes pour entrer dans des bits courts
            space_freq = 3000.0 # 0
            mark_freq = 5000.0  # 1
        else:
            # Mode Standard (Bell 202)
            mark_freq = 1200.0  # 1
            space_freq = 2200.0 # 0

        # Protocole Série 8N1
        bits = []
        # Preamble (Sync)
        preamble_bits = int(baud * 0.5) 
        bits.extend([1] * preamble_bits)
        
        data_bytes = text.encode('utf-8', 'ignore')
        
        for byte in data_bytes:
            bits.append(0) # Start
            for i in range(8):
                bit = (byte >> i) & 1
                bits.append(bit)
            bits.append(1) # Stop
            
        bits.extend([1] * 20) # Tail
        
        # Génération
        samples_per_bit = int(sample_rate / baud)
        total_samples = len(bits) * samples_per_bit
        
        # Matrice de fréquences
        freqs = np.zeros(total_samples)
        for i, bit in enumerate(bits):
            start = i * samples_per_bit
            end = start + samples_per_bit
            f = mark_freq if bit == 1 else space_freq
            freqs[start:end] = f
            
        # Intégration Phase continue
        phases = 2 * np.pi * np.cumsum(freqs) / sample_rate
        audio_data = np.sin(phases) * volume
        
        audio_tensor = torch.from_numpy(audio_data.astype(np.float32)).unsqueeze(0).unsqueeze(0)
        return ({"waveform": audio_tensor, "sample_rate": sample_rate},)


class AFSKToText:
    """
    Décodeur AFSK V2.
    S'adapte automatiquement aux fréquences hautes du 2400 bauds.
    """
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "audio": ("AUDIO",),
                "baud_rate": (["300", "600", "1200", "2400", "4800"], {"default": "300"}),
            }
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("decoded_text",)
    FUNCTION = "decode_afsk"
    CATEGORY = "Orion4D_SecretAgent/Audio/AFSK"

    def decode_afsk(self, audio, baud_rate):
        waveform = audio['waveform']
        sample_rate = audio['sample_rate']
        if waveform.dim() == 3: waveform = waveform[0]
        if waveform.shape[0] > 1: waveform = torch.mean(waveform, dim=0)
        else: waveform = waveform.squeeze(0)
            
        signal = waveform.cpu().numpy()
        baud = int(baud_rate)
        
        # --- CONFIGURATION FILTRES ---
        if baud >= 2400:
            # Filtres pour le mode Turbo (3000/5000)
            # Space (0) = 3000 -> Filtre 2500-3500
            space_low, space_high = 2500, 3500
            # Mark (1) = 5000 -> Filtre 4500-5500
            mark_low, mark_high = 4500, 5500
        else:
            # Filtres Standards (1200/2200)
            # Mark (1) = 1200
            mark_low, mark_high = 900, 1500
            # Space (0) = 2200
            space_low, space_high = 1900, 2500
        
        # Fonction Filtre
        def butter_bandpass_filter(data, lowcut, highcut, fs, order=3):
            nyq = 0.5 * fs
            low = lowcut / nyq
            high = highcut / nyq
            if high >= 1.0: high = 0.99 # Sécurité Nyquist
            b, a = scipy.signal.butter(order, [low, high], btype='band')
            return scipy.signal.lfilter(b, a, data)

        # Application
        try:
            sig_mark = butter_bandpass_filter(signal, mark_low, mark_high, sample_rate)
            sig_space = butter_bandpass_filter(signal, space_low, space_high, sample_rate)
        except Exception as e:
            return (f"Erreur Filtre (Sample rate trop bas pour 2400 bauds ?): {e}",)
        
        # Enveloppe
        env_mark = np.abs(scipy.signal.hilbert(sig_mark))
        env_space = np.abs(scipy.signal.hilbert(sig_space))
        
        # Lissage
        window_size = max(1, int(sample_rate / baud / 2))
        env_mark = np.convolve(env_mark, np.ones(window_size)/window_size, mode='same')
        env_space = np.convolve(env_space, np.ones(window_size)/window_size, mode='same')
        
        # Décision
        binary_signal = (env_mark > env_space).astype(int)
        
        # UART Decoding
        samples_per_bit = int(sample_rate / baud)
        decoded_bytes = []
        i = 0
        
        while i < len(binary_signal) - samples_per_bit * 9:
            if binary_signal[i] == 0: # Start bit
                center = i + (samples_per_bit // 2)
                if binary_signal[center] == 0:
                    current_byte = 0
                    sample_idx = center + samples_per_bit
                    valid = True
                    for bit_idx in range(8):
                        if sample_idx >= len(binary_signal): 
                            valid = False; break
                        bit_val = binary_signal[sample_idx]
                        current_byte |= (bit_val << bit_idx)
                        sample_idx += samples_per_bit
                    
                    if valid:
                        decoded_bytes.append(current_byte)
                        i = sample_idx # Jump to stop bit
                    else:
                        i += 1
                else:
                    i += 1
            else:
                i += 1
                
        try:
            full_text = bytes(decoded_bytes).decode('utf-8', errors='ignore')
            return (full_text,)
        except Exception as e:
            return (f"Decoding Error: {e}",)

NODE_CLASS_MAPPINGS = {
    "TextToAFSK": TextToAFSK,
    "AFSKToText": AFSKToText
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "TextToAFSK": "📠 Text to Audio Modem (AFSK Turbo)",
    "AFSKToText": "📠 Audio Modem to Text (AFSK Decoder)"
}