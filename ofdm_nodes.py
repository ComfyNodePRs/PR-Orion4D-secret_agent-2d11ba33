import torch
import numpy as np
import scipy.signal
import reedsolo

class OrionOFDMModemFinal:
    """
    Orion4D OFDM Modem - Production Version (Based on V13).
    - Robustesse : Validée à MP3 128kbps.
    - Bande Passante : 600Hz - 3300Hz (Optimisé Voix).
    - Porteuses : 64.
    - FEC : 16 octets.
    - Usage : Idéal pour Code, Texte compressé, Données critiques.
    """
    def __init__(self, sample_rate=44100, carriers=64, fec_bytes=16):
        self.fs = sample_rate
        self.carriers = carriers 
        self.n_fft = 512 
        self.cp = 128    
        self.fec_n = int(fec_bytes)
        self.chunk_size = 64 
        
        self.sync_duration = 0.08
        self.silence = int(0.015 * self.fs)
        self.rs = reedsolo.RSCodec(self.fec_n)

    def _gen_chirp(self):
        t = np.linspace(0, self.sync_duration, int(self.fs * self.sync_duration))
        return scipy.signal.chirp(t, 600, self.sync_duration, 3000, method='linear') * 0.5

    def encode(self, text_data):
        if isinstance(text_data, str):
            data_bytes = text_data.encode('utf-8')
        else:
            data_bytes = text_data

        chunks = [data_bytes[i:i + self.chunk_size] for i in range(0, len(data_bytes), self.chunk_size)]
        
        full_audio = []
        sync_signal = self._gen_chirp()
        
        print(f"📡 Orion OFDM: Encodage de {len(chunks)} paquets (V13 Stable).")

        for i, chunk in enumerate(chunks):
            # 1. FEC
            try:
                encoded_chunk = self.rs.encode(chunk)
            except:
                pad = b'\0' * (self.chunk_size - len(chunk))
                encoded_chunk = self.rs.encode(chunk + pad)

            # 2. BPSK
            bits = np.unpackbits(np.frombuffer(encoded_chunk, dtype=np.uint8))
            bpsk_syms = 1.0 - 2.0 * bits
            
            # 3. Grille
            num_syms = len(bpsk_syms)
            rows_needed = int(np.ceil(num_syms / self.carriers))
            total_slots = rows_needed * self.carriers
            
            grid = np.ones(total_slots, dtype=complex)
            grid[:num_syms] = bpsk_syms
            data_grid = grid.reshape(rows_needed, self.carriers)
            
            # 4. Différentiel
            final_rows = []
            current_ref = np.ones(self.carriers, dtype=complex)
            final_rows.append(current_ref)
            
            for row in data_grid:
                next_row = current_ref * row
                final_rows.append(next_row)
                current_ref = next_row

            # 5. IFFT (Bin 12 à 76 = ~500Hz à ~3.2kHz)
            packet_audio = []
            start_bin = 12
            usable_bins = np.arange(start_bin, start_bin + self.carriers)
            
            for row in final_rows:
                spectrum = np.zeros(self.n_fft, dtype=complex)
                spectrum[usable_bins] = row
                spectrum[-usable_bins] = np.conj(row)
                time_dom = np.fft.ifft(spectrum).real
                packet_audio.extend(np.concatenate([time_dom[-self.cp:], time_dom]))

            full_audio.extend(sync_signal)
            full_audio.extend(np.zeros(self.silence))
            full_audio.extend(packet_audio)
            full_audio.extend(np.zeros(self.silence))

        sig_out = np.array(full_audio)
        m = np.max(np.abs(sig_out))
        if m > 0: sig_out = sig_out / m * 0.92
        return sig_out

    def decode(self, audio_signal):
        sync_ref = self._gen_chirp()
        corr = scipy.signal.correlate(audio_signal, sync_ref, mode='valid')
        corr_mag = np.abs(corr)
        
        threshold = np.max(corr_mag) * 0.35
        peaks, _ = scipy.signal.find_peaks(corr_mag, height=threshold, distance=int(self.fs * 0.1))
        
        print(f"📡 Orion Decode: {len(peaks)} paquets détectés.")
        
        recovered_bytes = bytearray()
        total_errors = 0
        
        sym_len = self.n_fft + self.cp
        total_bytes = self.chunk_size + self.fec_n
        total_bits = total_bytes * 8
        n_data_rows = int(np.ceil(total_bits / self.carriers))
        total_rows = n_data_rows + 1 
        
        start_bin = 12
        usable_bins = np.arange(start_bin, start_bin + self.carriers)

        for i, p_idx in enumerate(peaks):
            offset_safe = int(self.cp * 0.5)
            start_pos = p_idx + len(sync_ref) + self.silence + offset_safe
            
            total_len = total_rows * sym_len
            if start_pos + total_len > len(audio_signal): break
            
            raw_packet = audio_signal[start_pos : start_pos + total_len]
            
            rx_grid = []
            for b in range(total_rows):
                blk_full = raw_packet[b*sym_len : (b+1)*sym_len]
                fft_in = blk_full[-self.n_fft:]
                spec = np.fft.fft(fft_in)
                rx_grid.append(spec[usable_bins])
            rx_grid = np.array(rx_grid)
            
            bpsk_bits = []
            for r in range(n_data_rows):
                if r+1 >= len(rx_grid): break
                ref = rx_grid[r]
                sig = rx_grid[r+1]
                decoded_sym = sig * np.conj(ref)
                bits = (decoded_sym.real < 0).astype(np.uint8)
                bpsk_bits.extend(bits)

            byte_data = np.packbits(bpsk_bits).tobytes()
            expected_len = self.chunk_size + self.fec_n
            candidate = byte_data[:expected_len]
            
            try:
                dec, _, _ = self.rs.decode(candidate)
                recovered_bytes.extend(dec)
            except:
                # print(f"   [Packet {i}] ❌ RS Fail")
                total_errors += 1

        status = f"Paquets: {len(peaks)} | Erreurs: {total_errors}"
        if total_errors == 0 and len(peaks) > 0: status = "✅ PERFECT DECODE"
        
        try:
            final_str = recovered_bytes.rstrip(b'\0').decode('utf-8')
            return final_str, status
        except:
            return f"<Binary Data len={len(recovered_bytes)}>", status


