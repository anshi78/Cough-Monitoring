# ml/audio/simple_model.py
# Simple CNN for audio cough detection
# Deliberately simple — avoids collapse issues
# Input: (batch, 3, 40, 128) MFCC features
# Output: (batch, 2)

import torch
import torch.nn as nn
import torch.nn.functional as F


class SimpleCoughCNN(nn.Module):
    """
    Simple 4-block CNN without LSTM.
    More stable training than CNN-LSTM for small datasets.
    """

    def __init__(self, dropout=0.5):
        super().__init__()

        # Block 1: (3, 40, 128) -> (32, 20, 64)
        self.block1 = nn.Sequential(
            nn.Conv2d(3, 32, kernel_size=3, padding=1),
            nn.BatchNorm2d(32),
            nn.ReLU(),
            nn.MaxPool2d(2),
            nn.Dropout2d(0.1)
        )

        # Block 2: (32, 20, 64) -> (64, 10, 32)
        self.block2 = nn.Sequential(
            nn.Conv2d(32, 64, kernel_size=3, padding=1),
            nn.BatchNorm2d(64),
            nn.ReLU(),
            nn.MaxPool2d(2),
            nn.Dropout2d(0.1)
        )

        # Block 3: (64, 10, 32) -> (128, 5, 16)
        self.block3 = nn.Sequential(
            nn.Conv2d(64, 128, kernel_size=3, padding=1),
            nn.BatchNorm2d(128),
            nn.ReLU(),
            nn.MaxPool2d(2),
            nn.Dropout2d(0.2)
        )

        # Block 4: (128, 5, 16) -> (256, 2, 8)
        self.block4 = nn.Sequential(
            nn.Conv2d(128, 256, kernel_size=3, padding=1),
            nn.BatchNorm2d(256),
            nn.ReLU(),
            nn.MaxPool2d(2),
            nn.Dropout2d(0.2)
        )

        # Global average pooling -> (256,)
        self.gap = nn.AdaptiveAvgPool2d(1)

        # Classifier
        self.classifier = nn.Sequential(
            nn.Flatten(),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(128, 2)
        )

    def forward(self, x):
        x = self.block1(x)
        x = self.block2(x)
        x = self.block3(x)
        x = self.block4(x)
        x = self.gap(x)
        x = self.classifier(x)
        return x

    def predict_proba(self, x):
        with torch.no_grad():
            logits = self.forward(x)
            return F.softmax(logits, dim=1)