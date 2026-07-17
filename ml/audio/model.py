# ml/audio/model.py
# CNN-LSTM model for audio cough detection
#
# Architecture:
# Input (3, 40, 128)
#   → CNN: extracts local patterns in frequency and time
#   → LSTM: learns temporal sequences across CNN output
#   → Multi-Head Attention: focuses on most relevant time steps
#   → Classifier: outputs cough probability

import torch
import torch.nn as nn
import torch.nn.functional as F


class ConvBlock(nn.Module):
    """
    A single convolutional block:
    Conv2D → BatchNorm → ReLU → MaxPool → Dropout

    Why BatchNorm: normalizes activations so training is stable
    Why Dropout: randomly zeros neurons to prevent overfitting
    """

    def __init__(self, in_channels, out_channels, kernel_size=3,
                 pool_size=(2, 2), dropout=0.2):
        super().__init__()

        self.conv = nn.Conv2d(
            in_channels, out_channels,
            kernel_size=kernel_size,
            padding=kernel_size//2  # 'same' padding to preserve size
        )
        self.bn = nn.BatchNorm2d(out_channels)
        self.relu = nn.ReLU(inplace=True)
        self.pool = nn.MaxPool2d(pool_size)
        self.dropout = nn.Dropout2d(dropout)

    def forward(self, x):
        x = self.conv(x)
        x = self.bn(x)
        x = self.relu(x)
        x = self.pool(x)
        x = self.dropout(x)
        return x


class ResidualConvBlock(nn.Module):
    """
    Convolutional block with a residual (skip) connection.
    Helps gradient flow through deeper networks.

    If input and output channel counts differ, a 1×1 conv adapts the skip path.
    """

    def __init__(self, in_channels, out_channels, kernel_size=3,
                 pool_size=(2, 2), dropout=0.2):
        super().__init__()

        self.conv = nn.Conv2d(
            in_channels, out_channels,
            kernel_size=kernel_size,
            padding=kernel_size // 2
        )
        self.bn = nn.BatchNorm2d(out_channels)
        self.relu = nn.ReLU(inplace=True)
        self.pool = nn.MaxPool2d(pool_size)
        self.dropout = nn.Dropout2d(dropout)

        # 1×1 conv to match channel dimensions on the skip path
        if in_channels != out_channels:
            self.skip = nn.Sequential(
                nn.Conv2d(in_channels, out_channels, kernel_size=1),
                nn.BatchNorm2d(out_channels)
            )
        else:
            self.skip = nn.Identity()

    def forward(self, x):
        identity = self.skip(x)
        out = self.conv(x)
        out = self.bn(out)
        # Add residual before ReLU (pre-pooling residual)
        out = out + identity
        out = self.relu(out)
        out = self.pool(out)
        out = self.dropout(out)
        return out


class MultiHeadAttention(nn.Module):
    """
    Multi-head attention over temporal sequence.
    Uses n_heads independent attention heads, then concatenates their outputs.
    Better than single-head: each head can focus on different temporal patterns.
    """

    def __init__(self, input_size, n_heads=2):
        super().__init__()
        self.n_heads = n_heads
        self.head_dim = input_size // n_heads
        assert input_size % n_heads == 0, "input_size must be divisible by n_heads"

        self.attention_heads = nn.ModuleList([
            nn.Linear(self.head_dim, 1) for _ in range(n_heads)
        ])

    def forward(self, x):
        """
        x shape: (batch, seq_len, input_size)
        returns: (batch, input_size) — weighted sum across time
        """
        batch_size, seq_len, _ = x.shape

        # Split into heads: (batch, seq_len, n_heads, head_dim)
        x_split = x.view(batch_size, seq_len, self.n_heads, self.head_dim)

        contexts = []
        for i, attn in enumerate(self.attention_heads):
            head_input = x_split[:, :, i, :]          # (batch, seq_len, head_dim)
            scores = attn(head_input)                  # (batch, seq_len, 1)
            weights = F.softmax(scores, dim=1)         # normalize across time
            context = (head_input * weights).sum(dim=1) # (batch, head_dim)
            contexts.append(context)

        # Concatenate all heads: (batch, input_size)
        return torch.cat(contexts, dim=1)


