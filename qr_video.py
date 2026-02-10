import torch
import numpy as np
import os
import folder_paths
import io
import glob

try:
    import cv2
    OPENCV_AVAILABLE = True
except ImportError:
    OPENCV_AVAILABLE = False

try:
    import segno
    SEGNO_AVAILABLE = True
except ImportError: pass

try:
    import zxingcpp
    ZXING_AVAILABLE = True
except ImportError: pass

from PIL import Image

class OrionVideoQRGenerator:
    """
    Générateur de Flux QR (V2).
    - Format Carré paramétrable (512 -> 4096 px).
    - Sortie : Vidéo AVI ou Séquence d'images PNG.
    - Gestion des dossiers et sous-dossiers.
    - Contrôle de densité pour survivre à la compression (YouTube).
    """
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "text": ("STRING", {"multiline": True, "forceInput": True}),
                "filename_prefix": ("STRING", {"default": "stream_mission_alpha"}),
                "sub_folder": ("STRING", {"default": "QR_video/Saison1"}),
                "export_mode": (["Video File (.avi)", "Image Sequence (.png)"], {"default": "Video File (.avi)"}),
                "size_px": ("INT", {"default": 1024, "min": 512, "max": 4096, "step": 64}),
                "fps": ("INT", {"default": 10, "min": 1, "max": 60, "tooltip": "FPS vidéo uniquement."}),
                "chunk_size": ("INT", {"default": 250, "min": 50, "max": 2500, "tooltip": "Pour YouTube/Compression: baissez cette valeur (ex: 150-200) !"}),
                "error_correction": (["L (7%)", "M (15%)", "Q (25%)", "H (30%)"], {"default": "H (30%)"}),
            }
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("output_path",)
    FUNCTION = "generate_sequence"
    OUTPUT_NODE = True
    CATEGORY = "Orion4D_SecretAgent/QR-code/QR-Video"

    def generate_sequence(self, text, filename_prefix, sub_folder, export_mode, size_px, fps, chunk_size, error_correction):
        if not SEGNO_AVAILABLE: return ("Erreur: Segno manquant",)

        # 1. Gestion des Dossiers
        # ComfyUI Output -> sub_folder
        output_dir = folder_paths.get_output_directory()
        final_dir = os.path.join(output_dir, sub_folder)
        
        if not os.path.exists(final_dir):
            try:
                os.makedirs(final_dir)
            except Exception as e:
                return (f"Erreur création dossier: {e}",)

        # 2. Découpage (Chunking) & Protocole
        # Header: "O4D|Index|Total|Data"
        total_len = len(text)
        chunks = [text[i:i+chunk_size] for i in range(0, total_len, chunk_size)]
        total_chunks = len(chunks)
        
        print(f"🎬 Orion4D: Génération {total_chunks} frames (Mode: {export_mode}, Taille: {size_px}px)...")
        print(f"ℹ️ Densité: {chunk_size} chars/QR. Correction: {error_correction}.")

        ec_map = {"L (7%)": "L", "M (15%)": "M", "Q (25%)": "Q", "H (30%)": "H"}
        ec = ec_map[error_correction]

        # Initialisation Vidéo si besoin
        video_writer = None
        avi_path = os.path.join(final_dir, f"{filename_prefix}.avi")
        
        if export_mode == "Video File (.avi)":
            if not OPENCV_AVAILABLE: return ("Erreur: OpenCV manquant pour export vidéo",)
            fourcc = cv2.VideoWriter_fourcc(*'MJPG')
            video_writer = cv2.VideoWriter(avi_path, fourcc, float(fps), (size_px, size_px))

        # 3. Boucle de Génération
        for i, chunk_data in enumerate(chunks):
            # Payload
            payload = f"O4D|{i}|{total_chunks}|{chunk_data}"
            
            # Génération QR (Segno)
            # Micro-optimisation : Pour YouTube, on force une version minimale si possible ? 
            # Non, on laisse Segno gérer, mais on utilise le chunk_size pour limiter la complexité.
            qr = segno.make(payload, error=ec)
            
            # Rendu PIL
            buffer = io.BytesIO()
            # On génère un peu plus petit et on resize proprement pour avoir des bords nets (anti-aliasing OFF)
            qr.save(buffer, kind='png', scale=10, border=2, dark="black", light="white")
            buffer.seek(0)
            pil_img = Image.open(buffer).convert("RGB")
            
            # Resize Carré Exact (Nearest Neighbor pour garder les pixels nets)
            pil_resized = pil_img.resize((size_px, size_px), Image.Resampling.NEAREST)
            
            # EXPORT
            if export_mode == "Image Sequence (.png)":
                # Nom: prefix_00001.png
                frame_name = f"{filename_prefix}_{i:05d}.png"
                frame_path = os.path.join(final_dir, frame_name)
                pil_resized.save(frame_path)
                
            elif export_mode == "Video File (.avi)":
                # Convert PIL -> OpenCV BGR
                frame_np = np.array(pil_resized)
                frame_bgr = cv2.cvtColor(frame_np, cv2.COLOR_RGB2BGR)
                video_writer.write(frame_bgr)

        # Finalisation
        result_path = final_dir # Par défaut on retourne le dossier
        
        if export_mode == "Video File (.avi)":
            # Quelques frames noires à la fin
            black = np.zeros((size_px, size_px, 3), dtype=np.uint8)
            for _ in range(fps): video_writer.write(black)
            video_writer.release()
            result_path = avi_path
            print(f"✅ Vidéo AVI sauvegardée : {avi_path}")
        else:
            print(f"✅ Séquence PNG sauvegardée dans : {final_dir}")

        return (result_path,)


