# ml/preprocessing/audio_prep.py
# Handles YOUR specific dataset structure:
# - esc50
# - coughvid
# - virufy
# - freesound_coughs
# - covid19-cough-audio-classification

import sys
# Fix Windows console encoding issues with emojis
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

import os
import numpy as np
import pandas as pd
# pyrefly: ignore [missing-import]
import librosa
import warnings
warnings.filterwarnings('ignore')
from pathlib import Path
from tqdm import tqdm
from sklearn.model_selection import train_test_split

# ── PATHS ────────────────────────────────────────────────────────
ROOT = Path(".")   # Run from Cough-Monitoring/ folder
RAW  = ROOT / "datasets" / "raw"
FEAT = ROOT / "datasets" / "processed" / "mfcc_features"
SPLT = ROOT / "datasets" / "splits"

FEAT.mkdir(parents=True, exist_ok=True)
SPLT.mkdir(parents=True, exist_ok=True)

# ── AUDIO SETTINGS ───────────────────────────────────────────────
SR          = 16000   # resample everything to 16kHz
DURATION    = 2.0     # each clip = 2 seconds
CLIP_LEN    = int(SR * DURATION)   # = 32000 samples
N_MFCC      = 40
N_FFT       = 512
HOP         = 160
TARGET_T    = 128     # fixed time frames


# ── CORE FUNCTIONS ───────────────────────────────────────────────

def load_audio(path):
    """Load any audio format and resample to 16kHz mono."""
    try:
        audio, sr = librosa.load(str(path), sr=SR, mono=True)
        return audio
    except Exception as e:
        return None


def extract_mfcc(audio):
    """
    Extract 3-channel MFCC feature from 2-second audio clip.
    Returns numpy array of shape (3, 40, 128)
    Channel 0 = MFCC
    Channel 1 = Delta MFCC
    Channel 2 = Delta-Delta MFCC
    """
    mfcc   = librosa.feature.mfcc(y=audio, sr=SR,
                                    n_mfcc=N_MFCC,
                                    n_fft=N_FFT,
                                    hop_length=HOP)
    delta  = librosa.feature.delta(mfcc, order=1)
    delta2 = librosa.feature.delta(mfcc, order=2)

    feat = np.stack([mfcc, delta, delta2], axis=0)  # (3, 40, T)

    # Fix time dimension to exactly TARGET_T frames
    T = feat.shape[2]
    if T < TARGET_T:
        feat = np.pad(feat, ((0,0),(0,0),(0, TARGET_T-T)))
    else:
        feat = feat[:, :, :TARGET_T]

    # Normalize each channel
    for c in range(3):
        mu  = feat[c].mean()
        std = feat[c].std() + 1e-8
        feat[c] = (feat[c] - mu) / std

    return feat.astype(np.float32)


def slice_and_extract(audio, label, source_name, file_stem):
    """
    Slice long audio into 2-second clips with 50% overlap.
    Extract MFCC from each clip.
    Returns list of records.
    """
    records = []
    hop = CLIP_LEN // 2   # 50% overlap

    # If audio is shorter than 2 seconds, pad it
    if len(audio) < CLIP_LEN:
        audio = np.pad(audio, (0, CLIP_LEN - len(audio)))

    start = 0
    clip_idx = 0
    while start + CLIP_LEN <= len(audio):
        clip = audio[start : start + CLIP_LEN]
        feat = extract_mfcc(clip)

        fid       = f"{source_name}_{file_stem}_{clip_idx}"
        save_path = FEAT / f"{fid}.npy"
        np.save(save_path, feat)

        records.append({
            "feature_id" : fid,
            "filepath"   : str(save_path),
            "label"      : label,
            "source"     : source_name
        })

        start    += hop
        clip_idx += 1

    return records


# ── DATASET PROCESSORS ───────────────────────────────────────────

