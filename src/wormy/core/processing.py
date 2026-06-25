"""Processing chain application using pedalboard – with correct parameter mapping."""

import soundfile as sf
import numpy as np

try:
    from pedalboard import Pedalboard, HighpassFilter, LowpassFilter, Compressor, Limiter, Reverb, Delay, Gain
    HAS_PEDALBOARD = True
except ImportError:
    HAS_PEDALBOARD = False
    print("Warning: pedalboard not installed.")

def apply_chain(input_file, output_file, chain_json):
    """Apply a processing chain to an audio file using pedalboard."""
    if not HAS_PEDALBOARD:
        print("Error: pedalboard not available.")
        return
    
    audio, sr = sf.read(input_file, dtype='float32')
    if audio.ndim == 1:
        audio = audio.reshape(-1, 1)
    
    plugins = []
    
    for effect in chain_json:
        etype = effect.get("effect")
        try:
            if etype == "HighpassFilter":
                freq = effect.get("cutoff_hz", effect.get("cutoff_frequency_hz", 80))
                plugins.append(HighpassFilter(cutoff_frequency_hz=float(freq)))
                print(f"  ✓ Added HighpassFilter @ {freq}Hz")
                
            elif etype == "LowpassFilter":
                freq = effect.get("cutoff_hz", effect.get("cutoff_frequency_hz", 20000))
                plugins.append(LowpassFilter(cutoff_frequency_hz=float(freq)))
                print(f"  ✓ Added LowpassFilter @ {freq}Hz")
                
            elif etype == "Compressor":
                plugins.append(Compressor(
                    threshold_db=float(effect.get("threshold_db", -18)),
                    ratio=float(effect.get("ratio", 4.0)),
                    attack_ms=float(effect.get("attack_ms", 10)),
                    release_ms=float(effect.get("release_ms", 80))
                ))
                print(f"  ✓ Added Compressor (thresh={effect.get('threshold_db', -18)}dB, ratio={effect.get('ratio', 4)})")
                
            elif etype == "Limiter":
                plugins.append(Limiter(
                    threshold_db=float(effect.get("threshold_db", -1.0)),
                    release_ms=float(effect.get("release_ms", 50))
                ))
                print(f"  ✓ Added Limiter (thresh={effect.get('threshold_db', -1)}dB)")
                
            elif etype == "Reverb":
                plugins.append(Reverb(
                    room_size=float(effect.get("room_size", 0.3)),
                    wet_level=float(effect.get("wet_level", 0.15))
                ))
                print(f"  ✓ Added Reverb (size={effect.get('room_size', 0.3)})")
                
            elif etype == "Delay":
                plugins.append(Delay(
                    delay_seconds=float(effect.get("delay_seconds", 0.5)),
                    feedback=float(effect.get("feedback", 0.3)),
                    mix=float(effect.get("mix", 0.2))
                ))
                print(f"  ✓ Added Delay ({effect.get('delay_seconds', 0.5)}s)")
                
            elif etype == "Gain":
                plugins.append(Gain(gain_db=float(effect.get("gain_db", 0.0))))
                print(f"  ✓ Added Gain (+{effect.get('gain_db', 0)}dB)")
                
            else:
                print(f"  ⚠️ Unknown effect '{etype}', skipping.")
                
        except Exception as e:
            print(f"  ❌ Failed to add effect {etype}: {e}")
    
    if not plugins:
        print("⚠️ No valid plugins to apply. Copying input to output.")
        sf.write(output_file, audio, sr)
        return
    
    # Apply all effects
    print(f"🔄 Applying {len(plugins)} effects to {input_file}...")
    board = Pedalboard(plugins)
    processed = board(audio, sample_rate=sr)
    sf.write(output_file, processed, sr)
    print(f"✅ Output saved to {output_file}")