class CoughAudioModel(nn.Module):
    """
    Improved CNN-LSTM model for cough detection from MFCC features.

    Key improvements over the original:
    - Time axis preserved longer (pool (2,1) in early blocks) so LSTM
      sees 32 time steps instead of 8
    - 5 CNN blocks with progressive dropout for richer features
    - Residual connections in blocks 3 and 4 for better gradient flow
    - Multi-head attention (2 heads) for better temporal focus
    - Deeper classifier with BatchNorm

    Input shape:  (batch, 3, 40, 128)
    Output shape: (batch, 2)
    """

    def __init__(self, n_classes=2, lstm_hidden=128, lstm_layers=2,
                 dropout=0.4):
        super().__init__()

        # ── CNN FEATURE EXTRACTOR ────────────────────────────────
        # Blocks 1–2: pool only on freq axis (2,1) to preserve time resolution
        # Blocks 3–5: pool on both axes (2,2)

        # Block 1: (3, 40, 128) → (32, 20, 128)   pool (2,1)
        self.conv1 = ConvBlock(3, 32, kernel_size=3, pool_size=(2, 1),
                               dropout=0.1)

        # Block 2: (32, 20, 128) → (64, 10, 128)  pool (2,1)
        self.conv2 = ConvBlock(32, 64, kernel_size=3, pool_size=(2, 1),
                               dropout=0.15)

        # Block 3: (64, 10, 128) → (128, 5, 64)   pool (2,2) + residual
        self.conv3 = ResidualConvBlock(64, 128, kernel_size=3, pool_size=(2, 2),
                                       dropout=0.2)

        # Block 4: (128, 5, 64) → (256, 2, 32)    pool (2,2) + residual
        self.conv4 = ResidualConvBlock(128, 256, kernel_size=3, pool_size=(2, 2),
                                       dropout=0.25)

        # Block 5: (256, 2, 32) → (512, 1, 16)    pool (2,2)
        self.conv5 = ConvBlock(256, 512, kernel_size=3, pool_size=(2, 2),
                               dropout=0.3)

        # After 5 conv blocks: feature map is (batch, 512, 1, 16)
        # Reshape for LSTM: time=16, features=512*1=512
        # LSTM sees a sequence of length 16 (vs only 8 before)

        # ── LSTM TEMPORAL MODELER ────────────────────────────────
        self.lstm = nn.LSTM(
            input_size=512,           # 512 channels × 1 freq bin
            hidden_size=lstm_hidden,  # 128 hidden units
            num_layers=lstm_layers,   # 2 stacked LSTM layers
            batch_first=True,
            bidirectional=True,
            dropout=dropout if lstm_layers > 1 else 0
        )

        lstm_output_size = lstm_hidden * 2  # bidirectional: 128 × 2 = 256

        # ── MULTI-HEAD ATTENTION ─────────────────────────────────
        self.attention = MultiHeadAttention(lstm_output_size, n_heads=2)

        # ── CLASSIFIER ───────────────────────────────────────────
        self.classifier = nn.Sequential(
            nn.Linear(lstm_output_size, 128),
            nn.BatchNorm1d(128),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(128, 64),
            nn.BatchNorm1d(64),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(64, n_classes)
        )

    def forward(self, x):
        """
        Forward pass through the network.

        x shape: (batch, 3, 40, 128)
        """
        batch_size = x.size(0)

        # ── CNN ──────────────────────────────────────────────────
        x = self.conv1(x)   # → (batch, 32,  20, 128)
        x = self.conv2(x)   # → (batch, 64,  10, 128)
        x = self.conv3(x)   # → (batch, 128,  5,  64)
        x = self.conv4(x)   # → (batch, 256,  2,  32)
        x = self.conv5(x)   # → (batch, 512,  1,  16)

        # Reshape for LSTM
        # Permute: (batch, channels, freq, time) → (batch, time, channels*freq)
        x = x.permute(0, 3, 1, 2)                    # → (batch, 16, 512, 1)
        x = x.reshape(batch_size, x.size(1), -1)      # → (batch, 16, 512)

        # ── LSTM ─────────────────────────────────────────────────
        lstm_out, _ = self.lstm(x)  # → (batch, 16, 256)

        # ── MULTI-HEAD ATTENTION ─────────────────────────────────
        context = self.attention(lstm_out)  # → (batch, 256)

        # ── CLASSIFY ─────────────────────────────────────────────
        output = self.classifier(context)  # → (batch, 2)

        return output

    def predict_proba(self, x):
        """
        Get probability scores instead of raw logits.
        Used during inference.
        """
        with torch.no_grad():
            logits = self.forward(x)
            probs = F.softmax(logits, dim=1)
        return probs


def count_parameters(model):
    """Print total number of trainable parameters."""
    total = sum(p.numel() for p in model.parameters() if p.requires_grad)
    print(f"Total trainable parameters: {total:,}")
    return total


# Quick test
if __name__ == "__main__":
    model = CoughAudioModel()
    count_parameters(model)

    # Test forward pass
    dummy_input = torch.randn(4, 3, 40, 128)  # batch of 4
    output = model(dummy_input)
    print(f"Input shape:  {dummy_input.shape}")
    print(f"Output shape: {output.shape}")
    print(f"Output (logits): {output}")

    probs = model.predict_proba(dummy_input)
    print(f"Probabilities: {probs}")