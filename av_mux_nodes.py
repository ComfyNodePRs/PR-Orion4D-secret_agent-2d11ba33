import os
import folder_paths
import torch
import numpy as np
import tempfile
from PIL import Image
import soundfile as sf
from datetime import datetime

print("--- ORION VIDEO MUXER V9 HQ AUDIO INIT ---")

MOVIEPY_AVAILABLE = False
MOVIEPY_CONCAT_TOOL = None
MOVIEPY_CONCAT_IS_CLASS = False

# 1. IMPORT MOVIEPY
try:
    os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = "hide"
    from moviepy.video.VideoClip import ImageClip, VideoClip
    from moviepy.video.io.VideoFileClip import VideoFileClip
    from moviepy.audio.io.AudioFileClip import AudioFileClip
    MOVIEPY_AVAILABLE = True
except ImportError:
    try:
        from moviepy.editor import ImageClip, AudioFileClip, VideoFileClip
        MOVIEPY_AVAILABLE = True
    except:
        pass

# 2. IMPORT CONCAT TOOL
if MOVIEPY_AVAILABLE:
    try:
        from moviepy.editor import concatenate_videoclips
        MOVIEPY_CONCAT_TOOL = concatenate_videoclips
        MOVIEPY_CONCAT_IS_CLASS = False
    except:
        try:
            from moviepy.video.compositing.ConcatenateVideoClips import ConcatenateVideoClips
            MOVIEPY_CONCAT_TOOL = ConcatenateVideoClips
            MOVIEPY_CONCAT_IS_CLASS = True
        except:
            try:
                from moviepy.video.compositing.concatenate import concatenate_videoclips
                MOVIEPY_CONCAT_TOOL = concatenate_videoclips
                MOVIEPY_CONCAT_IS_CLASS = False
            except:
                print("ORION WARNING: Concat tool not found.")

class StaticImageVideoMuxer:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": ("IMAGE",),
                "audio": ("AUDIO",),
                "filename_prefix": ("STRING", {"default": "Orion_Static"}),
                "sub_folder": ("STRING", {"default": "Orion_Videos"}),
                "add_timestamp": (["Enabled", "Disabled"], {"default": "Enabled"}),
                "force_execution_seed": ("INT", {"default": 0, "min": 0, "max": 0xffffffffffffffff}),
                "fps": ("INT", {"default": 24, "min": 1, "max": 60}),
                "video_codec": (["libx264 (MP4)", "mpeg4 (AVI)"], {"default": "libx264 (MP4)"}),
            }
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("video_path",)
    FUNCTION = "create_video"
    OUTPUT_NODE = True
    CATEGORY = "Orion4D_SecretAgent/Video"

    def create_video(self, image, audio, filename_prefix, sub_folder, add_timestamp, force_execution_seed, fps, video_codec):
        if not MOVIEPY_AVAILABLE: return ("MoviePy Missing",)

        print(f"ORION STATIC Export Seed: {force_execution_seed}")

        # Image
        img_tensor = image[0]
        img_np = (img_tensor.cpu().numpy() * 255).astype(np.uint8)
        pil_img = Image.fromarray(img_np).convert("RGB")
        w, h = pil_img.size
        if w % 2 != 0 or h % 2 != 0: 
            pil_img = pil_img.resize((w - (w % 2), h - (h % 2)), Image.LANCZOS)

        tmp_image = tempfile.NamedTemporaryFile(delete=False, suffix='.png')
        pil_img.save(tmp_image.name)
        tmp_image.close()
        
        # Audio
        waveform = audio['waveform']
        sample_rate = audio['sample_rate']
        if waveform.dim() == 3: waveform = waveform[0]
        waveform_np = waveform.cpu().numpy()
        if waveform_np.shape[0] < waveform_np.shape[1]: waveform_np = waveform_np.T
        tmp_audio = tempfile.NamedTemporaryFile(delete=False, suffix='.wav')
        sf.write(tmp_audio.name, waveform_np, sample_rate)
        tmp_audio.close()
        
        # Path
        output_dir = folder_paths.get_output_directory()
        clean_sub = sub_folder.replace("..", "").strip("/\\") or "Orion_Videos"
        video_dir = os.path.join(output_dir, clean_sub)
        if not os.path.exists(video_dir): os.makedirs(video_dir)
        
        fname = filename_prefix
        if add_timestamp == "Enabled": 
            fname += f"_{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}"
        
        ext = ".mp4" if "libx264" in video_codec else ".avi"
        out_path = os.path.join(video_dir, f"{fname}{ext}")
        
        res = ""
        try:
            aclip = AudioFileClip(tmp_audio.name)
            iclip = ImageClip(tmp_image.name)
            dur = aclip.duration if aclip.duration > 0 else 0.1
            
            fclip = iclip.with_duration(dur) if hasattr(iclip, "with_duration") else iclip.set_duration(dur)
            fclip = fclip.with_audio(aclip) if hasattr(fclip, "with_audio") else fclip.set_audio(aclip)
            
            ac = "aac" if "libx264" in video_codec else "mp3"
            
            # --- UPDATE V9: Force Audio Bitrate 320k ---
            fclip.write_videofile(out_path, fps=fps, codec=video_codec.split(" ")[0], 
                                  audio_codec=ac, audio_bitrate="320k", 
                                  preset='medium', logger=None)
            
            print(f"EXPORT OK: {out_path}")
            res = out_path
            fclip.close(); aclip.close(); iclip.close()
        except Exception as e:
            print(f"EXPORT ERROR: {e}")
        
        try: os.remove(tmp_image.name); os.remove(tmp_audio.name)
        except: pass
        return (res,)

