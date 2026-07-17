# scripts/clean_retrain.py
# Uses SimpleCoughCNN — more stable than CNN-LSTM
# Correct class weights — not too high, not too low

import sys
# Fix Windows console encoding issues with emojis
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

import torch
import torch.nn as nn
import torch.optim as optim
import numpy as np
import pandas as pd
import json
from pathlib import Path
from tqdm import tqdm
from torch.utils.data import DataLoader
from sklearn.metrics import (
    f1_score, precision_score, recall_score,
    classification_report, roc_auc_score
)

from ml.audio.simple_model import SimpleCoughCNN
from ml.audio.dataset import CoughAudioDataset

ROOT       = Path(".")
SPLITS_DIR = ROOT / "datasets" / "splits"
MODELS_DIR = ROOT / "saved_models" / "audio"
MODELS_DIR.mkdir(parents=True, exist_ok=True)

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print(f"Device: {device}")


def evaluate(model, loader, criterion):
    model.eval()
    total_loss = 0
    all_preds  = []
    all_labels = []
    all_probs  = []

    with torch.no_grad():
        for features, labels in loader:
            features    = features.to(device)
            labels      = labels.to(device)
            outputs     = model(features)
            loss        = criterion(outputs, labels)
            total_loss += loss.item()
            probs       = torch.softmax(outputs, dim=1)[:, 1]
            preds       = outputs.argmax(dim=1)
            all_preds.extend(preds.cpu().numpy())
            all_labels.extend(labels.cpu().numpy())
            all_probs.extend(probs.cpu().numpy())

    all_preds  = np.array(all_preds)
    all_labels = np.array(all_labels)
    all_probs  = np.array(all_probs)

    return {
        'loss'     : total_loss / len(loader),
        'f1'       : f1_score(
                         all_labels, all_preds,
                         average='binary', zero_division=0),
        'precision': precision_score(
                         all_labels, all_preds,
                         average='binary', zero_division=0),
        'recall'   : recall_score(
                         all_labels, all_preds,
                         average='binary', zero_division=0),
        'accuracy' : np.mean(all_preds == all_labels),
        'probs'    : all_probs,
        'labels'   : all_labels,
        'pct_cough': float((all_probs > 0.5).mean() * 100)
    }


def find_best_threshold(probs, labels):
    best_f1 = 0
    best_t  = 0.5
    best_s  = {}
    for t in np.arange(0.05, 0.96, 0.05):
        preds = (probs >= t).astype(int)
        f1    = f1_score(
            labels, preds, average='binary', zero_division=0
        )
        if f1 > best_f1:
            best_f1 = f1
            best_t  = round(float(t), 2)
            best_s  = {
                'f1'       : f1,
                'precision': precision_score(
                    labels, preds,
                    average='binary', zero_division=0),
                'recall'   : recall_score(
                    labels, preds,
                    average='binary', zero_division=0)
            }
    return best_t, best_s


