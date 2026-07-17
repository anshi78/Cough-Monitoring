# ml/audio/train.py
# Complete training pipeline for audio cough detection model
#
# Usage: python -m ml.audio.train

import sys
# Fix Windows console encoding issues with emojis
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

import os
import math
import torch
import torch.nn as nn
import torch.optim as optim
import numpy as np
import mlflow
import mlflow.pytorch
from pathlib import Path
from tqdm import tqdm
from sklearn.metrics import f1_score, precision_score, recall_score
import pandas as pd

from ml.audio.model import CoughAudioModel
from ml.audio.dataset import create_dataloaders, get_class_weights, mixup_data

# ── CONFIGURATION ────────────────────────────────────────────────
# Change these to experiment with different settings
CONFIG = {
    "batch_size"      : 64,
    "learning_rate"   : 0.001,
    "num_epochs"      : 20,
    "lstm_hidden"     : 128,
    "lstm_layers"     : 2,
    "dropout"         : 0.4,
    "patience"        : 12,
    "weight_decay"    : 5e-4,
    "label_smoothing" : 0.1,
    "mixup_alpha"     : 0.3,
    "grad_accum_steps": 2,       # Effective batch size = 64 × 2 = 128
    "cosine_T0"       : 10,      # Cosine annealing restart period (epochs)
    "cosine_Tmult"    : 2,       # Restart period multiplier
}
ROOT = Path(__file__).parent.parent.parent
SPLITS_DIR = ROOT / "datasets" / "splits"
MODELS_DIR = ROOT / "saved_models" / "audio"
MODELS_DIR.mkdir(parents=True, exist_ok=True)

# ── DEVICE SETUP ─────────────────────────────────────────────────
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print(f"Using device: {device}")
if device.type == "cuda":
    print(f"GPU: {torch.cuda.get_device_name(0)}")


# ── TRAINING FUNCTIONS ───────────────────────────────────────────

def train_one_epoch(model, loader, optimizer, criterion, device,
                    mixup_alpha=0.3, grad_accum_steps=2):
    """
    Run one complete pass through training data with mixup and
    gradient accumulation.
    Returns average loss and F1 score for this epoch.
    """
    model.train()
    total_loss = 0
    all_preds = []
    all_labels = []
    num_batches = 0

    optimizer.zero_grad()

    pbar = tqdm(loader, desc="Training", leave=False)

    for batch_idx, (features, labels) in enumerate(pbar):
        features = features.to(device)
        labels = labels.to(device)

        # ── Mixup augmentation ──────────────────────────────
        # Blend pairs of samples to create virtual training examples
        mixed_features, labels_a, labels_b, lam = mixup_data(
            features, labels, alpha=mixup_alpha
        )

        # Forward pass on mixed data
        outputs = model(mixed_features)

        # Mixup loss: weighted combination of losses for both label sets
        loss = lam * criterion(outputs, labels_a) + \
               (1 - lam) * criterion(outputs, labels_b)

        # Scale loss for gradient accumulation
        loss = loss / grad_accum_steps
        loss.backward()

        # Track metrics from mixed outputs (no extra forward pass)
        with torch.no_grad():
            preds = outputs.argmax(dim=1).cpu().numpy()
            all_preds.extend(preds)
            # Use the dominant label set for F1 tracking
            dominant_labels = labels_a if lam >= 0.5 else labels_b
            all_labels.extend(dominant_labels.cpu().numpy())

        total_loss += loss.item() * grad_accum_steps
        num_batches += 1

        # Update weights every grad_accum_steps batches
        if (batch_idx + 1) % grad_accum_steps == 0:
            torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
            optimizer.step()
            optimizer.zero_grad()

        pbar.set_postfix({'loss': f'{loss.item() * grad_accum_steps:.4f}'})

    # Handle remaining gradients if total batches not divisible by accum steps
    if (batch_idx + 1) % grad_accum_steps != 0:
        torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
        optimizer.step()
        optimizer.zero_grad()

    avg_loss = total_loss / num_batches
    f1 = f1_score(all_labels, all_preds, average='binary', zero_division=0)

    return avg_loss, f1