def process_esc50():
    """
    ESC-50 structure:
    esc50/
        audio/   ← .wav files
        meta/
            esc50.csv  ← has 'category' column
    """
    print("\n[ESC-50] Processing...")
    base = RAW / "esc50"

    # Find the audio folder recursively
    audio_dirs = [x for x in base.rglob("audio") if x.is_dir()]
    if not audio_dirs:
        print("  Error: Could not find esc50/audio/ folder")
        return []
    audio_dir = audio_dirs[0]

    # Find CSV recursively
    csv_candidates = list(base.rglob("esc50.csv"))
    if not csv_candidates:
        print("  Error: esc50.csv not found")
        return []

    meta = pd.read_csv(csv_candidates[0])
    print(f"  Found {len(meta)} entries in metadata")

    records = []
    for _, row in tqdm(meta.iterrows(), total=len(meta), desc="ESC-50"):
        fpath = audio_dir / row["filename"]
        if not fpath.exists():
            continue

        # cough label in ESC-50 is category name 'coughing'
        label = 1 if str(row.get("category","")).lower() == "coughing" else 0

        audio = load_audio(fpath)
        if audio is None:
            continue

        records.extend(
            slice_and_extract(audio, label, "esc50", fpath.stem)
        )

    pos = sum(r["label"]==1 for r in records)
    print(f"  Success: {len(records)} clips — cough: {pos}, non-cough: {len(records)-pos}")
    return records


def process_coughvid():
    """
    COUGHVID structure:
    coughvid/
        *.webm  or  *.ogg   ← audio files
        metadata_compiled.csv
    """
    print("\n[COUGHVID] Processing...")
    base = RAW / "coughvid"

    if not base.exists():
        print("  Error: coughvid folder not found")
        return []

    # Find metadata
    csv_files = list(base.rglob("*.csv"))
    if csv_files:
        meta = pd.read_csv(csv_files[0])
        print(f"  Metadata: {len(meta)} rows")
    else:
        meta = None
        print("  No metadata CSV found — treating all files as cough")

    # Collect audio files
    audio_files = []
    for ext in ["*.webm", "*.ogg", "*.wav", "*.mp3"]:
        audio_files.extend(list(base.rglob(ext)))

    print(f"  Found {len(audio_files)} audio files")

    # Limit to 2000 to keep training fast
    MAX = 2000
    if len(audio_files) > MAX:
        print(f"  Limiting to {MAX} files")
        audio_files = audio_files[:MAX]

    records = []
    failed  = 0

    for fpath in tqdm(audio_files, desc="COUGHVID"):
        audio = load_audio(fpath)
        if audio is None:
            failed += 1
            continue

        # All COUGHVID files are cough recordings
        label = 1

        records.extend(
            slice_and_extract(audio, label, "coughvid", fpath.stem)
        )

    print(f"  Success: {len(records)} clips — failed to load: {failed}")
    return records


def process_virufy():
    """
    Virufy structure (two common layouts):
    Layout A:
        virufy/
            cough/   ← cough audio
            no_cough/ or non-cough/
    Layout B:
        virufy/
            positive/
            negative/
    """
    print("\n[Virufy] Processing...")
    base = RAW / "virufy"

    if not base.exists():
        print("  Error: virufy folder not found")
        return []

    # Figure out structure
    all_items = list(base.iterdir())
    print(f"  Contents: {[x.name for x in all_items]}")

    records = []

    # Map folder names to labels
    label_map = {
        "cough"    : 1,  "coughs"    : 1,
        "positive" : 1,  "covid"     : 1,
        "non-cough": 0,  "no_cough"  : 0,
        "negative" : 0,  "healthy"   : 0,
        "non_cough": 0,
    }

    found_labelled = False
    for item in base.rglob("*"):
        if item.is_dir():
            folder_name = item.name.lower()
            if folder_name in label_map:
                label = label_map[folder_name]
                found_labelled = True
                audio_files = []
                for ext in ["*.mp3","*.wav","*.ogg","*.webm"]:
                    audio_files.extend(list(item.glob(ext)))

                for fpath in tqdm(audio_files,
                                   desc=f"Virufy/{item.name}"):
                    audio = load_audio(fpath)
                    if audio is None:
                        continue
                    records.extend(
                        slice_and_extract(
                            audio, label, "virufy", fpath.stem
                        )
                    )

    if not found_labelled:
        # No labelled subfolders — treat all as cough
        print("  No labelled subfolders found — treating all as cough")
        for ext in ["*.mp3","*.wav","*.ogg"]:
            for fpath in base.rglob(ext):
                audio = load_audio(fpath)
                if audio is None:
                    continue
                records.extend(
                    slice_and_extract(audio, 1, "virufy", fpath.stem)
                )

    pos = sum(r["label"]==1 for r in records)
    print(f"  Success: {len(records)} clips — cough: {pos}, non-cough: {len(records)-pos}")
    return records


