import io
import numpy as np
import librosa
import soundfile as sf

# Same pipeline the student registration uses, so saved voices
# and classroom voices are made the same way.
from src.pipeline.voice_pipeline import get_voice_embedding


SAMPLE_RATE = 16000


def _split_speech(audio_bytes, top_db=30, min_sec=0.5, max_segments=80):
    """Cut the recording into separate spoken parts (split on silence)."""
    y, _ = librosa.load(
        io.BytesIO(audio_bytes),
        sr=SAMPLE_RATE,
        mono=True
    )

    parts = librosa.effects.split(y, top_db=top_db)

    segments = []

    for start, end in parts:
        if (end - start) / SAMPLE_RATE >= min_sec:
            segments.append(y[start:end])

    return segments[:max_segments]


def _to_wav_bytes(segment):
    buf = io.BytesIO()
    sf.write(buf, segment, SAMPLE_RATE, format="WAV")
    return buf.getvalue()


def match_voices(
    audio_bytes,
    students,
    threshold=0.75,
    margin=0.05
):
    """
    audio_bytes: classroom roll-call recording (each student speaks in turn)
    students:    [{"student_id": "12", "embedding": [..numbers..]}, ...]
    returns:     {student_id: {"present": True, "score": 0.81, "segment": 3}}

    threshold: higher = stricter.
    margin: best match must beat the second best by this much.
    """
    students = [
        s for s in students
        if s.get("embedding") is not None
    ]

    if not students:
        return {}

    ids = [s["student_id"] for s in students]

    known = np.array(
        [s["embedding"] for s in students],
        dtype=np.float32
    )

    norms = np.linalg.norm(known, axis=1, keepdims=True)
    known = known / np.where(norms == 0, 1, norms)

    results = {}

    for index, segment in enumerate(_split_speech(audio_bytes), start=1):
        try:
            emb = get_voice_embedding(_to_wav_bytes(segment), min_seconds=0.5, quiet=True)
        except Exception:
            continue

        if emb is None:
            continue

        emb = np.asarray(emb, dtype=np.float32).flatten()

        if emb.shape[0] != known.shape[1]:
            raise ValueError(
                "Saved voices were made with a different AI model."
            )

        norm = np.linalg.norm(emb)

        if norm == 0:
            continue

        emb = emb / norm

        scores = known @ emb
        order = np.argsort(scores)[::-1]

        best = float(scores[order[0]])
        second = (
            float(scores[order[1]])
            if len(order) > 1
            else -1.0
        )

        if best >= threshold and (best - second) >= margin:
            sid = ids[order[0]]

            if sid not in results or best > results[sid]["score"]:
                results[sid] = {
                    "present": True,
                    "score": best,
                    "segment": index,
                }

    return results