# ml/audio/evaluate.py
# Comprehensive model evaluation with all metrics and plots
#
# Usage: python -m ml.audio.evaluate

import sys
# Fix Windows console encoding issues with emojis
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

import torch
import numpy as np
import matplotlib.pyplot as plt
from sklearn.metrics import (
    classification_report, confusion_matrix, roc_auc_score,
    roc_curve, precision_recall_curve, ConfusionMatrixDisplay
)
from pathlib import Path

from ml.audio.model import CoughAudioModel
from ml.audio.dataset import create_dataloaders

ROOT = Path(__file__).parent.parent.parent
MODEL_PATH = ROOT / "saved_models" / "audio" / "best_model.pth"
SPLITS_DIR = ROOT / "datasets" / "splits"

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")


def full_evaluation():
    print("="*60)
    print("COMPREHENSIVE MODEL EVALUATION")
    print("="*60)

    # Load checkpoint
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
    model.to(device)
    model.eval()
    print(f"Model loaded from epoch {checkpoint['epoch']}")
    print(f"   Best Val F1: {checkpoint['val_f1']:.4f}")

    # Load test data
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

    # Load threshold config
    config_path = ROOT / "saved_models" / "audio" / "threshold_config.json"
    threshold = 0.5
    if config_path.exists():
        try:
            import json
            with open(config_path) as f:
                cfg = json.load(f)
                threshold = cfg.get("threshold", cfg.get("optimal_threshold", 0.5))
            print(f"Loaded decision threshold: {threshold} (from {config_path.name})")
        except Exception as e:
            print(f"Warning: Could not load threshold config: {e}")
    else:
        print(f"Using default threshold: {threshold}")

    # Get predictions
    all_labels = []
    all_probs = []

    with torch.no_grad():
        for features, labels in test_loader:
            features = features.to(device)
            outputs = model(features)
            probs = torch.softmax(outputs, dim=1)[:, 1]

            all_labels.extend(labels.numpy())
            all_probs.extend(probs.cpu().numpy())

    all_labels = np.array(all_labels)
    all_probs = np.array(all_probs)
    all_preds = (all_probs >= threshold).astype(int)

    # ── PRINT ALL METRICS ─────────────────────────────────────────
    print("\nCLASSIFICATION REPORT:")
    print(classification_report(
        all_labels, all_preds,
        target_names=['No Cough', 'Cough'],
        digits=4
    ))

    roc_auc = roc_auc_score(all_labels, all_probs)
    print(f"ROC-AUC Score: {roc_auc:.4f}")

    # Sensitivity and Specificity
    tn = np.sum((all_preds == 0) & (all_labels == 0))
    tp = np.sum((all_preds == 1) & (all_labels == 1))
    fp = np.sum((all_preds == 1) & (all_labels == 0))
    fn = np.sum((all_preds == 0) & (all_labels == 1))

    sensitivity = tp / (tp + fn) if (tp + fn) > 0 else 0
    specificity = tn / (tn + fp) if (tn + fp) > 0 else 0

    print(f"Sensitivity (Recall): {sensitivity:.4f}")
    print(f"Specificity:          {specificity:.4f}")
    print(f"TP={tp}, TN={tn}, FP={fp}, FN={fn}")

    # ── PLOT METRICS ──────────────────────────────────────────────
    fig, axes = plt.subplots(1, 3, figsize=(18, 5))

    # 1. Confusion Matrix
    cm = confusion_matrix(all_labels, all_preds)
    disp = ConfusionMatrixDisplay(cm, display_labels=['No Cough', 'Cough'])
    disp.plot(ax=axes[0], colorbar=False, cmap='Blues')
    axes[0].set_title('Confusion Matrix', fontsize=13, fontweight='bold')

    # 2. ROC Curve
    fpr, tpr, _ = roc_curve(all_labels, all_probs)
    axes[1].plot(fpr, tpr, 'b-', linewidth=2, label=f'AUC = {roc_auc:.4f}')
    axes[1].plot([0,1], [0,1], 'k--', linewidth=1)
    axes[1].fill_between(fpr, tpr, alpha=0.1, color='blue')
    axes[1].set_xlabel('False Positive Rate')
    axes[1].set_ylabel('True Positive Rate')
    axes[1].set_title('ROC Curve', fontsize=13, fontweight='bold')
    axes[1].legend(loc='lower right')

    # 3. Precision-Recall Curve
    precision, recall, _ = precision_recall_curve(all_labels, all_probs)
    axes[2].plot(recall, precision, 'r-', linewidth=2)
    axes[2].fill_between(recall, precision, alpha=0.1, color='red')
    axes[2].set_xlabel('Recall')
    axes[2].set_ylabel('Precision')
    axes[2].set_title('Precision-Recall Curve', fontsize=13, fontweight='bold')

    plt.suptitle('Audio Cough Detection Model — Test Set Evaluation',
                 fontsize=14, fontweight='bold', y=1.02)
    save_path = ROOT / "docs" / "audio_evaluation.png"
    save_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(save_path, dpi=150, bbox_inches='tight')
    # plt.show()
    print("\nEvaluation plots saved to docs/audio_evaluation.png")


if __name__ == "__main__":
    full_evaluation()