def process_freesound():
    """
    FreeSound structure:
    freesound_coughs/
        *.mp3   ← all cough sounds
    """
    print("\n[FreeSound] Processing...")
    base = RAW / "freesound_coughs"

    if not base.exists():
        print("  Error: freesound_coughs folder not found")
        return []

    records = []
    audio_files = []
    for ext in ["*.mp3","*.wav","*.ogg"]:
        audio_files.extend(list(base.rglob(ext)))

    print(f"  Found {len(audio_files)} files")

    for fpath in tqdm(audio_files, desc="FreeSound"):
        audio = load_audio(fpath)
        if audio is None:
            continue
        # All freesound cough files = label 1
        records.extend(
            slice_and_extract(audio, 1, "freesound", fpath.stem)
        )

    print(f"  Success: {len(records)} clips")
    return records


def process_covid19_kaggle():
    """
    covid19-cough-audio-classification structure:
    covid19-cough-audio-classification/
        asthma_sound_dataset/
        covid19/
        ...
    OR flat structure with labels CSV
    """
    print("\n[COVID19-Cough-Kaggle] Processing...")
    base = RAW / "covid19-cough-audio-classification"

    if not base.exists():
        print("  Error: folder not found")
        return []

    print(f"  Contents: {[x.name for x in base.iterdir()]}")

    records = []

    # Look for CSV with labels
    csv_files = list(base.rglob("*.csv"))
    if csv_files:
        print(f"  Found CSV: {csv_files[0].name}")
        try:
            meta = pd.read_csv(csv_files[0])
            print(f"  Columns: {list(meta.columns)}")

            # Find label column
            label_col = None
            for col in ["label","status","covid_status","class","Category"]:
                if col in meta.columns:
                    label_col = col
                    break

            # Find filename column
            file_col = None
            for col in ["file_name","filename","file","audio_file","uuid"]:
                if col in meta.columns:
                    file_col = col
                    break

            if label_col and file_col:
                print(f"  Using columns: file={file_col}, label={label_col}")
                print(f"  Unique labels: {meta[label_col].unique()}")

                # Map label values to 0/1
                cough_labels = ["COVID-19","positive","cough",
                                 "symptomatic","1",1]

                # Limit to 200 to keep training fast
                MAX = 200
                if len(meta) > MAX:
                    print(f"  Limiting to {MAX} files")
                    meta = meta.head(MAX)

                for _, row in tqdm(meta.iterrows(),
                                    total=len(meta),
                                    desc="COVID19-Kaggle"):
                    # Find the audio file
                    fname = str(row[file_col])
                    found = None
                    for ext in ["",".wav",".mp3",".ogg",".webm"]:
                        candidate = base / (fname + ext)
                        if candidate.exists():
                            found = candidate
                            break
                        # Search recursively
                        matches = list(base.rglob(fname + ext))
                        if matches:
                            found = matches[0]
                            break

                    if found is None:
                        continue

                    label_val = row[label_col]
                    label = 1 if str(label_val) in [
                        str(x) for x in cough_labels
                    ] else 0

                    audio = load_audio(found)
                    if audio is None:
                        continue

                    records.extend(
                        slice_and_extract(
                            audio, label,
                            "covid_kaggle", found.stem
                        )
                    )

                pos = sum(r["label"]==1 for r in records)
                print(f"  Success: {len(records)} clips — cough:{pos}, non-cough:{len(records)-pos}")
                return records
        except Exception as e:
            print(f"  CSV processing failed: {e}")

    # No CSV — walk folders and use folder name as label
    label_map = {
        "cough":1, "covid":1, "positive":1, "symptomatic":1,
        "healthy":0, "negative":0, "non-cough":0, "normal":0
    }

    for folder in base.rglob("*"):
        if folder.is_dir():
            fname = folder.name.lower()
            if fname in label_map:
                label = label_map[fname]
                for ext in ["*.wav","*.mp3","*.ogg"]:
                    for fpath in folder.glob(ext):
                        audio = load_audio(fpath)
                        if audio is None:
                            continue
                        records.extend(
                            slice_and_extract(
                                audio, label,
                                "covid_kaggle", fpath.stem
                            )
                        )

    if records:
        pos = sum(r["label"]==1 for r in records)
        print(f"  Success: {len(records)} clips — cough:{pos}, non-cough:{len(records)-pos}")
    else:
        print("  Warning: No labelled audio found in this dataset")

    return records


