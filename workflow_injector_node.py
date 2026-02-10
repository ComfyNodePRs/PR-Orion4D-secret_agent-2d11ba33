import os
import json
import numpy as np
import folder_paths
from PIL import Image, PngImagePlugin
from datetime import datetime

class OrionWorkflowInjector:
    """
    Injecte un JSON de workflow ComfyUI spécifique dans une image.
    L'image résultante, une fois glissée dans ComfyUI, chargera ce workflow injecté
    (et NON le workflow qui a servi à créer l'image).
    """
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": ("IMAGE",),
                "json_workflow": ("STRING", {"forceInput": True, "multiline": True}),
                "filename_prefix": ("STRING", {"default": "Injected_Mission"}),
                "sub_folder": ("STRING", {"default": "Workflow_Carriers"}),
                "add_timestamp": (["Disabled", "Enabled"], {"default": "Disabled"}),
            }
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("saved_path",)
    FUNCTION = "inject_and_save"
    CATEGORY = "Orion4D_SecretAgent/Workflow"
    OUTPUT_NODE = True

    def inject_and_save(self, image, json_workflow, filename_prefix, sub_folder, add_timestamp):
        # 1. Validation du JSON
        # On vérifie juste que c'est du JSON valide pour éviter de corrompre l'image
        try:
            # On teste le chargement. Si ça plante, c'est que le texte n'est pas du JSON.
            # Cependant, pour l'injection, on a besoin de la STRING exacte.
            json_obj = json.loads(json_workflow)
            # Petit nettoyage : si c'est un JSON compressé ou bizarre, on peut le reformater
            # Mais pour la sécurité, on garde la string originale si possible, 
            # sauf si on veut s'assurer qu'il est "propre".
            # Ici on garde l'original pour ne rien casser.
        except json.JSONDecodeError as e:
            print(f"⚠️ Warning: Le texte injecté ne semble pas être un JSON valide. L'image risque de ne pas charger le workflow.\nErreur: {e}")

        # 2. Préparation du dossier
        output_dir = folder_paths.get_output_directory()
        safe_sub = "".join(c for c in sub_folder if c.isalnum() or c in "._-/\\").strip()
        full_output_dir = os.path.join(output_dir, safe_sub)
        
        if not os.path.exists(full_output_dir):
            os.makedirs(full_output_dir, exist_ok=True)

        # 3. Préparation Metadonnées (Le Payload)
        metadata = PngImagePlugin.PngInfo()
        # ComfyUI cherche la clé 'workflow' pour charger le graphe.
        metadata.add_text("workflow", json_workflow)
        # On peut ajouter 'prompt' si on a l'API format, mais 'workflow' suffit pour l'interface graphique.

        # 4. Sauvegarde
        results = []
        
        # Gestion Batch
        for i, img_tensor in enumerate(image):
            # Tensor -> PIL
            i_255 = 255. * img_tensor.cpu().numpy()
            img = Image.fromarray(np.clip(i_255, 0, 255).astype(np.uint8))
            
            # Nommage
            timestamp_str = ""
            if add_timestamp == "Enabled":
                timestamp_str = f"_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            safe_prefix = "".join(c for c in filename_prefix if c.isalnum() or c in "._-").strip()
            
            # Gestion compteur pour ne pas écraser
            counter = 1
            filename = f"{safe_prefix}{timestamp_str}_{counter:05d}.png"
            file_path = os.path.join(full_output_dir, filename)
            
            while os.path.exists(file_path):
                counter += 1
                filename = f"{safe_prefix}{timestamp_str}_{counter:05d}.png"
                file_path = os.path.join(full_output_dir, filename)

            # Écriture avec métadonnées forcées
            img.save(file_path, pnginfo=metadata, compress_level=4)
            print(f"💉 Workflow injecté dans : {file_path}")
            results.append(file_path)

        return (results[0],)

NODE_CLASS_MAPPINGS = {
    "OrionWorkflowInjector": OrionWorkflowInjector
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "OrionWorkflowInjector": "💉 Inject Workflow into Image"
}