def evaluate(model, loader, criterion, device):
    """
    Evaluate model on validation or test set.
    model.eval() disables dropout and uses running stats for batchnorm.
    """
    model.eval()
    total_loss = 0
    all_preds = []
    all_labels = []
    all_probs = []

    with torch.no_grad():  # No gradient calculation needed for evaluation
        for features, labels in loader:
            features = features.to(device)
            labels = labels.to(device)

            outputs = model(features)
            loss = criterion(outputs, labels)

            total_loss += loss.item()
            probs = torch.softmax(outputs, dim=1)[:, 1]  # prob of cough class
            preds = outputs.argmax(dim=1)

            all_preds.extend(preds.cpu().numpy())
            all_labels.extend(labels.cpu().numpy())
            all_probs.extend(probs.cpu().numpy())

    avg_loss = total_loss / len(loader)
    f1 = f1_score(all_labels, all_preds, average='binary', zero_division=0)
    precision = precision_score(all_labels, all_preds, average='binary', zero_division=0)
    recall = recall_score(all_labels, all_preds, average='binary', zero_division=0)
    accuracy = np.mean(np.array(all_preds) == np.array(all_labels))

    return {
        'loss': avg_loss,
        'accuracy': accuracy,
        'f1': f1,
        'precision': precision,
        'recall': recall,
        'probs': all_probs,
        'labels': all_labels
    }


# ── MAIN TRAINING LOOP ───────────────────────────────────────────

