import time
import hashlib
import logging
import numpy as np
import streamlit as st

from html import escape
from PIL import Image

from src.ui.base_layout import (
    style_background_dashboard,
    style_base_layout
)

from src.components.header import header_dashboard
from src.components.footer import footer_dashboard
from src.pipeline.face_pipeline import prepare_face_embedding
from src.pipeline.voice_pipeline import get_voice_embedding

from src.database.db import (
    check_student_exists,
    create_student,
    get_student_by_id,
    get_all_face_embeddings,
    get_subject_by_code,
    check_enrollment,
    enroll_student,
    get_enrolled_subjects,
    unenroll_student,
)


FACE_MAX_DISTANCE = 0.50   # smaller = stricter (dlib's usual limit is 0.6)
FACE_MARGIN = 0.03         # best match must beat the second best by this much


def find_matching_student(embedding):
    query = np.asarray(embedding, dtype=np.float32)

    known = get_all_face_embeddings()

    if not known:
        return None

    ids = [student_id for student_id, _ in known]
    vectors = np.array(
        [vec for _, vec in known],
        dtype=np.float32
    )

    if vectors.shape[1] != query.shape[0]:
        return None

    dists = np.linalg.norm(vectors - query, axis=1)
    order = np.argsort(dists)

    best = float(dists[order[0]])
    second = (
        float(dists[order[1]])
        if len(order) > 1
        else 9.0
    )

    if best <= FACE_MAX_DISTANCE and (second - best) >= FACE_MARGIN:
        return ids[order[0]]

    return None


def scan_face(photo):
    img = np.array(Image.open(photo).convert("RGB"))
    embedding, message = prepare_face_embedding(img)

    if embedding is None:
        return {
            "status": "no_face",
            "message": message
        }

    student_id = find_matching_student(embedding)

    if student_id:
        return {
            "status": "matched",
            "student_id": student_id
        }

    return {
        "status": "new",
        "embedding": embedding
    }


def student_screen():
    style_background_dashboard()
    style_base_layout()

    st.session_state.setdefault("camera_version", 0)

    if st.session_state.get("student_authenticated"):
        student_dashboard()
        return

    c1, c2 = st.columns(
        2,
        vertical_alignment="center"
    )

    with c1:
        header_dashboard()

    with c2:
        if st.button(
            "Go Back To Home",
            type="secondary"
        ):
            st.session_state.login_type = None
            st.query_params.clear()
            st.rerun()

    st.header(
        "Login using FaceID",
        text_alignment="center"
    )

    st.caption(
        "Camera images are processed temporarily."
    )

    photo_source = st.camera_input(
        "Position your face in the center",
        key=f"student_camera_{st.session_state.camera_version}"
    )

    if photo_source:
        consent = st.checkbox(
            "Allow temporary face processing"
        )

        if consent:
            try:
                photo_key = hashlib.md5(
                    photo_source.getvalue()
                ).hexdigest()

                if st.session_state.get("scan_key") != photo_key:
                    with st.spinner("AI is scanning..."):
                        st.session_state.scan_result = scan_face(
                            photo_source
                        )

                    st.session_state.scan_key = photo_key

                result = st.session_state.scan_result

                if result["status"] == "no_face":
                    st.warning(result["message"])

                elif result["status"] == "matched":
                    student = get_student_by_id(
                        result["student_id"]
                    )

                    if student:
                        complete_login(student)

                    else:
                        st.error(
                            "Student profile not found."
                        )

                else:
                    st.info(
                        "Face not recognised. Please register."
                    )

                    register_student(
                        result["embedding"]
                    )

            except Exception:
                logging.exception("Face login failed")
                st.error("Unable to process request.")

    footer_dashboard()


