# scripts/find_best_threshold.py
# Run: python scripts/find_best_threshold.py

import sys
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

import torch
import numpy as np
from pathlib import Path
from sklearn.metrics import f1_score, precision_score, recall_score
from ml.audio.model import CoughAudioModel
from ml.audio.dataset import create_dataloaders

ROOT = Path(".")
MODEL_PATH = ROOT / "saved_models" / "audio" / "best_model.pth"
SPLITS_DIR = ROOT / "datasets" / "splits"

device = torch.device("cpu")

# Load model
checkpoint = torch.load(MODEL_PATH, map_location=device, weights_only=False)
model_type = checkpoint.get('model_type', 'CoughAudioModel')
print(f"Loading checkpoint of type: {model_type}")

if model_type == 'SimpleCoughCNN':
    from ml.audio.simple_model import SimpleCoughCNN
    model = SimpleCoughCNN()
else:
    from ml.audio.model import CoughAudioModel
    model = CoughAudioModel()

model.load_state_dict(checkpoint['model_state_dict'])
model.eval()

# Get test predictions
from ml.audio.dataset import CoughAudioDataset
from torch.utils.data import DataLoader

test_dataset = CoughAudioDataset(
    SPLITS_DIR / "audio_test.csv",
    augment=False,
    cache_in_memory=False
)
test_loader = DataLoader(
    test_dataset,
    batch_size=32,
    shuffle=False,
    num_workers=0
)

all_probs = []
all_labels = []

with torch.no_grad():
    for features, labels in test_loader:
        outputs = model(features)
        probs = torch.softmax(outputs, dim=1)[:, 1]
        all_probs.extend(probs.numpy())
        all_labels.extend(labels.numpy())

all_probs  = np.array(all_probs)
all_labels = np.array(all_labels)

# Try every threshold from 0.1 to 0.9
print("\nThreshold Search Results:")
print(f"{'Threshold':>10} {'F1':>8} {'Precision':>10} {'Recall':>8} {'TP':>5} {'FP':>5} {'FN':>5}")
print("-" * 60)

best_f1        = 0
best_threshold = 0.5

for t in np.arange(0.1, 0.91, 0.05):
    preds     = (all_probs >= t).astype(int)
    f1        = f1_score(all_labels, preds, zero_division=0)
    precision = precision_score(all_labels, preds, zero_division=0)
    recall    = recall_score(all_labels, preds, zero_division=0)

    tp = int(np.sum((preds==1) & (all_labels==1)))
    fp = int(np.sum((preds==1) & (all_labels==0)))
    fn = int(np.sum((preds==0) & (all_labels==1)))

    marker = " <- BEST" if f1 > best_f1 else ""
    if f1 > best_f1:
        best_f1        = f1
        best_threshold = round(t, 2)

    print(f"{t:>10.2f} {f1:>8.4f} {precision:>10.4f} {recall:>8.4f} "
          f"{tp:>5} {fp:>5} {fn:>5}{marker}")

print(f"\nBest threshold : {best_threshold}")
print(f"   Best F1        : {best_f1:.4f}")
print(f"\nUpdate your predict.py THRESHOLD = {best_threshold}")