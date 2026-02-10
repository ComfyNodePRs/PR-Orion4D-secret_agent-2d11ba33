import torch
import numpy as np
from PIL import Image
import scipy.signal

class ImageToSpectralAudio:
    """
    V2: Transforme une image en audio.
    L'image est étirée pour remplir tout le spectre fréquentiel (pour maximiser la qualité).
    La taille originale est perdue ici, il faudra la redonner au décodeur.
    """
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": ("IMAGE",),
                "duration_seconds": ("FLOAT", {"default": 5.0, "min": 1.0, "max": 30.0, "step": 0.5}),
                "sample_rate": ("INT", {"default": 44100, "min": 22050, "max": 96000}),
                "min_freq": ("INT", {"default": 200, "min": 20, "max": 1000}),
                "max_freq": ("INT", {"default": 20000, "min": 5000, "max": 48000}),
            }
        }

    RETURN_TYPES = ("AUDIO",)
    RETURN_NAMES = ("spectral_audio",)
    FUNCTION = "convert_img_to_audio"
    CATEGORY = "Orion4D_SecretAgent/Spectrogram"

    def convert_img_to_audio(self, image, duration_seconds, sample_rate, min_freq, max_freq):
        # 1. Préparation
        img_tensor = image[0]
        img_np = (img_tensor.cpu().numpy() * 255).astype(np.uint8)
        pil_img = Image.fromarray(img_np).convert("L")
        
        # Configuration FFT (Haute résolution)
        n_fft = 2048
        hop_length = int(n_fft / 4)
        
        # Calcul dimensions cibles
        num_frames = int((duration_seconds * sample_rate) / hop_length)
        target_height = (n_fft // 2) + 1 # Généralement 1025 px
        
        # On redimensionne l'image pour coller à la grille Audio
        pil_resized = pil_img.resize((num_frames, target_height), Image.Resampling.BILINEAR)
        
        # Inversion Y (Graves en bas)
        pil_resized = pil_resized.transpose(Image.FLIP_TOP_BOTTOM)
        
        # Conversion Magnitude
        spectrogram = np.array(pil_resized).astype(np.float32)
        spectrogram = spectrogram / 255.0
        spectrogram = np.power(spectrogram, 2) * 50.0 # Contraste

        # 2. Phase Aléatoire (Reconstruction)
        phase = 2 * np.pi * np.random.random_sample(spectrogram.shape)
        complex_spec = spectrogram * np.exp(1j * phase)
        
        # 3. Génération Audio (ISTFT)
        _, audio_data = scipy.signal.istft(complex_spec, fs=sample_rate, nperseg=n_fft, noverlap=n_fft-hop_length)
        
        # Normalisation
        max_val = np.max(np.abs(audio_data))
        if max_val > 0: audio_data = audio_data / max_val
            
        audio_tensor = torch.from_numpy(audio_data.astype(np.float32)).unsqueeze(0).unsqueeze(0)
        
        return ({"waveform": audio_tensor, "sample_rate": sample_rate},)


class SpectralAudioToImage:
    """
    V2: Visualiseur avec RESTAURATION DE RATIO.
    Permet de redimensionner l'image de sortie pour retrouver le format original.
    """
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "audio": ("AUDIO",),
                "contrast": ("FLOAT", {"default": 1.0, "min": 0.1, "max": 5.0}),
                "brightness": ("FLOAT", {"default": 0.0, "min": -100.0, "max": 100.0}),
                # Nouveaux paramètres de redimensionnement
                "target_width": ("INT", {"default": 1024, "min": 0, "max": 4096, "tooltip": "0 = Taille native du spectre (déformé)"}),
                "target_height": ("INT", {"default": 1024, "min": 0, "max": 4096, "tooltip": "0 = Taille native du spectre"}),
            }
        }

    RETURN_TYPES = ("IMAGE",)
    RETURN_NAMES = ("spectrogram_image",)
    FUNCTION = "convert_audio_to_img"
    CATEGORY = "Orion4D_SecretAgent/Spectrogram"

    def convert_audio_to_img(self, audio, contrast, brightness, target_width, target_height):
        waveform = audio['waveform']
        sample_rate = audio['sample_rate']
        
        if waveform.dim() == 3: waveform = waveform[0]
        if waveform.shape[0] > 1: waveform = torch.mean(waveform, dim=0)
        else: waveform = waveform.squeeze(0)
            
        audio_np = waveform.cpu().numpy()
        
        # 1. Analyse Spectrale
        f, t, Zxx = scipy.signal.stft(audio_np, fs=sample_rate, nperseg=2048)
        magnitude = np.abs(Zxx)
        magnitude = 20 * np.log10(magnitude + 1e-6)
        
        # 2. Normalisation Image
        min_val = np.min(magnitude)
        max_val = np.max(magnitude)
        if max_val - min_val > 0:
            img_data = ((magnitude - min_val) / (max_val - min_val)) * 255.0
        else:
            img_data = magnitude
            
        img_data = (img_data * contrast) + brightness
        img_data = np.clip(img_data, 0, 255).astype(np.uint8)
        
        # 3. Création PIL & Inversion
        pil_img = Image.fromarray(img_data).convert("RGB")
        pil_img = pil_img.transpose(Image.FLIP_TOP_BOTTOM)
        
        # 4. REDIMENSIONNEMENT INTELLIGENT
        # Si l'utilisateur a demandé une taille spécifique (ex: 1024x640)
        if target_width > 0 and target_height > 0:
            pil_img = pil_img.resize((target_width, target_height), Image.Resampling.LANCZOS)
        
        img_tensor = torch.from_numpy(np.array(pil_img).astype(np.float32) / 255.0).unsqueeze(0)
        
        return (img_tensor,)

NODE_CLASS_MAPPINGS = {
    "ImageToSpectralAudio": ImageToSpectralAudio,
    "SpectralAudioToImage": SpectralAudioToImage
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "ImageToSpectralAudio": "👽 Image to Audio (Spectral Encode)",
    "SpectralAudioToImage": "👽 Audio to Image (Spectrogram)"
}