def register_student(face_embedding):
    with st.container(border=True):
        st.header("Register New Profile")

        student_id = st.text_input(
            "Student ID",
            placeholder="Enter registration number"
        ).strip().upper()

        new_name = st.text_input(
            "Enter your name",
            placeholder="Enter your full name"
        )

        password = st.text_input(
            "Create Password",
            type="password"
        )

        st.subheader("Optional: Voice Enrollment")

        st.caption(
            "Audio is processed temporarily."
        )

        audio_data = None

        if st.checkbox(
            "Allow temporary voice processing"
        ):
            audio_data = st.audio_input(
                "Record a short phrase like I am present, my name is..."
            )

        if st.button(
            "Create Account",
            type="primary",
            width="stretch"
        ):
            if not student_id or not new_name.strip() or not password:
                st.warning(
                    "Please fill all required fields."
                )
                return

            if len(password.encode("utf-8")) > 72:
                st.warning("Password is too long.")
                return

            try:
                if check_student_exists(student_id):
                    st.error(
                        "This Student ID is already registered."
                    )
                    return

                with st.spinner("Creating profile..."):
                    voice_embedding = None

                    if audio_data:
                        voice_embedding = get_voice_embedding(
                            audio_data.getvalue()
                        )

                    created = create_student(
                        student_id=student_id,
                        password=password,
                        name=new_name.strip(),
                        face_embedding=face_embedding,
                        voice_embedding=voice_embedding,
                    )

                if created:
                    student = get_student_by_id(student_id)

                    if student:
                        complete_login(student)

                    else:
                        st.error(
                            "Unable to load student profile."
                        )

                else:
                    st.error(
                        "Unable to create account."
                    )

            except Exception:
                logging.exception("Registration failed")
                st.error("Registration failed.")


def complete_login(student):
    st.session_state.student_authenticated = True
    st.session_state.student_data = student
    st.session_state.student_id = student["student_id"]

    st.toast(
        f"Welcome {student['name']}!",
        icon="👋"
    )

    time.sleep(1)
    st.rerun()


def _logout_student():
    for key in (
        "student_authenticated",
        "student_data",
        "student_id",
        "scan_key",
        "scan_result",
        "enrolled_subjects",
        "enrollment_success",
        "unenrollment_success",
        "enroll_subject_code",
    ):
        st.session_state.pop(key, None)

    st.session_state.camera_version = (
        st.session_state.get("camera_version", 0) + 1
    )

    st.rerun()


@st.dialog("Enroll in Subject")
def enroll_dialog():
    st.write(
        "Enter the subject code provided by your teacher to enroll"
    )

    subject_code = st.text_input(
        "Subject Code",
        placeholder="Eg. CS101",
        key="enroll_subject_code"
    ).strip().upper()

    if st.button(
        "Enroll now",
        type="primary",
        width="stretch",
        key="enroll_now_btn"
    ):
        if not subject_code:
            st.warning("Please enter a subject code.")
            return

        student_id = st.session_state.get("student_id")

        if not student_id:
            st.error("Please log in again.")
            return

        try:
            subject = get_subject_by_code(subject_code)

            if not subject:
                st.error("Invalid subject code.")
                return

            subject_id = subject["subject_id"]

            if check_enrollment(student_id, subject_id):
                st.warning("You are already enrolled.")
                return

            with st.spinner("Enrolling in subject..."):
                enrolled = enroll_student(
                    student_id,
                    subject_id
                )

            if not enrolled:
                st.error("Unable to enroll in subject.")
                return

        except ValueError as e:
            st.error(str(e))
            return

        except Exception as e:
            logging.exception("Enrollment failed")
            st.error(f"Enrollment failed: {str(e)}")
            return

        st.session_state.enrollment_success = True
        st.rerun()