def train():
    print("\n" + "="*60)
    print("SIMPLE CNN TRAINING")
    print("="*60)

    # ── DATA ─────────────────────────────────────────────────────
    train_csv = SPLITS_DIR / "audio_train_balanced.csv"
    train_df  = pd.read_csv(train_csv)
    val_df    = pd.read_csv(SPLITS_DIR / "audio_val.csv")
    val_cough_pct = (val_df['label'] == 1).mean() * 100

    n_cough    = int((train_df['label'] == 1).sum())
    n_no_cough = int((train_df['label'] == 0).sum())
    ratio      = n_no_cough / n_cough
    actual_pct = (n_cough / len(train_df)) * 100

    print(f"\nData distribution:")
    print(f"  Cough     : {n_cough}")
    print(f"  No-cough  : {n_no_cough}")
    print(f"  Ratio     : 1:{ratio:.1f}")
    print(f"  Cough pct : {actual_pct:.1f}%")

    train_dataset = CoughAudioDataset(train_csv,  augment=True,  cache_in_memory=True)
    val_dataset   = CoughAudioDataset(
        SPLITS_DIR / "audio_val.csv",  augment=False, cache_in_memory=True
    )
    test_dataset  = CoughAudioDataset(
        SPLITS_DIR / "audio_test.csv", augment=False, cache_in_memory=True
    )

    train_loader = DataLoader(
        train_dataset, batch_size=64,
        shuffle=True,  num_workers=0
    )
    val_loader = DataLoader(
        val_dataset,   batch_size=64,
        shuffle=False, num_workers=0
    )
    test_loader = DataLoader(
        test_dataset,  batch_size=64,
        shuffle=False, num_workers=0
    )

    # ── MODEL ────────────────────────────────────────────────────
    model = SimpleCoughCNN(dropout=0.5).to(device)
    total = sum(
        p.numel() for p in model.parameters() if p.requires_grad
    )
    print(f"\nModel    : SivmpleCoughCNN")
    print(f"Params   : {total:,}")

    # ── LOSS ─────────────────────────────────────────────────────
    # Calculate class weights dynamically based on actual train counts
    w_no_cough = len(train_df) / (2.0 * n_no_cough)
    w_cough    = len(train_df) / (2.0 * n_cough)
    class_weights = torch.FloatTensor([w_no_cough, w_cough]).to(device)
    criterion     = nn.CrossEntropyLoss(weight=class_weights)

    print(f"Loss     : CrossEntropyLoss")
    print(f"Weights  : [{w_no_cough:.2f}, {w_cough:.2f}]")

    # ── OPTIMIZER ────────────────────────────────────────────────
    optimizer = optim.Adam(
        model.parameters(),
        lr=0.0003, weight_decay=1e-4
    )
    scheduler = optim.lr_scheduler.OneCycleLR(
        optimizer,
        max_lr         =0.001,
        epochs         =40,
        steps_per_epoch=len(train_loader),
        pct_start      =0.3,
        anneal_strategy='cos'
    )

    # ── TRAINING LOOP ────────────────────────────────────────────
    print(f"\n{'Ep':>4} {'TrLoss':>8} {'TrF1':>6} "
          f"{'VaF1':>6} {'VaPrec':>7} "
          f"{'VaRec':>7} {'%Cough':>7} {'Note':>10}")
    print("-" * 68)

    best_val_f1      = 0.0
    patience_counter = 0
    best_val_probs   = None
    best_val_labels  = None
    NUM_EPOCHS       = 40
    PATIENCE         = 8

    for epoch in range(1, NUM_EPOCHS + 1):

        # Train
        model.train()
        tr_loss   = 0
        tr_preds  = []
        tr_labels = []

        for features, labels in tqdm(
            train_loader, desc=f"Ep{epoch:02d}", leave=False
        ):
            features = features.to(device)
            labels   = labels.to(device)

            optimizer.zero_grad()
            outputs = model(features)
            loss    = criterion(outputs, labels)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(
                model.parameters(), max_norm=1.0
            )
            optimizer.step()
            scheduler.step()

            tr_loss += loss.item()
            preds = outputs.argmax(dim=1).cpu().numpy()
            tr_preds.extend(preds)
            tr_labels.extend(labels.cpu().numpy())

        tr_loss /= len(train_loader)
        tr_f1    = f1_score(
            tr_labels, tr_preds,
            average='binary', zero_division=0
        )

        # Validate
        val_m = evaluate(model, val_loader, criterion)
        pct   = val_m['pct_cough']

        # Healthy range = within 2.5x / 0.3x of actual validation cough percentage
        if pct > val_cough_pct * 2.5:
            note = "BIASED"
        elif pct < val_cough_pct * 0.3:
            note = "CONSERV"
        else:
            note = "OK"

        print(f"{epoch:>4} {tr_loss:>8.4f} {tr_f1:>6.4f} "
              f"{val_m['f1']:>6.4f} {val_m['precision']:>7.4f} "
              f"{val_m['recall']:>7.4f} "
              f"{pct:>6.1f}% {note:>10}")

        # Save best
        if val_m['f1'] > best_val_f1:
            best_val_f1      = val_m['f1']
            patience_counter = 0
            best_val_probs   = val_m['probs'].copy()
            best_val_labels  = val_m['labels'].copy()

            torch.save({
                'epoch'           : epoch,
                'model_state_dict': model.state_dict(),
                'val_f1'          : val_m['f1'],
                'model_type'      : 'SimpleCoughCNN'
            }, MODELS_DIR / "best_model.pth")
            print(f"     💾 Saved (F1={best_val_f1:.4f})")
        else:
            patience_counter += 1
            if patience_counter >= PATIENCE:
                print(f"\n⏹  Early stopping at epoch {epoch}")
                break

    # ── THRESHOLD SEARCH ─────────────────────────────────────────
    print("\n" + "="*60)
    print("THRESHOLD SEARCH")
    print("="*60)

    if best_val_probs is not None:
        best_t, best_s = find_best_threshold(
            best_val_probs, best_val_labels
        )
        print(f"\nOptimal threshold : {best_t}")
        print(f"  F1        : {best_s['f1']:.4f}")
        print(f"  Precision : {best_s['precision']:.4f}")
        print(f"  Recall    : {best_s['recall']:.4f}")
    else:
        best_t = 0.5
        print("Using default threshold 0.5")

    # ── TEST EVALUATION ──────────────────────────────────────────
    print("\n" + "="*60)
    print("TEST SET EVALUATION")
    print("="*60)

    checkpoint = torch.load(
        MODELS_DIR / "best_model.pth",
        map_location=device,
        weights_only=False
    )
    model.load_state_dict(checkpoint['model_state_dict'])
    model.eval()

    te_probs  = []
    te_labels = []

    with torch.no_grad():
        for features, labels in test_loader:
            features = features.to(device)
            outputs  = model(features)
            probs    = torch.softmax(outputs, dim=1)[:, 1]
            te_probs.extend(probs.cpu().numpy())
            te_labels.extend(labels.numpy())

    te_probs  = np.array(te_probs)
    te_labels = np.array(te_labels)

    print(f"\n── At threshold 0.5 ──")
    p05 = (te_probs >= 0.5).astype(int)
    print(classification_report(
        te_labels, p05,
        target_names=['No Cough', 'Cough'],
        digits=4
    ))

    print(f"── At optimal threshold {best_t} ──")
    p_opt = (te_probs >= best_t).astype(int)
    print(classification_report(
        te_labels, p_opt,
        target_names=['No Cough', 'Cough'],
        digits=4
    ))

    auc = roc_auc_score(te_labels, te_probs)
    print(f"ROC-AUC : {auc:.4f}")

    print(f"\nDistribution check:")
    print(f"  Actual cough %     : {te_labels.mean()*100:.1f}%")
    print(f"  Predicted % (t=0.5): {(te_probs>0.5).mean()*100:.1f}%")
    print(f"  Predicted % (t={best_t}): "
          f"{(te_probs>best_t).mean()*100:.1f}%")

    # Save config
    config = {
        'threshold'  : best_t,
        'best_val_f1': best_val_f1,
        'model_type' : 'SimpleCoughCNN'
    }
    with open(MODELS_DIR / "threshold_config.json", 'w') as f:
        json.dump(config, f, indent=2)
    print(f"\nConfig saved: saved_models/audio/threshold_config.json")

    print(f"\n{'='*60}")
    print(f"TRAINING COMPLETE")
    print(f"  Best Val F1      : {best_val_f1:.4f}")
    print(f"  Optimal threshold: {best_t}")
    print(f"  Model            : SimpleCoughCNN")
    print(f"{'='*60}")


if __name__ == "__main__":
    old = MODELS_DIR / "best_model.pth"
    if old.exists():
        old.unlink()
        print("Removed old model\n")
    train()