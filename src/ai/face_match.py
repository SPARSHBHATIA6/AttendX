import numpy as np

from io import BytesIO
from PIL import Image, ImageOps

# Same dlib models that the student registration uses,
# so saved faces and classroom faces are directly comparable.
from src.pipeline.face_pipeline import load_dlib_models


MAX_SIDE = 2400  # shrink very large photos so detection stays fast


def _load_rgb(data):
    """Bytes -> RGB numpy image (fixes phone rotation, limits size)."""
    with Image.open(BytesIO(data)) as img:
        img = ImageOps.exif_transpose(img).convert("RGB")

        longest = max(img.size)

        if longest > MAX_SIDE:
            scale = MAX_SIDE / longest
            img = img.resize(
                (int(img.width * scale), int(img.height * scale))
            )

        return np.ascontiguousarray(np.array(img), dtype=np.uint8)


def get_face_embeddings(image_np, upsample=1):
    """Return a list of 128-number dlib embeddings, one per face found."""
    detector, sp, facerec = load_dlib_models()

    # upsample=1 helps find small faces in classroom photos
    faces = detector(image_np, upsample)

    out = []

    for face in faces:
        shape = sp(image_np, face)
        emb = facerec.compute_face_descriptor(image_np, shape)
        out.append(np.array(emb, dtype=np.float32))

    return out


def match_faces(
    photo_bytes_list,
    students,
    max_distance=0.50,
    margin=0.03
):
    """
    students: [{"student_id": "12", "embedding": [128 numbers]}, ...]
    returns:  {student_id: {"present": True, "score": 0.62, "photo": 1}}

    max_distance: smaller = stricter (dlib's usual limit is 0.6).
    margin: the best match must beat the second best by this much,
            so look-alike students are not mixed up.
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

    results = {}

    for p_index, data in enumerate(photo_bytes_list, start=1):
        try:
            img = _load_rgb(data)
        except Exception:
            continue

        for emb in get_face_embeddings(img):
            if emb.shape[0] != known.shape[1]:
                raise ValueError(
                    "Saved faces were made with a different AI model."
                )

            # distance to every enrolled student (lower = more similar)
            dists = np.linalg.norm(known - emb, axis=1)
            order = np.argsort(dists)

            best = float(dists[order[0]])
            second = (
                float(dists[order[1]])
                if len(order) > 1
                else 9.0
            )

            if best <= max_distance and (second - best) >= margin:
                sid = ids[order[0]]
                score = max(0.0, 1.0 - best)

                if sid not in results or score > results[sid]["score"]:
                    results[sid] = {
                        "present": True,
                        "score": score,
                        "photo": p_index,
                    }

    return results