def train():
    print("\n" + "="*60)
    print("AUDIO COUGH DETECTION - TRAINING (IMPROVED)")
    print("="*60)

    # Load data
    train_df = pd.read_csv(SPLITS_DIR / "audio_train.csv")
    n_total    = len(train_df)
    n_cough    = (train_df['label'] == 1).sum()
    n_no_cough = (train_df['label'] == 0).sum()
    w_cough    = n_total / (2 * n_cough)
    w_no_cough = n_total / (2 * n_no_cough)

    class_weights = torch.FloatTensor([w_no_cough, w_cough]).to(device)
    print(f"Class weights: no_cough={w_no_cough:.3f}, cough={w_cough:.3f}")
    print(f"Training samples: {n_total} (cough={n_cough}, no_cough={n_no_cough})")
    print("\n📂 Loading datasets...")
    train_loader, val_loader, test_loader = create_dataloaders(
        SPLITS_DIR,
        batch_size=CONFIG["batch_size"],
        num_workers=0  # Must be 0 on Windows
    )

    # Build model
    print("\n🏗️  Building model...")
    model = CoughAudioModel(
        lstm_hidden=CONFIG["lstm_hidden"],
        lstm_layers=CONFIG["lstm_layers"],
        dropout=CONFIG["dropout"]
    ).to(device)

    total_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
    print(f"Total parameters: {total_params:,}")

    # Loss function with class weights AND label smoothing
    # Label smoothing prevents overconfident predictions, improving generalization
    criterion = nn.CrossEntropyLoss(
        weight=class_weights,
        label_smoothing=CONFIG["label_smoothing"]
    )

    # Optimizer: AdamW — proper weight decay decoupling (better than Adam)
    optimizer = optim.AdamW(
        model.parameters(),
        lr=CONFIG["learning_rate"],
        weight_decay=CONFIG["weight_decay"]
    )

    # Learning rate scheduler: Cosine Annealing with Warm Restarts
    # Smoothly decays LR then periodically resets, helping escape local minima
    scheduler = optim.lr_scheduler.CosineAnnealingWarmRestarts(
        optimizer,
        T_0=CONFIG["cosine_T0"],
        T_mult=CONFIG["cosine_Tmult"]
    )

    # ── MLFLOW EXPERIMENT TRACKING ───────────────────────────────
    mlflow.set_experiment("audio_cough_detection")

    with mlflow.start_run():
        # Log all hyperparameters
        mlflow.log_params(CONFIG)

        best_val_f1 = 0.0
        best_val_loss = float('inf')
        patience_counter = 0
        history = {'train_loss':[], 'val_loss':[], 'train_f1':[], 'val_f1':[]}

        print(f"\n🚀 Starting training for {CONFIG['num_epochs']} epochs...")
        print(f"   Early stopping patience: {CONFIG['patience']} epochs")
        print(f"   Effective batch size: {CONFIG['batch_size'] * CONFIG['grad_accum_steps']}")
        print(f"   Mixup alpha: {CONFIG['mixup_alpha']}")
        print(f"   Label smoothing: {CONFIG['label_smoothing']}\n")

        for epoch in range(1, CONFIG["num_epochs"] + 1):

            # Train with mixup and gradient accumulation
            train_loss, train_f1 = train_one_epoch(
                model, train_loader, optimizer, criterion, device,
                mixup_alpha=CONFIG["mixup_alpha"],
                grad_accum_steps=CONFIG["grad_accum_steps"]
            )

            # Validate
            val_metrics = evaluate(model, val_loader, criterion, device)
            val_loss = val_metrics['loss']
            val_f1 = val_metrics['f1']

            # Step the cosine annealing scheduler
            scheduler.step(epoch)

            # Track history
            history['train_loss'].append(train_loss)
            history['val_loss'].append(val_loss)
            history['train_f1'].append(train_f1)
            history['val_f1'].append(val_f1)

            # Log to MLflow
            mlflow.log_metrics({
                'train_loss': train_loss,
                'val_loss': val_loss,
                'train_f1': train_f1,
                'val_f1': val_f1,
                'val_accuracy': val_metrics['accuracy'],
                'val_precision': val_metrics['precision'],
                'val_recall': val_metrics['recall'],
                'learning_rate': optimizer.param_groups[0]['lr']
            }, step=epoch)

            # Print epoch summary
            lr = optimizer.param_groups[0]['lr']
            print(f"Epoch {epoch:02d}/{CONFIG['num_epochs']} | "
                  f"Train Loss: {train_loss:.4f} | Train F1: {train_f1:.4f} | "
                  f"Val Loss: {val_loss:.4f} | Val F1: {val_f1:.4f} | "
                  f"Val Acc: {val_metrics['accuracy']:.4f} | "
                  f"LR: {lr:.6f}")

            # Save best model
            if val_f1 > best_val_f1:
                best_val_f1 = val_f1
                best_val_loss = val_loss
                patience_counter = 0

                torch.save({
                    'epoch': epoch,
                    'model_state_dict': model.state_dict(),
                    'optimizer_state_dict': optimizer.state_dict(),
                    'val_f1': val_f1,
                    'val_loss': val_loss,
                    'config': CONFIG
                }, MODELS_DIR / "best_model.pth")

                print(f"  ✅ New best model saved! Val F1: {best_val_f1:.4f}")
            else:
                patience_counter += 1
                if patience_counter >= CONFIG["patience"]:
                    print(f"\n⏹️  Early stopping at epoch {epoch}")
                    print(f"   No improvement for {CONFIG['patience']} epochs")
                    break

        # ── FINAL EVALUATION ON TEST SET ─────────────────────────
        print("\n" + "="*60)
        print("FINAL EVALUATION ON TEST SET")
        print("="*60)

        # Load best model
        checkpoint = torch.load(MODELS_DIR / "best_model.pth")
        model.load_state_dict(checkpoint['model_state_dict'])

        test_metrics = evaluate(model, test_loader, criterion, device)

        print(f"\n📊 Test Results:")
        print(f"   Accuracy:  {test_metrics['accuracy']:.4f}")
        print(f"   F1 Score:  {test_metrics['f1']:.4f}")
        print(f"   Precision: {test_metrics['precision']:.4f}")
        print(f"   Recall:    {test_metrics['recall']:.4f}")
        print(f"   Loss:      {test_metrics['loss']:.4f}")

        # Log final test metrics to MLflow
        mlflow.log_metrics({
            'test_accuracy': test_metrics['accuracy'],
            'test_f1': test_metrics['f1'],
            'test_precision': test_metrics['precision'],
            'test_recall': test_metrics['recall'],
        })

        # Save final model
        torch.save(model.state_dict(), MODELS_DIR / "final_model.pth")
        mlflow.pytorch.log_model(model, "audio_model")

        print(f"\n✅ Training complete!")
        print(f"   Best model saved to: {MODELS_DIR}/best_model.pth")
        print(f"   View experiments: mlflow ui (then open localhost:5000)")

        return model, test_metrics


if __name__ == "__main__":
    model, metrics = train()