# ── CREATE SPLITS ────────────────────────────────────────────────

def create_splits(records):
    """Split into train/val/test 70/15/15."""
    df = pd.DataFrame(records)

    print(f"\nTotal dataset:")
    print(f"   Clips      : {len(df)}")
    print(f"   Cough  (1) : {(df['label']==1).sum()}")
    print(f"   No-cough(0): {(df['label']==0).sum()}")

    # Check we have both classes
    if df['label'].nunique() < 2:
        print("WARNING: Only one class found in dataset!")
        print("   Add more non-cough data (ESC-50 has it)")

    labels = df["label"].values

    train_val, test = train_test_split(
        df, test_size=0.15,
        stratify=labels, random_state=42
    )
    train, val = train_test_split(
        train_val, test_size=0.15/0.85,
        stratify=train_val["label"], random_state=42
    )

    train.to_csv(SPLT / "audio_train.csv", index=False)
    val.to_csv(SPLT   / "audio_val.csv",   index=False)
    test.to_csv(SPLT  / "audio_test.csv",  index=False)

    print(f"\nSuccess: Splits saved to datasets/splits/")
    print(f"   Train : {len(train):>5} "
          f"(cough:{(train['label']==1).sum()})")
    print(f"   Val   : {len(val):>5} "
          f"(cough:{(val['label']==1).sum()})")
    print(f"   Test  : {len(test):>5} "
          f"(cough:{(test['label']==1).sum()})")

def process_synthetic():
    """
    Process synthetic cough data generated by
    scripts/generate_synthetic_coughs.py
    
    Structure:
    synthetic_coughs/
        cough/      ← synthetic cough WAV files
        no_cough/   ← synthetic non-cough WAV files
    """
    print("\n📂 Synthetic coughs...")
    base = RAW / "synthetic_coughs"

    if not base.exists():
        print("  ❌ Not found")
        print("     Run: python scripts/generate_synthetic_coughs.py")
        return []

    records  = []
    label_map = {"cough": 1, "no_cough": 0}

    for folder_name, label in label_map.items():
        folder = base / folder_name
        if not folder.exists():
            continue

        files = list(folder.glob("*.wav"))
        print(f"  {folder_name}: {len(files)} files")

        for fpath in tqdm(files, desc=f"Synthetic/{folder_name}"):
            audio = load_audio(fpath)
            if audio is None:
                continue
            records.extend(
                slice_and_extract(
                    audio, label, "synthetic", fpath.stem
                )
            )

    pos = sum(r["label"] == 1 for r in records)
    print(f"  ✅ {len(records)} clips — "
          f"cough: {pos}, non-cough: {len(records)-pos}")
    return records


