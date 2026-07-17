# ml/audio/dataset.py
# PyTorch Dataset class for loading audio MFCC features
# This is the bridge between your saved .npy files and the model

import numpy as np
import pandas as pd
import torch
from torch.utils.data import Dataset, DataLoader
from pathlib import Path


class CoughAudioDataset(Dataset):
    """
    PyTorch Dataset that loads pre-extracted MFCC features.

    Each item returns:
        features : tensor of shape (3, 40, 128) - 3-channel MFCC
        label    : tensor of 0 (no cough) or 1 (cough)
    """

    def __init__(self, csv_path, augment=False, cache_in_memory=True):
        """
        Parameters:
            csv_path : path to train/val/test CSV file
            augment  : if True, apply data augmentation (training only)
            cache_in_memory : if True, pre-loads all features into RAM
        """
        self.df = pd.read_csv(csv_path)
        self.augment = augment
        self.cache_in_memory = cache_in_memory

        print(f"Loaded dataset from {csv_path}")
        print(f"  Total samples: {len(self.df)}")
        print(f"  Cough (1): {(self.df['label']==1).sum()}")
        print(f"  Non-cough (0): {(self.df['label']==0).sum()}")

        if self.cache_in_memory:
            from tqdm import tqdm
            print("Caching features in memory...")
            self.cached_features = []
            for _, row in tqdm(self.df.iterrows(), total=len(self.df), desc="Caching RAM", leave=False):
                features = np.load(row['filepath'])
                self.cached_features.append(features)
            print(f"Finished caching {len(self.cached_features)} samples in memory.")

    def __len__(self):
        return len(self.df)

    def __getitem__(self, idx):
        row = self.df.iloc[idx]

        # Load pre-extracted feature array
        # Shape: (3, 40, 128)
        if self.cache_in_memory:
            features = self.cached_features[idx]
        else:
            features = np.load(row['filepath'])

        # Apply augmentation during training only
        if self.augment:
            features = self._augment(features)

        # Convert to PyTorch tensor
        features = torch.FloatTensor(features)
        label = torch.LongTensor([int(row['label'])])[0]

        return features, label

    def _augment(self, features):
        """
        Data augmentation to make model more robust.
        Only applied during training.

        Techniques:
        1. Add random Gaussian noise (variable magnitude)
        2. Frequency masking (SpecAugment)
        3. Time masking (SpecAugment) with wider range
        4. Random time shift
        5. Random gain (volume scaling)
        6. Channel dropout (zero an entire MFCC channel)
        """
        features = features.copy()

        # 1. Add Gaussian noise with variable magnitude (30% chance)
        if np.random.random() < 0.3:
            noise_mag = np.random.uniform(0.01, 0.15)
            noise = np.random.randn(*features.shape) * noise_mag
            features = features + noise

        # 2. Frequency masking - zero out random MFCC bands (40% chance)
        if np.random.random() < 0.4:
            f_start = np.random.randint(0, 30)
            f_width = np.random.randint(2, 8)
            features[:, f_start:f_start+f_width, :] = 0

        # 3. Time masking - zero out random time frames (40% chance)
        #    Wider range than before (5–30 frames)
        if np.random.random() < 0.4:
            t_start = np.random.randint(0, 98)
            t_width = np.random.randint(5, 30)
            features[:, :, t_start:t_start+t_width] = 0

        # 4. Random time shift (20% chance)
        if np.random.random() < 0.2:
            shift = np.random.randint(-10, 10)
            features = np.roll(features, shift, axis=2)

        # 5. Random gain — scale volume up or down (50% chance)
        if np.random.random() < 0.5:
            gain = np.random.uniform(0.8, 1.2)
            features = features * gain

        # 6. Channel dropout — zero one of the 3 MFCC channels (10% chance)
        #    Forces the model to not rely entirely on one channel
        if np.random.random() < 0.1:
            ch = np.random.randint(0, 3)
            features[ch, :, :] = 0

        return features


def mixup_data(x, y, alpha=0.3):
    """
    Mixup augmentation: blends pairs of samples and their labels.
    Creates "virtual" training examples between real ones.

    This smooths decision boundaries and improves generalization.

    Parameters:
        x     : batch of features (batch, C, H, W)
        y     : batch of labels (batch,)
        alpha : mixup strength — higher = more mixing

    Returns:
        mixed_x  : blended features
        y_a, y_b : original label pairs
        lam      : mixing coefficient (used in loss calculation)
    """
    if alpha > 0:
        lam = np.random.beta(alpha, alpha)
    else:
        lam = 1.0

    batch_size = x.size(0)
    index = torch.randperm(batch_size, device=x.device)

    mixed_x = lam * x + (1 - lam) * x[index]
    y_a, y_b = y, y[index]

    return mixed_x, y_a, y_b, lam


def get_class_weights(csv_path):
    """
    Calculate class weights to handle imbalanced dataset.
    Returns weights tensor for use in loss function.

    If there are 100 coughs and 900 non-coughs:
    - non-cough weight = 0.5
    - cough weight = 4.5
    This makes the model pay more attention to rare cough events.
    """
    df = pd.read_csv(csv_path)
    n_total = len(df)
    n_classes = 2
    counts = df['label'].value_counts().sort_index()

    weights = []
    for i in range(n_classes):
        count = counts.get(i, 1)
        weight = n_total / (n_classes * count)
        weights.append(weight)

    return torch.FloatTensor(weights)


def create_dataloaders(splits_dir, batch_size=32, num_workers=0, train_csv_name="audio_train.csv", cache_in_memory=True):
    """
    Create train, validation, and test DataLoaders.

    num_workers=0 on Windows (multiprocessing issues with >0)
    """
    splits_dir = Path(splits_dir)

    train_dataset = CoughAudioDataset(
        splits_dir / train_csv_name,
        augment=True,   # Augment training data
        cache_in_memory=cache_in_memory
    )
    val_dataset = CoughAudioDataset(
        splits_dir / "audio_val.csv",
        augment=False,  # No augmentation for validation
        cache_in_memory=cache_in_memory
    )
    test_dataset = CoughAudioDataset(
        splits_dir / "audio_test.csv",
        augment=False,  # No augmentation for testing
        cache_in_memory=cache_in_memory
    )

    train_loader = DataLoader(
        train_dataset,
        batch_size=batch_size,
        shuffle=True,          # Shuffle training data each epoch
        num_workers=num_workers,
        pin_memory=False       # CPU training — no GPU to pin to
    )
    val_loader = DataLoader(
        val_dataset,
        batch_size=batch_size,
        shuffle=False,
        num_workers=num_workers
    )
    test_loader = DataLoader(
        test_dataset,
        batch_size=batch_size,
        shuffle=False,
        num_workers=num_workers
    )

    return train_loader, val_loader, test_loader