import os
import json
import folder_paths
import time

class OrionWorkflowSaver:
    """
    Transforme une chaîne de texte (issue d'un QR code par exemple)
    en un fichier .json valide pour ComfyUI.
    """
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "json_text": ("STRING", {"forceInput": True, "multiline": True}),
                "filename_prefix": ("STRING", {"default": "Mission_Workflow"}),
            },
            "optional": {
                "active": ("BOOLEAN", {"default": True}),
            }
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("saved_filepath",)
    FUNCTION = "save_workflow"
    CATEGORY = "Orion4D_SecretAgent/Workflow"
    OUTPUT_NODE = True

    def save_workflow(self, json_text, filename_prefix, active):
        if not active:
            return ("Disabled",)

        # 1. Validation du JSON
        try:
            workflow_data = json.loads(json_text)
        except json.JSONDecodeError as e:
            print(f"❌ [Orion Agent] Erreur : Le texte reçu n'est pas un JSON valide.\n{e}")
            return ("Error: Invalid JSON",)

        # 2. Vérification de la structure ComfyUI
        # Un workflow ComfyUI valide contient généralement "nodes" et "links"
        if "nodes" not in workflow_data or "links" not in workflow_data:
            print("⚠️ [Orion Agent] Attention : Ce JSON ne ressemble pas à un workflow ComfyUI standard.")
            # On continue quand même, ça pourrait être un format API

        # 3. Préparation du chemin de sauvegarde
        output_dir = folder_paths.get_output_directory()
        
        # Ajout d'un timestamp pour éviter d'écraser les missions précédentes
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        safe_name = "".join(c for c in filename_prefix if c.isalnum() or c in "._-").strip()
        filename = f"{safe_name}_{timestamp}.json"
        
        filepath = os.path.join(output_dir, filename)

        # 4. Écriture du fichier
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                # indent=2 permet de rendre le fichier lisible par un humain
                json.dump(workflow_data, f, indent=2, ensure_ascii=False)
            
            print(f"🕵️ [Orion Agent] Workflow décodé et sécurisé : {filepath}")
            print("👉 Glissez ce fichier depuis le dossier output sur votre canvas pour l'ouvrir.")
            
        except Exception as e:
            print(f"❌ Erreur sauvegarde : {e}")
            return (f"Error: {e}",)

        return (filepath,)

# Mappings
NODE_CLASS_MAPPINGS = {
    "OrionWorkflowSaver": OrionWorkflowSaver
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "OrionWorkflowSaver": "📁 Save JSON to Workflow File"
}