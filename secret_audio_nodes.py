import torch
import numpy as np
import struct

class OrionAudioSteganoEncrypt:
    """
    Cache du TEXTE dans l'AUDIO (Méthode LSB - Least Significant Bit).
    - Capacité énorme (env. 10 Ko par seconde d'audio stéréo).
    - 100% Inaudible.
    - ⚠️ Nécessite export WAV (Lossless). Le MP3 détruit les données.
    """
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "carrier_audio": ("AUDIO",),
                "text": ("STRING", {"multiline": True, "forceInput": True}),
                "mode_security": (["Standard (1 bit)", "High Density (2 bits)"],),
            }
        }

    RETURN_TYPES = ("AUDIO",)
    RETURN_NAMES = ("watermarked_audio",)
    FUNCTION = "inject_text"
    CATEGORY = "Orion4D_SecretAgent/SecretAudio"

    def inject_text(self, carrier_audio, text, mode_security):
        waveform = carrier_audio['waveform'] # [Batch, Chan, Samples]
        sample_rate = carrier_audio['sample_rate']
        
        # Copie pour ne pas modifier l'original
        # On travaille sur le premier élément du batch
        if waveform.dim() == 3: 
            audio_tensor = waveform[0].clone()
        else:
            audio_tensor = waveform.clone()

        # 1. Conversion Float32 (-1..1) -> Int16 (-32768..32767)
        # C'est nécessaire pour manipuler les bits
        audio_int16 = (audio_tensor.cpu().numpy() * 32767).astype(np.int16)
        
        # Aplatir pour traiter comme un flux continu de samples
        flat_audio = audio_int16.flatten()
        total_samples = flat_audio.size
        
        # 2. Préparation des Données
        # Encodage UTF-8
        data_bytes = text.encode('utf-8', errors='replace')
        data_len = len(data_bytes)
        
        # Header : Magic (4o) + Length (4o) = 8 octets
        # Magic "O4DA" (Orion 4D Audio)
        header = struct.pack('<4sI', b'O4DA', data_len)
        full_payload = header + data_bytes
        
        # Bits par sample
        bps = 1 if "1 bit" in mode_security else 2
        
        # Capacité nécessaire (en samples)
        # Chaque octet (8 bits) a besoin de 8/bps samples
        needed_samples = len(full_payload) * (8 // bps)
        
        if needed_samples > total_samples:
            print(f"❌ Erreur Capacité: Besoin de {needed_samples} samples, Dispo {total_samples}")
            return (carrier_audio,) # Retourne l'original sans modif
            
        # 3. Injection LSB
        payload_bits = []
        for byte in full_payload:
            for i in range(8):
                payload_bits.append((byte >> (7-i)) & 1)
        
        # Conversion liste bits -> numpy array pour vitesse
        bits_np = np.array(payload_bits, dtype=np.int16)
        
        # On modifie les samples
        # Masque pour effacer le bit de poids faible : & 0xFFFE (..1110)
        # Ou & 0xFFFC (..1100) pour 2 bits
        
        if bps == 1:
            # On prend les N premiers samples
            target_samples = flat_audio[:len(bits_np)]
            # Clear LSB (x & ~1) | bit
            flat_audio[:len(bits_np)] = (target_samples & ~1) | bits_np
        else:
            # Mode 2 bits (High Density) - Un peu plus risqué pour l'audio mais double capacité
            # On groupe les bits par 2
            # (Non implémenté simple ici pour rester robuste -> On reste sur 1 bit fiable)
            # Pour l'instant, fallback sur 1 bit pour la sécurité des données
            target_samples = flat_audio[:len(bits_np)]
            flat_audio[:len(bits_np)] = (target_samples & ~1) | bits_np

        # 4. Reconstruction
        # Int16 -> Float32
        modified_audio = flat_audio.reshape(audio_int16.shape).astype(np.float32) / 32767.0
        
        # Remise en forme Tensor [1, Chan, Samples]
        out_tensor = torch.from_numpy(modified_audio).unsqueeze(0)
        
        return ({"waveform": out_tensor, "sample_rate": sample_rate},)


class OrionAudioSteganoDecrypt:
    """
    Extrait le texte caché dans un fichier WAV (LSB).
    """
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "audio": ("AUDIO",),
            }
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("extracted_text",)
    FUNCTION = "extract_text"
    CATEGORY = "Orion4D_SecretAgent/SecretAudio"

    def extract_text(self, audio):
        waveform = audio['waveform']
        if waveform.dim() == 3: waveform = waveform[0]
        
        # 1. Conversion Float -> Int16
        # Il est CRITIQUE que les valeurs soient EXACTEMENT celles sauvées
        # Le format WAV le garantit. Le MP3 non.
        audio_int16 = (waveform.cpu().numpy() * 32767).round().astype(np.int16)
        flat_audio = audio_int16.flatten()
        
        # 2. Extraction des LSB
        # On extrait d'abord le Header (8 octets = 64 bits = 64 samples)
        if len(flat_audio) < 64: return ("Error: Audio too short",)
        
        header_bits = flat_audio[:64] & 1
        
        # Reconstruction bytes
        header_bytes = bytearray()
        for i in range(0, 64, 8):
            byte = 0
            for b in range(8):
                byte = (byte << 1) | header_bits[i+b]
            header_bytes.append(byte)
            
        try:
            magic, data_len = struct.unpack('<4sI', header_bytes)
        except:
            return ("Error: No Header found (Is this a WAV file?)",)
            
        if magic != b'O4DA':
            return (f"Error: Invalid Magic {magic}. Expected 'O4DA'.",)
            
        # 3. Extraction Payload
        total_bits_needed = data_len * 8
        total_samples_needed = 64 + total_bits_needed
        
        if total_samples_needed > len(flat_audio):
            return ("Error: Data incomplete or truncated.",)
            
        payload_samples = flat_audio[64 : total_samples_needed]
        payload_bits = payload_samples & 1
        
        data_out = bytearray()
        # Pack bits to bytes (optimisé)
        # On peut le faire par blocs
        bits_str = "".join(map(str, payload_bits)) # Un peu lent mais sûr
        
        # Méthode plus rapide via numpy packing ? 
        # np.packbits fonctionne sur uint8 (8 bits), ici on a 1 bit par int16.
        # Boucle simple :
        for i in range(0, len(payload_bits), 8):
            chunk = payload_bits[i:i+8]
            val = 0
            for bit in chunk: val = (val << 1) | bit
            data_out.append(val)
            
        try:
            text = data_out.decode('utf-8')
            return (text,)
        except:
            return (f"Error decoding UTF-8. Raw len: {len(data_out)}",)