class TextToOFDM:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "text": ("STRING", {"multiline": True, "default": "Orion4D Data"}),
                "fec_strength": ("INT", {"default": 16, "min": 8, "max": 64}),
            }
        }
    RETURN_TYPES = ("AUDIO",)
    RETURN_NAMES = ("ofdm_audio",)
    FUNCTION = "encode"
    CATEGORY = "Orion4D_SecretAgent/Audio/OFDM"

    def encode(self, text, fec_strength):
        modem = OrionOFDMModemFinal(fec_bytes=fec_strength)
        sig = modem.encode(text)
        waveform = torch.from_numpy(sig.astype(np.float32)).unsqueeze(0).unsqueeze(0)
        return ({"waveform": waveform, "sample_rate": 44100},)

class OFDMToText:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "audio": ("AUDIO",),
                "fec_strength": ("INT", {"default": 16}),
            }
        }
    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("decoded_text", "status")
    FUNCTION = "decode"
    CATEGORY = "Orion4D_SecretAgent/Audio/OFDM"

    def decode(self, audio, fec_strength):
        waveform = audio['waveform']
        if waveform.dim() == 3: waveform = waveform[0]
        if waveform.shape[0] > 1: waveform = torch.mean(waveform, dim=0)
        else: waveform = waveform.squeeze(0)
        sig_np = waveform.cpu().numpy()
        
        modem = OrionOFDMModemFinal(fec_bytes=fec_strength)
        text, status = modem.decode(sig_np)
        return (text, status)

NODE_CLASS_MAPPINGS = {
    "TextToOFDM": TextToOFDM,
    "OFDMToText": OFDMToText
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "TextToOFDM": "📡 Text to OFDM",
    "OFDMToText": "📡 OFDM to Text"
}