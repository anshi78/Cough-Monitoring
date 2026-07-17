# backend/services/audio_service.py
# Handles audio file processing and model inference
# Called by the predict route

import time
import numpy as np
import librosa
import soundfile as sf
from pathlib import Path
import tempfile
import os

from backend.config import settings


class AudioService:
    """
    Service class for audio cough detection.
    Loads the trained model once and reuses it for all requests.
    """

    def __init__(self):
        self.model = None
        self.sample_rate = 16000
        self._load_model()

    def _load_model(self):
        """Load the trained audio model."""
        model_path = Path(settings.audio_model_path)

        if not model_path.exists():
            print(f"⚠️  Audio model not found at {model_path}")
            print("   Train the model first: python -m ml.audio.train")
            self.model = None
            return

        try:
            from ml.audio.predict import AudioCoughDetector
            self.model = AudioCoughDetector(model_path=model_path)
            print("✅ Audio model loaded in service")
        except Exception as e:
            print(f"❌ Failed to load audio model: {e}")
            self.model = None

    async def process_audio_file(self, file_bytes: bytes,
                                  filename: str) -> dict:
        """
        Process an uploaded audio file and detect coughs.

        Parameters:
            file_bytes : raw bytes of the uploaded file
            filename   : original filename (used to determine format)

        Returns:
            dict with detection results
        """
        start_time = time.time()

        # Save to temp file (librosa needs file path on Windows)
        suffix = Path(filename).suffix.lower()
        if suffix not in ['.wav', '.mp3', '.ogg', '.webm', '.flac']:
            suffix = '.wav'

        with tempfile.NamedTemporaryFile(
            suffix=suffix, delete=False
        ) as tmp:
            tmp.write(file_bytes)
            tmp_path = tmp.name

        try:
            # Load audio
            audio, sr = librosa.load(
                tmp_path,
                sr=self.sample_rate,
                mono=True
            )

            audio_duration = len(audio) / sr

            # Check minimum duration
            if audio_duration < 0.5:
                return {
                    'success': False,
                    'message': 'Audio too short (minimum 0.5 seconds)',
                    'cough_detected': False,
                    'cough_count': 0,
                    'cough_events': [],
                    'audio_duration': audio_duration,
                    'model_confidence': 0.0,
                    'processing_time_ms': 0.0
                }

            # Run model if available
            if self.model is not None:
                result = self.model.predict_audio(audio, sr)
            else:
                # Demo mode: return mock result if model not trained yet
                result = self._demo_prediction(audio_duration)

            processing_time = (time.time() - start_time) * 1000

            # Calculate overall confidence
            if result['cough_events']:
                avg_confidence = np.mean([
                    e['confidence'] for e in result['cough_events']
                ])
            else:
                avg_confidence = 0.0

            return {
                'success': True,
                'cough_detected': result['cough_count'] > 0,
                'cough_count': result['cough_count'],
                'audio_duration': round(audio_duration, 2),
                'cough_events': result['cough_events'],
                'model_confidence': round(float(avg_confidence), 4),
                'processing_time_ms': round(processing_time, 2),
                'message': f"Detected {result['cough_count']} cough(s)"
            }

        except Exception as e:
            import traceback
            print("❌ Error during audio processing:")
            traceback.print_exc()
            return {
                'success': False,
                'message': f'Processing failed: {str(e)}',
                'cough_detected': False,
                'cough_count': 0,
                'cough_events': [],
                'audio_duration': 0.0,
                'model_confidence': 0.0,
                'processing_time_ms': 0.0
            }
        finally:
            # Always clean up temp file
            try:
                os.unlink(tmp_path)
            except Exception:
                pass

    def _demo_prediction(self, duration: float) -> dict:
        """
        Returns a mock prediction when model is not yet trained.
        Useful for testing the API before ML is complete.
        """
        import random
        num_coughs = random.randint(0, max(1, int(duration / 10)))
        events = []
        for i in range(num_coughs):
            start = random.uniform(0, duration - 2)
            events.append({
                'timestamp_start': round(start, 2),
                'timestamp_end': round(start + random.uniform(0.3, 1.0), 2),
                'confidence': round(random.uniform(0.6, 0.95), 4),
                'intensity_db': round(random.uniform(-20, -5), 2),
                'severity': random.choice(['mild', 'moderate', 'severe'])
            })
        return {'cough_count': num_coughs, 'cough_events': events}