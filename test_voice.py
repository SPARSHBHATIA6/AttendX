
import numpy as np
import soundfile as sf
import io
from src.pipeline.voice_pipeline import get_voice_embedding

sr = 16000

t = np.arange(sr * 3) / sr

audio = 0.5 * np.sin(2 * np.pi * 440 * t)

buffer = io.BytesIO()

sf.write(buffer, audio, sr, format="WAV")

features = get_voice_embedding(buffer.getvalue())

if features is not None:
    print("VOICE PIPELINE WORKING")
    print("Feature dimensions:", len(features))
else:
    print("VOICE PIPELINE FAILED")