def subject_card(code, subject):
    st.markdown("""
        <style>

        .subject-card {
            background-color: #FFFFFF;
            border: 1px solid #000000;
            border-radius: 26px;
            padding: 46px 32px 30px 32px;
            min-height: 270px;
            margin-bottom: 16px;
            box-sizing: border-box;
        }

        .subject-title {
            font-size: 28px;
            font-weight: 600;
            line-height: 1.3;
            color: #192A3A;
            margin-bottom: 34px;
            overflow-wrap: anywhere;
        }

        .subject-details {
            font-size: 19px;
            color: #607483;
            margin-bottom: 18px;
        }

        .subject-code {
            background-color: #E1E3FF;
            color: #5956E9;
            padding: 4px 10px;
            border-radius: 6px;
        }

        .attendance-row {
            display: flex;
            flex-wrap: wrap;
            gap: 10px;
        }

        .attendance-badge {
            background-color: #FDF3F9;
            color: #292929;
            font-size: 16px;
            padding: 10px 16px;
            border-radius: 15px;
            white-space: nowrap;
        }

        div[class*="st-key-unenroll_"] button {
            background-color: #000000 !important;
            color: #FFFFFF !important;
            border: 1px solid #000000 !important;
            border-radius: 50px !important;
            min-height: 54px !important;
            font-size: 16px !important;
            font-weight: 500 !important;
            width: 100% !important;
        }

        div[class*="st-key-unenroll_"] button:hover {
            background-color: #222222 !important;
            color: #FFFFFF !important;
            border-color: #222222 !important;
        }

        div[class*="st-key-unenroll_"] button p {
            color: #FFFFFF !important;
        }

        </style>
    """, unsafe_allow_html=True)

    st.markdown(f"""
        <div class="subject-card">
            <div class="subject-title">
                {escape(str(subject["name"]))}
            </div>
            <div class="subject-details">
                Code :
                <span class="subject-code">
                    {escape(str(code))}
                </span>
                Section : {escape(str(subject["section"]))}
            </div>
            <div class="attendance-row">
                <span class="attendance-badge">
                    🗓️ {escape(str(subject["total"]))} Total
                </span>
                <span class="attendance-badge">
                    ✅ {escape(str(subject["attended"]))} Attended
                </span>
            </div>
        </div>
    """, unsafe_allow_html=True)

    if st.button(
        "Unenroll from this course",
        icon=":material/delete_forever:",
        type="secondary",
        width="stretch",
        key=f"unenroll_{subject['subject_id']}"
    ):
        student_id = st.session_state.get("student_id")

        if not student_id:
            st.error("Please log in again.")
            return

        try:
            with st.spinner("Unenrolling..."):
                removed = unenroll_student(
                    student_id,
                    subject["subject_id"]
                )

            if not removed:
                st.error("Unable to unenroll.")
                return

        except Exception:
            logging.exception("Unenrollment failed")
            st.error("Something went wrong.")
            return

        st.session_state.unenrollment_success = True
        st.rerun()


def student_dashboard():
    student_data = st.session_state.get("student_data")

    if not student_data:
        _logout_student()
        return

    if st.session_state.pop("enrollment_success", False):
        st.toast(
            "Successfully enrolled!",
            icon="✅"
        )

    if st.session_state.pop("unenrollment_success", False):
        st.toast(
            "Successfully unenrolled!",
            icon="✅"
        )

    c1, c2 = st.columns(
        2,
        vertical_alignment="center",
        gap="xxlarge"
    )

    with c1:
        header_dashboard()

    with c2:
        with st.container(
            horizontal_alignment="center"
        ):
            st.subheader(
                f"Welcome, {student_data['name']}!",
                text_alignment="center"
            )

            if st.button(
                "Logout",
                type="secondary",
                icon=":material/logout:",
                key="studentlogoutbtn"
            ):
                _logout_student()

    st.space()

    c1, c2 = st.columns(
        2,
        vertical_alignment="center"
    )

    with c1:
        st.header("Your Enrolled Subjects")

    with c2:
        if st.button(
            "Enroll in Subject",
            type="primary",
            width="stretch",
            key="enroll_subject_btn"
        ):
            enroll_dialog()

    st.space()

    try:
        subjects = get_enrolled_subjects(
            student_data["student_id"]
        )

        if not subjects:
            st.info(
                "You have not enrolled in any subjects yet."
            )

        else:
            cols = st.columns(3)

            for index, subject in enumerate(
                subjects.values()
            ):
                with cols[index % 3]:
                    subject_card(
                        subject["code"],
                        subject
                    )

    except Exception:
        logging.exception("Unable to load enrolled subjects")
        st.error("Unable to load enrolled subjects.")

    footer_dashboard()