"""Audio I/O with robust format handling and downmixing."""

import soundfile as sf
from pydub import AudioSegment
import numpy as np
import hashlib
import subprocess
import tempfile
import json
from pathlib import Path

def load_audio(filepath, target_sr=48000, target_channels=2):
    """
    Load audio, convert to float32, resample to target_sr,
    and downmix to target_channels (default stereo).
    Returns (data, sr) where data is shape (samples, channels).
    """
    filepath = str(filepath)
    ext = Path(filepath).suffix.lower()
    
    # Try soundfile first for common lossless formats
    try:
        if ext in ['.wav', '.aiff', '.flac']:
            data, sr = sf.read(filepath, dtype='float32')
            if data is not None and data.size > 0:
                # Ensure 2D (samples, channels)
                if data.ndim == 1:
                    data = data.reshape(-1, 1)
                # Downmix if more than target_channels
                if data.shape[1] > target_channels:
                    if target_channels == 2:
                        # Take first two channels if available, else duplicate mono
                        if data.shape[1] >= 2:
                            data = data[:, :2]
                        else:
                            data = np.mean(data, axis=1, keepdims=True)
                            data = np.repeat(data, 2, axis=1)
                    else:  # mono
                        data = np.mean(data, axis=1, keepdims=True)
                return data, sr
    except Exception as e:
        print(f"soundfile failed: {e}, falling back to FFmpeg...")
    
    # Use pydub (which wraps FFmpeg) – handles most formats
    try:
        audio = AudioSegment.from_file(filepath)
        # Ensure target channels
        if audio.channels != target_channels:
            audio = audio.set_channels(target_channels)
        audio = audio.set_frame_rate(target_sr)
        # Convert to float32
        data = np.array(audio.get_array_of_samples(), dtype=np.float32)
        data /= 2**(8 * audio.sample_width - 1)
        if audio.channels == 2:
            data = data.reshape(-1, 2)
        else:
            data = data.reshape(-1, 1)
        return data, target_sr
    except Exception as e:
        print(f"pydub failed: {e}, using direct FFmpeg...")
    
    # Fallback: direct FFmpeg conversion to stereo WAV
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        temp_wav = tmp.name
    try:
        cmd = [
            'ffmpeg',
            '-i', filepath,
            '-ac', str(target_channels),
            '-ar', str(target_sr),
            '-acodec', 'pcm_s16le',
            '-y',
            temp_wav
        ]
        subprocess.run(cmd, check=True, capture_output=True)
        data, sr = sf.read(temp_wav, dtype='float32')
        if data.ndim == 1:
            data = data.reshape(-1, 1)
        return data, sr
    finally:
        Path(temp_wav).unlink(missing_ok=True)

def get_audio_info(filepath):
    """Get audio metadata: size, duration, sample_rate, bit_depth, channels, format."""
    try:
        audio = AudioSegment.from_file(filepath)
        return {
            "size": Path(filepath).stat().st_size,
            "duration": len(audio) / 1000.0,  # seconds
            "sample_rate": audio.frame_rate,
            "bit_depth": audio.sample_width * 8,
            "channels": audio.channels,
            "format": Path(filepath).suffix[1:].upper(),
        }
    except Exception:
        # Fallback to ffprobe
        try:
            cmd = [
                'ffprobe',
                '-v', 'quiet',
                '-print_format', 'json',
                '-show_format',
                '-show_streams',
                filepath
            ]
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode == 0:
                data = json.loads(result.stdout)
                stream = data['streams'][0]
                return {
                    "size": Path(filepath).stat().st_size,
                    "duration": float(data['format'].get('duration', 0)),
                    "sample_rate": int(stream.get('sample_rate', 48000)),
                    "bit_depth": int(stream.get('bits_per_sample', 16)),
                    "channels": int(stream.get('channels', 2)),
                    "format": Path(filepath).suffix[1:].upper(),
                }
        except:
            pass
        # Ultimate fallback
        return {
            "size": Path(filepath).stat().st_size,
            "duration": 0,
            "sample_rate": 48000,
            "bit_depth": 16,
            "channels": 2,
            "format": Path(filepath).suffix[1:].upper(),
        }

def sha256_file(filepath):
    """Compute SHA-256 hash of a file."""
    sha = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            sha.update(chunk)
    return sha.hexdigest()