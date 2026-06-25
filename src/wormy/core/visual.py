"""Visualization: waveform and spectrogram generation."""

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import io
import numpy as np
import librosa

def generate_waveform_png(y, sr, width=800, height=200):
    """Generate a waveform PNG from audio data."""
    fig, ax = plt.subplots(figsize=(width/100, height/100), dpi=100)
    if y.ndim == 2:
        y_plot = np.mean(y, axis=1)
    else:
        y_plot = y
    x = np.linspace(0, len(y_plot)/sr, len(y_plot))
    ax.fill_between(x, -y_plot, y_plot, alpha=0.5)
    ax.set_xlim(0, len(y_plot)/sr)
    ax.set_ylim(-1.5, 1.5)
    ax.axis('off')
    buf = io.BytesIO()
    plt.savefig(buf, format='png', bbox_inches='tight', pad_inches=0)
    plt.close(fig)
    return buf.getvalue()

def generate_spectrogram_png(y, sr, width=800, height=400):
    """Generate a spectrogram PNG from audio data."""
    fig, ax = plt.subplots(figsize=(width/100, height/100), dpi=100)
    if y.ndim == 2:
        y_mono = np.mean(y, axis=1)
    else:
        y_mono = y
    D = librosa.amplitude_to_db(np.abs(librosa.stft(y_mono)), ref=np.max)
    librosa.display.specshow(D, sr=sr, x_axis='time', y_axis='hz', ax=ax)
    ax.set_axis_off()
    buf = io.BytesIO()  # <-- this line was missing
    plt.savefig(buf, format='png', bbox_inches='tight', pad_inches=0)
    plt.close(fig)
    return buf.getvalue()