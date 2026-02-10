import torch
import numpy as np
import base64
from io import BytesIO
from PIL import Image

class ImageToBase64:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": ("IMAGE",),
                "format": (["PNG", "JPEG"], {"default": "PNG"}),
                "quality": ("INT", {"default": 90, "min": 1, "max": 100}), # Uniquement pour JPEG
            }
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("base64_string",)
    FUNCTION = "encode_image"
    CATEGORY = "Orion4D_SecretAgent/Converters/Base64"

    def encode_image(self, image, format="PNG", quality=90):
        # L'image arrive sous forme de Tensor [Batch, Height, Width, Channels]
        # On ne prend que la première image du batch pour simplifier
        # (ComfyUI gère les images en 0.0-1.0 float)
        
        # 1. Conversion Tensor -> Numpy -> PIL
        i = 255. * image[0].cpu().numpy()
        img = Image.fromarray(np.clip(i, 0, 255).astype(np.uint8))

        # 2. Sauvegarde en mémoire (BytesIO) au lieu d'un fichier
        buffered = BytesIO()
        if format == "JPEG":
            img.save(buffered, format="JPEG", quality=quality)
        else:
            img.save(buffered, format="PNG")
            
        # 3. Encodage en Base64
        img_str = base64.b64encode(buffered.getvalue()).decode("utf-8")
        
        return (img_str,)


class Base64ToImage:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "base64_string": ("STRING", {"multiline": True, "default": ""}),
            }
        }

    RETURN_TYPES = ("IMAGE",)
    RETURN_NAMES = ("image",)
    FUNCTION = "decode_image"
    CATEGORY = "Orion4D_SecretAgent/Converters/Base64"

    def decode_image(self, base64_string):
        if not base64_string:
            # Retourne une image noire vide si pas de texte (évite le crash)
            return (torch.zeros((1, 64, 64, 3)),)

        try:
            # 1. Nettoyage du préfixe HTML si présent (ex: "data:image/png;base64,...")
            if "," in base64_string:
                base64_string = base64_string.split(",")[1]

            # 2. Décodage Base64 -> Bytes
            image_data = base64.b64decode(base64_string)
            
            # 3. Bytes -> PIL Image
            image = Image.open(BytesIO(image_data))
            
            # Conversion en RGB pour standardiser (enlève l'alpha si PNG transparent)
            image = image.convert("RGB")
            
            # 4. PIL -> Numpy -> Tensor
            image = np.array(image).astype(np.float32) / 255.0
            image = torch.from_numpy(image)[None,] # Ajout dimension Batch
            
            return (image,)
            
        except Exception as e:
            print(f"[Erreur Base64] Impossible de décoder l'image : {e}")
            return (torch.zeros((1, 64, 64, 3)),)

NODE_CLASS_MAPPINGS = {
    "ImageToBase64": ImageToBase64,
    "Base64ToImage": Base64ToImage
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "ImageToBase64": "🖼️ Image to Base64",
    "Base64ToImage": "🖼️ Base64 to Image"
}