def process_cough_or_not_cough():
    """
    Process Kaggle 'cough-or-not-cough' dataset.
    
    Structure (common layouts):
    cough_or_not_cough/
        cough/      ← WAV files
        not_cough/  ← WAV files
    OR:
        0/          ← not cough
        1/          ← cough
    """
    print("\n📂 Cough-or-not-cough (Kaggle)...")
    base = RAW / "cough_or_not_cough"

    if not base.exists():
        print("  ❌ Not found")
        print("     Download from kaggle.com/datasets/"
              "psychochef/cough-or-not-cough")
        return []

    # Print what we find
    items = list(base.iterdir())
    print(f"  Found: {[x.name for x in items]}")

    records  = []

    # Try different folder name patterns
    label_map = {
        "cough"    : 1, "coughs"   : 1,
        "1"        : 1, "positive" : 1,
        "not_cough": 0, "no_cough" : 0,
        "0"        : 0, "negative" : 0,
        "noise"    : 0, "other"    : 0,
    }

    found_any = False
    for item in base.rglob("*"):
        if not item.is_dir():
            continue
        name = item.name.lower()
        if name not in label_map:
            continue

        label = label_map[name]
        found_any = True
        files = []
        for ext in ["*.wav", "*.mp3", "*.ogg"]:
            files.extend(list(item.glob(ext)))

        print(f"  {item.name}/: {len(files)} files → label={label}")

        for fpath in tqdm(files, desc=f"KaggleCough/{item.name}"):
            audio = load_audio(fpath)
            if audio is None:
                continue
            records.extend(
                slice_and_extract(
                    audio, label,
                    "kaggle_cough_not", fpath.stem
                )
            )

    if not found_any:
        print("  ⚠️  No labelled folders found")
        print(f"     Folders present: {[x.name for x in items]}")

    if records:
        pos = sum(r["label"] == 1 for r in records)
        print(f"  ✅ {len(records)} clips — "
              f"cough: {pos}, non-cough: {len(records)-pos}")

    return records


def process_coughvid_with_av():
    """
    Process COUGHVID WebM files using the 'av' library
    instead of librosa — bypasses ffmpeg PATH issue.
    Only used when av is installed: pip install av
    """
    print("\n📂 COUGHVID (av library)...")
    base = RAW / "coughvid"

    if not base.exists():
        print("  ❌ coughvid folder not found")
        return []

    try:
        import av as pyav
    except ImportError:
        print("  ❌ av library not installed")
        print("     Run: pip install av")
        print("     Then rerun preprocessing")
        return []

    webm_files = list(base.rglob("*.webm"))
    ogg_files  = list(base.rglob("*.ogg"))
    all_files  = webm_files + ogg_files

    print(f"  Found: {len(webm_files)} WebM + {len(ogg_files)} OGG")

    MAX = 400
    if len(all_files) > MAX:
        print(f"  Limiting to {MAX} files")
        all_files = all_files[:MAX]

    records = []
    failed  = 0

    for fpath in tqdm(all_files, desc="COUGHVID(av)"):
        try:
            container = pyav.open(str(fpath))
            audio_frames = []

            for frame in container.decode(audio=0):
                arr = frame.to_ndarray()
                # Handle stereo — take mean
                if arr.ndim > 1:
                    arr = arr.mean(axis=0)
                audio_frames.append(arr.flatten())

            container.close()

            if not audio_frames:
                failed += 1
                continue

            audio = np.concatenate(audio_frames).astype(np.float32)

            # Resample to 16kHz if needed
            # av gives us samples at original rate
            # Get sample rate from container
            container2 = pyav.open(str(fpath))
            orig_sr = container2.streams.audio[0].rate
            container2.close()

            if orig_sr != SR:
                import librosa
                audio = librosa.resample(audio, orig_sr=orig_sr,
                                         target_sr=SR)

            # Normalize
            max_val = np.abs(audio).max()
            if max_val > 0:
                audio = audio / max_val * 0.9

            records.extend(
                slice_and_extract(
                    audio, 1, "coughvid_av", fpath.stem
                )
            )

        except Exception as e:
            failed += 1
            continue

    print(f"  ✅ {len(records)} clips from COUGHVID")
    print(f"  ❌ Failed: {failed} files")
    return records