class OrionHybridMuxer:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "video_path": ("STRING", {"default": "", "forceInput": True}),
                "audio": ("AUDIO",),
                "filename_prefix": ("STRING", {"default": "Hybrid_Transmission"}),
                "sub_folder": ("STRING", {"default": "Orion_Videos"}),
                "add_timestamp": (["Enabled", "Disabled"], {"default": "Enabled"}),
                "force_execution_seed": ("INT", {"default": 0, "min": 0, "max": 0xffffffffffffffff}),
            }
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("hybrid_video_path",)
    FUNCTION = "mux_hybrid"
    OUTPUT_NODE = True
    CATEGORY = "Orion4D_SecretAgent/Video"

    def mux_hybrid(self, video_path, audio, filename_prefix, sub_folder, add_timestamp, force_execution_seed):
        if not MOVIEPY_AVAILABLE: return ("MoviePy Missing",)
        if not MOVIEPY_CONCAT_TOOL: return ("Concat Tool Missing",)
        
        if not os.path.exists(video_path):
            p1 = os.path.join(folder_paths.get_output_directory(), video_path)
            if os.path.exists(p1): video_path = p1
            else: return ("Video file not found",)

        print(f"ORION HYBRID Export Seed: {force_execution_seed}")

        # Audio
        waveform = audio['waveform']
        sample_rate = audio['sample_rate']
        if waveform.dim() == 3: waveform = waveform[0]
        waveform_np = waveform.cpu().numpy()
        if waveform_np.shape[0] < waveform_np.shape[1]: waveform_np = waveform_np.T
        tmp_audio = tempfile.NamedTemporaryFile(delete=False, suffix='.wav')
        sf.write(tmp_audio.name, waveform_np, sample_rate)
        tmp_audio.close()

        # Path
        output_dir = folder_paths.get_output_directory()
        clean_sub = sub_folder.replace("..", "").strip("/\\") or "Orion_Videos"
        video_dir = os.path.join(output_dir, clean_sub)
        if not os.path.exists(video_dir): os.makedirs(video_dir)

        fname = filename_prefix
        if add_timestamp == "Enabled": 
            fname += f"_{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}"
        out_path = os.path.join(video_dir, f"{fname}.mp4")

        res = ""
        try:
            vclip = VideoFileClip(video_path)
            aclip = AudioFileClip(tmp_audio.name)
            
            vdur = vclip.duration
            adur = aclip.duration
            
            final_v = None
            
            if adur > vdur:
                print(f"Extending video: {vdur:.2f}s -> {adur:.2f}s")
                last_frame = vclip.to_ImageClip(t=vdur - 0.05)
                needed = adur - vdur
                frozen = last_frame.with_duration(needed) if hasattr(last_frame, "with_duration") else last_frame.set_duration(needed)
                
                clips = [vclip, frozen]
                if MOVIEPY_CONCAT_IS_CLASS:
                    final_v = MOVIEPY_CONCAT_TOOL(clips)
                else:
                    final_v = MOVIEPY_CONCAT_TOOL(clips)
            else:
                final_v = vclip

            final_v = final_v.with_audio(aclip) if hasattr(final_v, "with_audio") else final_v.set_audio(aclip)
            final_v = final_v.with_duration(max(vdur, adur)) if hasattr(final_v, "with_duration") else final_v.set_duration(max(vdur, adur))

            # --- UPDATE V9: Force Audio Bitrate 320k ---
            final_v.write_videofile(out_path, codec="libx264", 
                                    audio_codec="aac", audio_bitrate="320k", 
                                    preset='medium', logger=None)
            
            print(f"HYBRID EXPORT OK: {out_path}")
            res = out_path
            
            vclip.close(); aclip.close(); final_v.close()
        except Exception as e:
            print(f"HYBRID ERROR: {e}")
            
        try: os.remove(tmp_audio.name)
        except: pass
        return (res,)

NODE_CLASS_MAPPINGS = {
    "StaticImageVideoMuxer": StaticImageVideoMuxer,
    "OrionHybridMuxer": OrionHybridMuxer
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "StaticImageVideoMuxer": "🎬 Static Image + Audio to Video",
    "OrionHybridMuxer": "🧬 Hybrid Video Muxer"
}