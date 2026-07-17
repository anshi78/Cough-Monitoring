# scripts/generate_synthetic_coughs.py
# Generates synthetic cough-like audio using signal processing
# Based on acoustic properties of real coughs:
# - Burst of broadband noise (0-4kHz)
# - Short duration (0.3-0.8 seconds)
# - Followed by vocal tract resonance
# - Rapid onset, gradual decay
#
# Run: python scripts/generate_synthetic_coughs.py

import numpy as np
import soundfile as sf
from pathlib import Path
from tqdm import tqdm

SAVE_DIR = Path("datasets/raw/synthetic_coughs")
SAVE_DIR.mkdir(parents=True, exist_ok=True)

SR = 16000
NUM_SAMPLES = 300  # Generate 300 synthetic cough clips


def generate_cough(duration=None, sr=SR):
    """
    Generate a synthetic cough-like audio signal.

    A cough has three acoustic phases:
    Phase 1 — Compression (0.0-0.1s): brief silence + pressure buildup
    Phase 2 — Expulsion   (0.1-0.5s): burst of broadband noise, loud
    Phase 3 — Voiced      (0.5-0.8s): vocal tract resonance, quieter
    """
    if duration is None:
        duration = np.random.uniform(0.4, 0.9)

    total_samples = int(sr * duration)
    t = np.linspace(0, duration, total_samples)
    signal = np.zeros(total_samples)

    # ── PHASE 1: Compression (first 10% of duration) ──────────
    p1_end = int(total_samples * 0.10)
    # Brief low-amplitude noise before the burst
    signal[:p1_end] = np.random.randn(p1_end) * 0.02

    # ── PHASE 2: Expulsion (10% to 55% of duration) ───────────
    p2_start = p1_end
    p2_end   = int(total_samples * 0.55)
    p2_len   = p2_end - p2_start

    # Broadband noise burst — the main cough sound
    burst = np.random.randn(p2_len)

    # Shape with fast attack, medium decay
    attack_len = p2_len // 8
    decay_len  = p2_len - attack_len

    envelope = np.concatenate([
        np.linspace(0, 1, attack_len),   # fast attack
        np.linspace(1, 0.3, decay_len)   # gradual decay
    ])

    # Add some tonal components (vocal tract filtering)
    freq1 = np.random.uniform(200, 400)   # first formant
    freq2 = np.random.uniform(800, 1200)  # second formant
    p2_t  = np.linspace(0, duration * 0.45, p2_len)
    tonal = (np.sin(2 * np.pi * freq1 * p2_t) * 0.3 +
             np.sin(2 * np.pi * freq2 * p2_t) * 0.15)

    signal[p2_start:p2_end] = (burst * envelope + tonal) * 0.8

    # ── PHASE 3: Voiced (55% to 100% of duration) ─────────────
    p3_start = p2_end
    p3_len   = total_samples - p3_start

    # Quieter voiced component with vocal resonance
    freq3    = np.random.uniform(150, 300)
    p3_t     = np.linspace(0, duration * 0.45, p3_len)
    voiced   = np.sin(2 * np.pi * freq3 * p3_t)

    # Add noise to voiced part
    voiced   = voiced + np.random.randn(p3_len) * 0.2

    # Decaying envelope
    p3_env   = np.linspace(0.3, 0, p3_len) ** 0.5
    signal[p3_start:] = voiced * p3_env * 0.4

    # ── GLOBAL AMPLITUDE VARIATION ─────────────────────────────
    # Random amplitude to simulate different cough intensities
    amplitude = np.random.uniform(0.4, 1.0)
    signal    = signal * amplitude

    # Normalize to prevent clipping
    max_val = np.abs(signal).max()
    if max_val > 0:
        signal = signal / max_val * 0.85

    return signal.astype(np.float32)


def generate_non_cough_variants(duration=2.0, sr=SR):
    """
    Generate various non-cough sounds for negative examples.
    Includes: silence, speech-like, breathing, background noise.
    """
    variant = np.random.choice(['silence', 'speech', 'breathing', 'noise'])
    samples = int(sr * duration)
    t       = np.linspace(0, duration, samples)

    if variant == 'silence':
        # Near-silence with very low background
        signal = np.random.randn(samples) * 0.005

    elif variant == 'speech':
        # Speech-like: multiple formants, continuous
        f1 = np.random.uniform(300, 800)
        f2 = np.random.uniform(1000, 2500)
        f3 = np.random.uniform(2500, 3500)
        signal = (np.sin(2 * np.pi * f1 * t) * 0.5 +
                  np.sin(2 * np.pi * f2 * t) * 0.3 +
                  np.sin(2 * np.pi * f3 * t) * 0.1 +
                  np.random.randn(samples) * 0.1)
        # Modulate amplitude to simulate speech rhythm
        mod = (np.sin(2 * np.pi * 3 * t) + 1) / 2
        signal = signal * mod * 0.4

    elif variant == 'breathing':
        # Breathing: low frequency, rhythmic
        breath_rate = np.random.uniform(0.3, 0.5)  # Hz
        envelope    = (np.sin(2 * np.pi * breath_rate * t) + 1) / 2
        signal      = np.random.randn(samples) * envelope * 0.15

    else:  # noise
        # Background ambient noise
        signal = np.random.randn(samples) * np.random.uniform(0.05, 0.2)

    # Normalize
    max_val = np.abs(signal).max()
    if max_val > 0:
        signal = signal / max_val * np.random.uniform(0.1, 0.5)

    return signal.astype(np.float32)


# ── GENERATE SAMPLES ─────────────────────────────────────────────
print(f"Generating {NUM_SAMPLES} synthetic cough clips...")
print(f"Saving to: {SAVE_DIR}\n")

# Generate cough clips
cough_dir = SAVE_DIR / "cough"
cough_dir.mkdir(exist_ok=True)

for i in tqdm(range(NUM_SAMPLES), desc="Cough clips"):
    signal = generate_cough()

    # Pad or trim to exactly 2 seconds
    target = SR * 2
    if len(signal) < target:
        signal = np.pad(signal, (0, target - len(signal)))
    else:
        signal = signal[:target]

    sf.write(cough_dir / f"synthetic_cough_{i:04d}.wav", signal, SR)

# Generate non-cough clips
no_cough_dir = SAVE_DIR / "no_cough"
no_cough_dir.mkdir(exist_ok=True)

print(f"\nGenerating {NUM_SAMPLES} synthetic non-cough clips...")
for i in tqdm(range(NUM_SAMPLES), desc="Non-cough clips"):
    signal = generate_non_cough_variants()
    target = SR * 2
    if len(signal) < target:
        signal = np.pad(signal, (0, target - len(signal)))
    else:
        signal = signal[:target]

    sf.write(no_cough_dir / f"synthetic_no_cough_{i:04d}.wav", signal, SR)

# ── VERIFY ───────────────────────────────────────────────────────
cough_files    = list(cough_dir.glob("*.wav"))
no_cough_files = list(no_cough_dir.glob("*.wav"))

print(f"\n✅ Generated:")
print(f"   Cough     : {len(cough_files)} clips")
print(f"   Non-cough : {len(no_cough_files)} clips")

# Test loading
print("\nTesting audio loading...")
import librosa
for fpath in [cough_files[0], no_cough_files[0]]:
    audio, sr = librosa.load(str(fpath), sr=SR)
    print(f"  ✅ {fpath.name}: {len(audio)/sr:.1f}s, "
          f"max_amp={np.abs(audio).max():.3f}")

print("\n🎉 Synthetic data ready!")
print("Next: python -m ml.preprocessing.audio_prep")