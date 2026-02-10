import torch
import numpy as np
import scipy.io.wavfile
import os
import folder_paths
import gzip
import io
from datetime import datetime

class AudioCryptEncoder:
    """
    AudioCrypt Encoder (Portage ComfyUI).
    - Technologie : PCM Mapping (Amplitude directe).
    - Méthode : 1 octet = 1 échantillon audio (Int16).
    - Compression : Gzip natif.
    - Usage : Stockage de fichiers uniquement (Fragile au re-sampling/volume).
    """
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "text": ("STRING", {"multiline": True, "default": "AudioCrypt Data"}),
                "filename_prefix": ("STRING", {"default": "AudioCrypt_Store"}),
                "sub_folder": ("STRING", {"default": "audio_outputs"}),
            }
        }
    RETURN_TYPES = ("AUDIO", "STRING")
    RETURN_NAMES = ("audio", "file_path")
    FUNCTION = "encode"
    OUTPUT_NODE = True
    CATEGORY = "Orion4D_SecretAgent/Audio/AudioCrypt"

    def encode(self, text, filename_prefix, sub_folder):
        # 1. Conversion Texte -> Bytes
        if isinstance(text, str):
            raw_bytes = text.encode('utf-8')
        else:
            raw_bytes = text # Cas binaire

        # 2. Compression Gzip (Comme le script original)
        compressed_data = gzip.compress(raw_bytes)
        print(f"🔊 AudioCrypt: {len(raw_bytes)} bytes -> {len(compressed_data)} bytes (Gzip).")

        # 3. PCM Mapping (Byte -> Amplitude)
        # Formule : ((Byte / 127.5) - 1.0) * 32767
        data_as_uint8 = np.frombuffer(compressed_data, dtype=np.uint8)
        normalized_data = (data_as_uint8.astype(np.float32) / 127.5) - 1.0
        audio_pcm = (normalized_data * 32767).astype(np.int16)

        # 4. Sauvegarde WAV (Obligatoire pour conserver le Int16 exact)
        output_dir = folder_paths.get_output_directory()
        full_output_dir = os.path.join(output_dir, sub_folder)
        if not os.path.exists(full_output_dir):
            os.makedirs(full_output_dir)

        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        filename = f"{filename_prefix}_{timestamp}.wav"
        file_path = os.path.join(full_output_dir, filename)

        # On force 44100Hz mono
        scipy.io.wavfile.write(file_path, 44100, audio_pcm)
        print(f"💾 AudioCrypt Saved: {file_path}")

        # 5. Conversion pour ComfyUI (Preview)
        # Comfy attend du Float32 (Batch, Samples, Channels) ou (Batch, Channels, Samples)
        # On normalise entre -1 et 1 pour le tensor
        tensor_audio = torch.from_numpy(normalized_data).float()
        tensor_audio = tensor_audio.unsqueeze(0).unsqueeze(0) # [1, 1, N]
        
        return ({"waveform": tensor_audio, "sample_rate": 44100}, file_path)

class AudioCryptDecoder:
    """
    AudioCrypt Decoder.
    - Lit l'amplitude brute pour retrouver les octets.
    - Décompresse le Gzip.
    - ⚠️ Très sensible : Ne fonctionne que si le fichier est intact (pas de changement de volume).
    """
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "audio": ("AUDIO",),
            }
        }
    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("decoded_text", "status")
    FUNCTION = "decode"
    CATEGORY = "Orion4D_SecretAgent/Audio/AudioCrypt"

    def decode(self, audio):
        waveform = audio['waveform']
        
        # Gestion des dimensions Tensor ComfyUI
        if waveform.dim() == 3: 
            # [Batch, Channels, Samples] ou [Batch, Samples, Channels] ??
            # On prend généralement le canal 0
            waveform = waveform[0, 0, :] 
        elif waveform.dim() == 2:
            waveform = waveform[0, :]

        # Conversion Tensor -> Numpy Float32
        audio_data = waveform.cpu().numpy()

        # 1. Reverse PCM Mapping (Amplitude -> Byte)
        # Formule : ((Amplitude + 1.0) * 127.5)
        # On clip pour éviter les débordements
        byte_values = (audio_data + 1.0) * 127.5
        byte_values = np.round(byte_values).clip(0, 255).astype(np.uint8)
        
        payload_bytes = byte_values.tobytes()

        # 2. Décompression Gzip
        try:
            decompressed_data = gzip.decompress(payload_bytes)
            try:
                text_out = decompressed_data.decode('utf-8')
                status = "✅ Success (Gzip Decoded)"
            except:
                # Si c'est du binaire pur
                text_out = decompressed_data.decode('latin-1')
                status = "⚠️ Binary Data (Latin-1)"
                
            return (text_out, status)
            
        except Exception as e:
            # Si Gzip échoue, c'est que l'audio a été altéré (volume, compression MP3, etc.)
            return ("", f"❌ Failed: Audio corrupted or not AudioCrypt format. ({str(e)})")

NODE_CLASS_MAPPINGS = {
    "AudioCryptEncoder": AudioCryptEncoder,
    "AudioCryptDecoder": AudioCryptDecoder
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "AudioCryptEncoder": "🔊 AudioCrypt Encoder (Raw PCM)",
    "AudioCryptDecoder": "🔊 AudioCrypt Decoder (Raw PCM)"
}