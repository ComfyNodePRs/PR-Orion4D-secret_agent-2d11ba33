import numpy as np
import torch

class SteganoHide:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": ("IMAGE",),
                "text": ("STRING", {"multiline": True, "default": "Secret"}),
            }
        }
    RETURN_TYPES = ("IMAGE",)
    RETURN_NAMES = ("stegano_image",)
    FUNCTION = "hide_text"
    CATEGORY = "Orion4D_SecretAgent/Steganography/Simple"

    def hide_text(self, image, text):
        img_tensor = image[0] 
        i = 255. * img_tensor.cpu().numpy()
        img_array = np.clip(i, 0, 255).astype(np.uint8)
        height, width, channels = img_array.shape
        
        text_bytes = text.encode('utf-8')
        message_length = len(text_bytes)
        required_bits = 32 + (message_length * 8)
        
        if required_bits > height * width * channels:
            print("Erreur: Texte trop long pour l'image.")
            return (image,)

        full_bits = f"{message_length:032b}" + ''.join([f"{byte:08b}" for byte in text_bytes])
        flat_img = img_array.flatten()
        bits_array = np.array([int(b) for b in full_bits], dtype=np.uint8)
        flat_img[:len(bits_array)] = (flat_img[:len(bits_array)] & 254) | bits_array
        
        stegano_array = flat_img.reshape((height, width, channels))
        stegano_tensor = torch.from_numpy(stegano_array.astype(np.float32) / 255.0).unsqueeze(0)
        return (stegano_tensor,)

class SteganoReveal:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"image": ("IMAGE",)}}
    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("decoded_text",)
    FUNCTION = "reveal_text"
    CATEGORY = "Orion4D_SecretAgent/Steganography/Simple"

    def reveal_text(self, image):
        try:
            img_tensor = image[0]
            i = 255. * img_tensor.cpu().numpy()
            img_array = np.clip(i, 0, 255).astype(np.uint8)
            flat_img = img_array.flatten()
            lsb_array = flat_img & 1
            
            length_bits = "".join(map(str, lsb_array[:32]))
            message_length = int(length_bits, 2)
            
            if message_length * 8 > len(flat_img) - 32 or message_length < 0:
                 return ("Aucun message valide.",)
            
            message_bits = lsb_array[32:32 + (message_length * 8)]
            bits_str = "".join(map(str, message_bits))
            chars = [chr(int(bits_str[i:i+8], 2)) for i in range(0, len(bits_str), 8)]
            return ("".join(chars),)
        except Exception as e:
            return (f"Erreur: {str(e)}",)

NODE_CLASS_MAPPINGS = {"SteganoHide": SteganoHide, "SteganoReveal": SteganoReveal}
NODE_DISPLAY_NAME_MAPPINGS = {"SteganoHide": "🕵️ Hide Text", "SteganoReveal": "🕵️ Reveal Text"}