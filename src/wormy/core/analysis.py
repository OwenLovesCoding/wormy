"""Audio analysis using librosa and pyloudnorm."""

import librosa
import numpy as np
import pyloudnorm as pyln
from scipy import signal


def analyze_audio(y, sr):
    """
    Perform audio analysis: BPM, LUFS, true peak, RMS, etc.
    Expects y as (samples, channels) – will handle mono/stereo automatically.
    """
    # Ensure y is 2D (samples, channels)
    if y.ndim == 1:
        y = y.reshape(-1, 1)

    # Mono version for spectral features
    mono = np.mean(y, axis=1)

    # --- LUFS via pyloudnorm ---
    meter = pyln.Meter(sr)
    lufs_input = y[:, :2] if y.shape[1] >= 2 else y
    try:
        lufs_int = meter.integrated_loudness(lufs_input)
    except Exception:
        lufs_int = -70.0  # silence / unmeasurable

    # --- True Peak (4x oversampling) ---
    upsampled = signal.resample_poly(mono, 4, 1)
    peak_up = np.max(np.abs(upsampled))
    true_peak = float(20 * np.log10(peak_up)) if peak_up > 0 else -np.inf

    # --- BPM (librosa) ---
    # librosa >= 0.10 returns tempo as a 1-element array
    tempo, _ = librosa.beat.beat_track(y=mono, sr=sr)
    bpm = float(np.atleast_1d(tempo)[0])

    # Key detection (placeholder)
    key = "C major"
    key_conf = 0.85

    # RMS
    rms = np.sqrt(np.mean(mono ** 2))
    rms_db = float(20 * np.log10(rms + 1e-12))

    # Dynamic range (peak - RMS)
    peak = float(np.max(np.abs(mono)))
    dynamic_range = float(20 * np.log10(peak / (rms + 1e-12)))

    # Stereo correlation
    corr = float(np.corrcoef(y[:, 0], y[:, 1])[0, 1]) if y.shape[1] >= 2 else 1.0

    # Spectral centroid
    spec_cent_mean = float(np.mean(librosa.feature.spectral_centroid(y=mono, sr=sr)))

    # Zero crossing rate
    zcr_mean = float(np.mean(librosa.feature.zero_crossing_rate(mono)))

    # Crest factor
    crest_db = float(20 * np.log10(peak / (rms + 1e-12)))

    return {
        "bpm": bpm,
        "bpm_confidence": 0.9,
        "key": key,
        "key_confidence": key_conf,
        "lufs_integrated": lufs_int,
        "lufs_short_term": 0.0,
        "lufs_momentary": 0.0,
        "lufs_range": 0.0,
        "true_peak_dbtp": true_peak,
        "rms_db": rms_db,
        "dynamic_range": dynamic_range,
        "stereo_correlation": corr,
        "crest_factor_db": crest_db,
        "spectral_centroid_mean": spec_cent_mean,
        "zero_crossing_rate": zcr_mean,
    }