def extract_features(audio, sr=16000):
    """Bridge function for predict.py — extracts 3-channel MFCC features."""
    return extract_mfcc(audio)


def slice_audio_into_clips(audio, sr=16000, overlap=0.5):
    """Bridge function for predict.py — slices audio into 2-second clips."""
    clip_len = int(sr * 2.0)  # 2-second clips
    hop = int(clip_len * (1.0 - overlap))
    
    # If audio is shorter than 2 seconds, pad it
    if len(audio) < clip_len:
        audio = np.pad(audio, (0, clip_len - len(audio)))
        
    clips = []
    start = 0
    while start + clip_len <= len(audio):
        clips.append(audio[start : start + clip_len])
        start += hop
        
    return clips


def process_coswara():
    """
    Process Coswara partial dataset.
    Structure:
    coswara_partial/
        20200413/
            <participant_id>/
                cough-heavy.wav
                cough-shallow.wav
                breathing-deep.wav
                ...
    """
    print("\n📂 Coswara partial dataset...")
    base = RAW / "coswara_partial" / "20200413"

    if not base.exists():
        print("  ❌ Not found")
        return []

    records = []
    
    # Walk the directories
    participant_folders = [x for x in base.iterdir() if x.is_dir()]
    print(f"  Found {len(participant_folders)} participant folders")

    for folder in tqdm(participant_folders, desc="Coswara"):
        # Coughs: cough-heavy, cough-shallow (Label 1)
        cough_files = list(folder.glob("cough-*.wav")) + list(folder.glob("cough-*.ogg")) + list(folder.glob("cough-*.webm"))
        for fpath in cough_files:
            audio = load_audio(fpath)
            if audio is None:
                continue
            records.extend(
                slice_and_extract(audio, 1, "coswara", fpath.stem + "_" + folder.name)
            )

        # Non-coughs: breathing-*, counting-*, vowel-* (Label 0)
        non_cough_patterns = ["breathing-*.wav", "counting-*.wav", "vowel-*.wav",
                              "breathing-*.ogg", "counting-*.ogg", "vowel-*.ogg",
                              "breathing-*.webm", "counting-*.webm", "vowel-*.webm"]
        non_cough_files = []
        for pat in non_cough_patterns:
            non_cough_files.extend(list(folder.glob(pat)))
            
        for fpath in non_cough_files:
            audio = load_audio(fpath)
            if audio is None:
                continue
            records.extend(
                slice_and_extract(audio, 0, "coswara", fpath.stem + "_" + folder.name)
            )

    pos = sum(r["label"] == 1 for r in records)
    print(f"  ✅ {len(records)} clips — cough:{pos}, non-cough:{len(records)-pos}")
    return records


# ── MAIN ─────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("="*50)
    print("AUDIO PREPROCESSING")
    print("="*50)

    all_records = []
    all_records.extend(process_esc50())
    all_records.extend(process_coughvid())
    all_records.extend(process_virufy())
    all_records.extend(process_freesound())
    all_records.extend(process_covid19_kaggle())
    all_records.extend(process_coswara())

    if not all_records:
        print("\nError: No data processed. Check your dataset folders.")
    else:
        create_splits(all_records)
        print("\nPreprocessing complete!")
        print("   Next: python -m ml.audio.train")