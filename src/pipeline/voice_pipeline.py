import io
import logging
import librosa
import numpy as np
import torch
import streamlit as st

from resemblyzer import VoiceEncoder


@st.cache_resource
def _load_encoder():
    # Resemblyzer's bundled model uses an old file format that
    # PyTorch 2.6+ blocks by default. The file comes with the
    # package itself, so allowing it for this one load is safe.
    original_load = torch.load

    def patched_load(*args, **kwargs):
        kwargs["weights_only"] = False
        return original_load(*args, **kwargs)

    torch.load = patched_load

    try:
        return VoiceEncoder(device="cpu")
    finally:
        torch.load = original_load


def get_voice_embedding(audio_bytes, min_seconds=1.0, quiet=False):
    def fail(message):
        if not quiet:
            st.error(message)
        return None

    try:
        if not audio_bytes:
            return None

        audio, sr = librosa.load(io.BytesIO(audio_bytes), sr=16000, mono=True)

        if len(audio) < sr * min_seconds:
            return fail("Please record at least one second of audio.")

        if np.max(np.abs(audio)) < 0.001:
            return fail("No clear audio detected.")

        audio, _ = librosa.effects.trim(audio, top_db=30)

        if len(audio) < sr * 0.3:
            return fail("Audio is too short.")

        # volume normalisation so quiet and loud recordings compare fairly
        peak = np.max(np.abs(audio))
        audio = (audio / peak * 0.9).astype(np.float32)

        embedding = _load_encoder().embed_utterance(audio)

        if not np.all(np.isfinite(embedding)):
            return None

        return embedding.astype(np.float32).tolist()

    except Exception as e:
        logging.exception("Voice processing failed")
        return fail(f"Voice processing failed: {type(e).__name__}: {e}")