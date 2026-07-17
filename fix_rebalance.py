# scripts/fix_and_rebalance.py
# Fixes class imbalance by:
# 1. Limiting ESC-50 non-cough to reasonable amount
# 2. Oversampling cough clips
# 3. Creating a properly balanced training set
#
# Run: python scripts/fix_and_rebalance.py

import sys
# Fix Windows console encoding issues with emojis/unicode
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

import pandas as pd
import numpy as np
from pathlib import Path

SPLITS_DIR = Path("datasets/splits")

# ── LOAD CURRENT TRAINING DATA ───────────────────────────────────
train = pd.read_csv(SPLITS_DIR / "audio_train.csv")
val   = pd.read_csv(SPLITS_DIR / "audio_val.csv")
test  = pd.read_csv(SPLITS_DIR / "audio_test.csv")

print("="*50)
print("CURRENT TRAINING DATA")
print("="*50)
print(train.groupby(['source','label']).size().to_string())

# ── SEPARATE CLASSES ─────────────────────────────────────────────
cough_df    = train[train['label'] == 1].copy()
no_cough_df = train[train['label'] == 0].copy()

print(f"\nCough clips    : {len(cough_df)}")
print(f"Non-cough clips: {len(no_cough_df)}")

# ── FIX 1: LIMIT ESC-50 NON-COUGH ────────────────────────────────
# ESC-50 has 49 categories, keep only the most confusable ones
# These are sounds that could be mistaken for coughs:
# breathing, sneezing, laughing, drinking/sipping, throat sounds
# Limit total non-cough to 4x the cough count

target_non_cough = len(cough_df) * 4  # 530 * 4 = 2120

print(f"\nTarget non-cough clips: {target_non_cough}")
print(f"(4x cough count for 1:4 ratio)")

# Sample non-cough down to target
if len(no_cough_df) > target_non_cough:
    no_cough_balanced = no_cough_df.sample(
        n=target_non_cough,
        random_state=42
    )
    print(f"Non-cough reduced: {len(no_cough_df)} -> {len(no_cough_balanced)}")
else:
    no_cough_balanced = no_cough_df
    print(f"Non-cough kept as is: {len(no_cough_balanced)}")

# ── FIX 2: OVERSAMPLE COUGH CLIPS ────────────────────────────────
# Triple the cough clips using oversampling with replacement
# Combined with augmentation in the Dataset class,
# this gives the model many more cough examples to learn from

target_cough = len(cough_df) * 3   # 530 * 3 = 1590

cough_oversampled = cough_df.sample(
    n=target_cough,
    replace=True,   # sample with replacement = oversample
    random_state=42
)
print(f"\nCough oversampled: {len(cough_df)} -> {len(cough_oversampled)}")

# ── COMBINE AND SHUFFLE ───────────────────────────────────────────
balanced = pd.concat([
    cough_oversampled,
    no_cough_balanced
]).sample(frac=1, random_state=42).reset_index(drop=True)

print("\n" + "="*50)
print("BALANCED TRAINING DATA")
print("="*50)
print(f"Total clips    : {len(balanced)}")
print(f"Cough (1)      : {(balanced['label']==1).sum()}")
print(f"Non-cough (0)  : {(balanced['label']==0).sum()}")

ratio = (balanced['label']==0).sum() / (balanced['label']==1).sum()
print(f"Ratio          : 1:{ratio:.1f}")

# Save
balanced.to_csv(SPLITS_DIR / "audio_train_balanced.csv", index=False)
print(f"\nSaved: datasets/splits/audio_train_balanced.csv")

# ── VERIFY VAL AND TEST ARE UNTOUCHED ────────────────────────────
print("\nVal and Test sets (unchanged):")
print(f"  Val  - Cough: {(val['label']==1).sum()}, "
      f"Non-cough: {(val['label']==0).sum()}")
print(f"  Test - Cough: {(test['label']==1).sum()}, "
      f"Non-cough: {(test['label']==0).sum()}")
print("\nNote: Val and Test are NOT rebalanced.")
print("This gives honest evaluation on real distribution.")