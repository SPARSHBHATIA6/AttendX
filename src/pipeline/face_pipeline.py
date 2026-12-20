
import dlib
import numpy as np
import face_recognition_models
import streamlit as st


@st.cache_resource
def load_dlib_models():
    detector = dlib.get_frontal_face_detector()

    sp = dlib.shape_predictor(
        face_recognition_models.pose_predictor_model_location()
    )

    facerec = dlib.face_recognition_model_v1(
        face_recognition_models.face_recognition_model_location()
    )

    return detector, sp, facerec


def prepare_face_embedding(image_np):
    detector, sp, facerec = load_dlib_models()

    image_np = np.asarray(image_np, dtype=np.uint8)

    if image_np.ndim != 3 or image_np.shape[2] != 3:
        return None, "Invalid image format."

    image_np = np.ascontiguousarray(image_np)

    faces = detector(image_np, 1)

    if len(faces) == 0:
        return None, "No face detected."

    if len(faces) > 1:
        return None, "Only one face is allowed."

    shape = sp(image_np, faces[0])

    embedding = facerec.compute_face_descriptor(
        image_np,
        shape
    )

    return list(embedding), "Face detected successfully."