class OrionVideoQRReader:
    """
    Lecteur Hybride (V2).
    Accepte soit un fichier VIDÉO (.avi, .mp4), soit un DOSSIER contenant des images PNG.
    """
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "input_path": ("STRING", {"default": "QR_video/Saison1", "multiline": False}),
            }
        }

    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("Reconstructed_Text", "Status_Report")
    FUNCTION = "read_source"
    CATEGORY = "Orion4D_SecretAgent/QR-code/QR-Video"

    def read_source(self, input_path):
        if not ZXING_AVAILABLE: return ("", "Erreur: Zxing manquant")

        # Résolution du chemin (Input ou Output)
        valid_path = input_path
        if not os.path.exists(valid_path):
            p1 = os.path.join(folder_paths.get_output_directory(), input_path)
            p2 = os.path.join(folder_paths.get_input_directory(), input_path)
            if os.path.exists(p1): valid_path = p1
            elif os.path.exists(p2): valid_path = p2
            else: return ("", f"Chemin introuvable: {input_path}")

        fragments = {}
        total_frames_expected = 0
        frames_processed = 0
        
        # MODE DOSSIER (Séquence Images)
        if os.path.isdir(valid_path):
            print(f"📂 Orion Reader: Analyse du dossier {valid_path}...")
            # On cherche les PNG, JPG, JPEG
            files = sorted(glob.glob(os.path.join(valid_path, "*.*")))
            image_files = [f for f in files if f.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp'))]
            
            for img_path in image_files:
                frames_processed += 1
                try:
                    # Lecture directe PIL
                    pil_img = Image.open(img_path).convert("L")
                    self._scan_image(pil_img, fragments)
                except Exception as e:
                    print(f"Erreur lecture image {img_path}: {e}")
                    
            if fragments:
                 # On devine le total basé sur le max index trouvé si non défini
                 # (Le protocole envoie le total à chaque frame, donc _scan_image le met à jour)
                 pass

        # MODE FICHIER (Vidéo)
        else:
            if not OPENCV_AVAILABLE: return ("", "Erreur: OpenCV manquant pour lecture vidéo")
            print(f"🎞️ Orion Reader: Analyse vidéo {valid_path}...")
            cap = cv2.VideoCapture(valid_path)
            while True:
                ret, frame = cap.read()
                if not ret: break
                frames_processed += 1
                
                # BGR -> Gray -> PIL
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                pil_img = Image.fromarray(gray)
                self._scan_image(pil_img, fragments)
            cap.release()

        # RECONSTRUCTION
        if not fragments:
            return ("", f"Echec. 0 fragments trouvés sur {frames_processed} sources.")

        # On récupère le Total attendu depuis n'importe quel fragment valide
        # (format: O4D|idx|TOTAL|data)
        # On prend le max des 'total' rapportés par les fragments
        detected_totals = [v['total'] for v in fragments.values()]
        if not detected_totals: return ("", "Erreur header")
        total_frames_expected = max(detected_totals)

        final_text = ""
        missing = []
        
        for i in range(total_frames_expected):
            if i in fragments:
                final_text += fragments[i]['data']
            else:
                missing.append(str(i))
                final_text += "[MISSING]"

        status = f"Source: {'Dossier' if os.path.isdir(valid_path) else 'Vidéo'}\n"
        status += f"Frames analysées: {frames_processed}\n"
        status += f"Fragments uniques: {len(fragments)} / {total_frames_expected}\n"
        if missing: status += f"⚠️ MANQUANTS: {', '.join(missing)}"
        else: status += "✅ SUCCESS."

        return (final_text, status)

    def _scan_image(self, pil_img, fragments_dict):
        """Helper pour scanner une image et mettre à jour le dico"""
        results = zxingcpp.read_barcodes(pil_img)
        if results:
            text = results[0].text
            if text.startswith("O4D|"):
                try:
                    parts = text.split("|", 3)
                    idx = int(parts[1])
                    tot = int(parts[2])
                    data = parts[3]
                    
                    if idx not in fragments_dict:
                        fragments_dict[idx] = {'total': tot, 'data': data}
                except: pass

NODE_CLASS_MAPPINGS = {
    "OrionVideoQRGenerator": OrionVideoQRGenerator,
    "OrionVideoQRReader": OrionVideoQRReader
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "OrionVideoQRGenerator": "🎥 Video QR Generator",
    "OrionVideoQRReader": "🎥 Video QR Reader"
}