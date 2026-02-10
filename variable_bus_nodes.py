import torch

# Stockage global
_ORION_GLOBAL_BUS = {}

class OrionBusSetNode:
    """
    Node 1 : Variable Bus In (Setter).
    Stocke la variable.
    """
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "text_input": ("STRING", {"forceInput": True, "multiline": True}),
                "variable_name": ("STRING", {"default": "my_var", "multiline": False}),
            }
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("text_output",)
    FUNCTION = "set_variable"
    CATEGORY = "Orion4D_SecretAgent/Text Utilities"
    OUTPUT_NODE = True # Force l'exécution du Setter

    def set_variable(self, text_input, variable_name):
        global _ORION_GLOBAL_BUS
        _ORION_GLOBAL_BUS[variable_name] = text_input
        # On affiche un petit log pour confirmer l'écriture
        print(f"🚌 [Bus SET] '{variable_name}' <= '{text_input[:20]}...'")
        return (text_input,)

class OrionBusGetNode:
    """
    Node 2 : Variable Bus Out (Getter).
    Récupère la variable.
    FIX: Ajout de IS_CHANGED pour forcer la lecture à chaque exécution.
    """
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "variable_name": ("STRING", {"default": "my_var", "multiline": False}),
            }
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("text_output",)
    FUNCTION = "get_variable"
    CATEGORY = "Orion4D_SecretAgent/Text Utilities"

    # --- LE CORRECTIF EST ICI ---
    @classmethod
    def IS_CHANGED(cls, **kwargs):
        # Retourner NaN force ComfyUI à considérer que ce nœud a changé
        # et qu'il doit être ré-exécuté, même si le nom de la variable est le même.
        return float("nan")

    def get_variable(self, variable_name):
        global _ORION_GLOBAL_BUS
        value = _ORION_GLOBAL_BUS.get(variable_name, "")
        
        if value == "":
            print(f"⚠️ [Bus GET] Variable '{variable_name}' est vide ou introuvable.")
        else:
            print(f"🚌 [Bus GET] '{variable_name}' => '{value[:20]}...'")
            
        return (value,)

class OrionSimpleTextNode:
    """
    Node 3 : Simple Text Pad.
    """
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "text_field": ("STRING", {"default": "", "multiline": True}),
            },
            "optional": {
                "text_in": ("STRING", {"forceInput": True}),
            }
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("text_output",)
    FUNCTION = "process_text"
    CATEGORY = "Orion4D_SecretAgent/Text Utilities"

    def process_text(self, text_field, text_in=None):
        result = ""
        if text_in:
            result += text_in
            if text_field:
                result += "\n" + text_field
        else:
            result = text_field
        return (result,)

NODE_CLASS_MAPPINGS = {
    "OrionBusSetNode": OrionBusSetNode,
    "OrionBusGetNode": OrionBusGetNode,
    "OrionSimpleTextNode": OrionSimpleTextNode
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "OrionBusSetNode": "🚌 Txt Variable (Bus In)",
    "OrionBusGetNode": "🚌 Txt Variable (Bus Out)",
    "OrionSimpleTextNode": "📝 Simple Text Pad"
}