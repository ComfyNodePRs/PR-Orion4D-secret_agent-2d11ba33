import torch
import io
import base64
import numpy as np
import soundfile as sf

# ==============================================================================
# 1. AUDIO TO BASE64 (Encoder)
# ==============================================================================
class AudioToBase64:
    """
    Encode l'audio en chaîne de caractères Base64 (Format WAV container).
    Utilise 'soundfile' pour une compatibilité maximale.
    """
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "audio": ("AUDIO",),
            }
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("base64_string",)
    FUNCTION = "encode_audio"
    CATEGORY = "Orion4D_SecretAgent/Converters/Base64"

    def encode_audio(self, audio):
        # 1. Récupération des données
        waveform = audio['waveform']
        sample_rate = audio['sample_rate']
        
        # Gestion du Batch (on prend le premier élément si batch > 1)
        if waveform.dim() == 3: 
            # [Batch, Channel, Samples] -> [Channel, Samples]
            waveform = waveform[0]
            
        # Conversion Tensor -> Numpy
        audio_np = waveform.cpu().numpy()
        
        # Soundfile attend [Samples, Channels], PyTorch est [Channels, Samples]
        # Il faut transposer si nécessaire
        if audio_np.shape[0] < audio_np.shape[1]:
            audio_np = audio_np.T

        # 2. Ecriture en mémoire (Buffer WAV)
        buffer = io.BytesIO()
        # subtype='PCM_16' assure une compatibilité universelle (taille raisonnable)
        # format='WAV' est standard pour le RIFF header
        sf.write(buffer, audio_np, sample_rate, format='WAV', subtype='PCM_16')
        
        # 3. Encodage Base64
        audio_bytes = buffer.getvalue()
        b64_bytes = base64.b64encode(audio_bytes)
        b64_string = b64_bytes.decode('utf-8')
        
        return (b64_string,)


# ==============================================================================
# 2. BASE64 TO AUDIO (Decoder)
# ==============================================================================
class Base64ToAudio:
    """
    Décode une chaîne Base64 en Audio.
    Robuste aux en-têtes Data URI (data:audio/wav;base64,...).
    """
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "base64_string": ("STRING", {"multiline": True, "forceInput": True}),
            }
        }

    RETURN_TYPES = ("AUDIO",)
    RETURN_NAMES = ("audio",)
    FUNCTION = "decode_audio"
    CATEGORY = "Orion4D_SecretAgent/Converters/Base64"

    def decode_audio(self, base64_string):
        try:
            if not base64_string or len(base64_string) < 10:
                raise ValueError("Chaîne Base64 vide ou trop courte.")

            # Nettoyage bourrin des headers HTML/DataURI (ex: data:audio/wav;base64,...)
            if "," in base64_string[:100]: # On regarde juste le début
                base64_string = base64_string.split(",", 1)[1]
            
            # Nettoyage des espaces/retours à la ligne
            base64_string = base64_string.translate(str.maketrans('', '', ' \n\t\r'))

            # 1. Décodage Base64 -> Bytes
            audio_bytes = base64.b64decode(base64_string)
            buffer = io.BytesIO(audio_bytes)
            
            # 2. Lecture via Soundfile (Beaucoup plus robuste que torchaudio.load sur buffer)
            # data est [Samples, Channels]
            data, sample_rate = sf.read(buffer)
            
            # 3. Conversion Numpy -> Tensor
            tensor = torch.from_numpy(data).float()
            
            # Gestion Mono/Stereo pour remettre au format Comfy [Batch, Channel, Samples]
            if tensor.ndim == 1:
                # Mono [Samples] -> [1, 1, Samples]
                tensor = tensor.unsqueeze(0).unsqueeze(0)
            else:
                # Stereo [Samples, Channels] -> [Channels, Samples] -> [1, Channels, Samples]
                tensor = tensor.permute(1, 0).unsqueeze(0)
            
            return ({"waveform": tensor, "sample_rate": sample_rate},)
            
        except Exception as e:
            print(f"❌ Erreur Base64ToAudio : {e}")
            # En cas d'erreur, on retourne 1 seconde de silence pour éviter le crash du workflow
            empty = torch.zeros((1, 1, 44100))
            return ({"waveform": empty, "sample_rate": 44100},)

NODE_CLASS_MAPPINGS = {
    "AudioToBase64": AudioToBase64,
    "Base64ToAudio": Base64ToAudio
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "AudioToBase64": "🔊 Audio to Base64",
    "Base64ToAudio": "🔊 Base64 to Audio"
}