# ml/audio/predict.py
# Load trained model and run inference on new audio files
# This is what the FastAPI backend will call

import torch
import numpy as np
import librosa
from pathlib import Path
from ml.audio.model import CoughAudioModel
from ml.preprocessing.audio_prep import extract_features, slice_audio_into_clips

ROOT = Path(__file__).parent.parent.parent
MODEL_PATH = ROOT / "saved_models" / "audio" / "best_model.pth"
SAMPLE_RATE = 16000
THRESHOLD = 0.5


class AudioCoughDetector:
    """
    Ready-to-use cough detector that loads a trained model
    and runs inference on audio files or numpy arrays.
    """

    def __init__(self, model_path=MODEL_PATH, device=None):
        if device is None:
            self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        else:
            self.device = device

        self.model = self._load_model(model_path)

        # Load threshold config
        config_path = ROOT / "saved_models" / "audio" / "threshold_config.json"
        self.threshold = THRESHOLD
        if config_path.exists():
            try:
                import json
                with open(config_path) as f:
                    cfg = json.load(f)
                    # Try "threshold" first (current config format),
                    # then "optimal_threshold" (legacy format),
                    # then fall back to hardcoded THRESHOLD
                    self.threshold = cfg.get(
                        "threshold",
                        cfg.get("optimal_threshold", THRESHOLD)
                    )
                print(f"✅ Loaded model threshold: {self.threshold} "
                      f"(from {config_path.name})")
            except Exception as e:
                print(f"Warning: Could not load threshold config: {e}")
        else:
            print(f"⚠️  No threshold config found, using default: {self.threshold}")
        print(f"✅ Audio detector loaded on {self.device}")

    def _load_model(self, model_path):
        checkpoint = torch.load(model_path, map_location=self.device, weights_only=False)
        
        if isinstance(checkpoint, dict):
            model_type = checkpoint.get('model_type', 'CoughAudioModel')
            state_dict = checkpoint.get('model_state_dict', checkpoint)
        else:
            model_type = 'CoughAudioModel'
            state_dict = checkpoint

        if model_type == 'SimpleCoughCNN':
            from ml.audio.simple_model import SimpleCoughCNN
            model = SimpleCoughCNN()
        else:
            from ml.audio.model import CoughAudioModel
            model = CoughAudioModel()

        model.load_state_dict(state_dict)
        model.to(self.device)
        model.eval()
        return model

    def predict_file(self, audio_path):
        """
        Run cough detection on an audio file.
        Returns list of detected cough events with timestamps.
        """
        # Load audio
        audio, sr = librosa.load(audio_path, sr=SAMPLE_RATE, mono=True)
        return self.predict_audio(audio, sr)

    def predict_audio(self, audio, sr=SAMPLE_RATE):
        """
        Run cough detection on a numpy audio array.
        Returns detection results with timestamps.
        """
        # Slice into 2-second clips with 50% overlap
        clip_duration = 2.0
        clip_samples = int(sr * clip_duration)
        hop_samples = clip_samples // 2  # 50% overlap
        clips = slice_audio_into_clips(audio, sr, overlap=0.5)

        results = []

        for i, clip in enumerate(clips):
            # Extract features
            features = extract_features(clip, sr)
            features_tensor = torch.FloatTensor(features).unsqueeze(0).to(self.device)

            # Get prediction
            with torch.no_grad():
                probs = self.model.predict_proba(features_tensor)

            cough_prob = probs[0][1].item()
            is_cough = cough_prob >= self.threshold

            # Calculate timestamp in original audio
            start_time = (i * hop_samples) / sr
            end_time = start_time + clip_duration

            # Calculate intensity (RMS in dB)
            rms = np.sqrt(np.mean(clip**2))
            intensity_db = 20 * np.log10(rms + 1e-8)

            if is_cough:
                results.append({
                    'timestamp_start': round(start_time, 2),
                    'timestamp_end': round(end_time, 2),
                    'confidence': round(cough_prob, 4),
                    'intensity_db': round(intensity_db, 2),
                    'severity': self._get_severity(cough_prob, intensity_db)
                })

        return {
            'cough_count': len(results),
            'cough_events': results,
            'audio_duration': len(audio) / sr
        }

    def _get_severity(self, confidence, intensity_db):
        """Classify cough severity based on confidence and intensity."""
        if confidence > 0.85 or intensity_db > -10:
            return 'severe'
        elif confidence > 0.70 or intensity_db > -20:
            return 'moderate'
        else:
            return 'mild'


# Quick test
if __name__ == "__main__":
    detector = AudioCoughDetector()
    print("Detector ready. Pass an audio file to detector.predict_file('path.wav')")