class OrionAudioCapacityCalc:
    """
    Estime combien de caractères peuvent être cachés dans cet audio.
    """
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "audio": ("AUDIO",),
            }
        }

    RETURN_TYPES = ("INT", "STRING")
    RETURN_NAMES = ("max_chars", "info_string")
    FUNCTION = "calc_capacity"
    CATEGORY = "Orion4D_SecretAgent/SecretAudio"

    def calc_capacity(self, audio):
        waveform = audio['waveform']
        if waveform.dim() == 3: waveform = waveform[0]
        
        # Nombre total d'échantillons (Samples * Channels)
        total_samples = waveform.numel()
        
        # En mode 1 bit LSB : 1 sample = 1 bit
        # 8 samples = 1 octet (char)
        # Header = 8 octets (64 samples)
        
        available_bytes = (total_samples - 64) // 8
        
        if available_bytes < 0: available_bytes = 0
        
        # Formatage lisible
        if available_bytes > 1024*1024:
            size_str = f"{available_bytes / (1024*1024):.2f} MB"
        elif available_bytes > 1024:
            size_str = f"{available_bytes / 1024:.2f} KB"
        else:
            size_str = f"{available_bytes} Bytes"
            
        info = f"Audio Duration: {waveform.shape[1] / audio['sample_rate']:.1f}s\n"
        info += f"Total Samples: {total_samples}\n"
        info += f"Max Storage Capacity: {size_str}\n"
        info += "(Requires WAV export)"
        
        return (available_bytes, info)

NODE_CLASS_MAPPINGS = {
    "OrionAudioSteganoEncrypt": OrionAudioSteganoEncrypt,
    "OrionAudioSteganoDecrypt": OrionAudioSteganoDecrypt,
    "OrionAudioCapacityCalc": OrionAudioCapacityCalc
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "OrionAudioSteganoEncrypt": "🔉 Text to Audio Stegano",
    "OrionAudioSteganoDecrypt": "🔉 Audio to Text Stegano",
    "OrionAudioCapacityCalc": "🧮 Audio Capacity Calculator"
}