import html
import logging
import time
import qrcode
import hashlib
import pandas as pd
import streamlit as st

from io import BytesIO
from PIL import Image
from urllib.parse import urlencode

from src.components.footer import footer_dashboard
from src.components.header import header_dashboard

from src.database.db import (
    check_teacher_exists,
    create_subject,
    create_teacher,
    delete_subject,
    get_teacher_by_username,
    get_teacher_subjects,
    teacher_login,
    get_subject_students,
    save_attendance,
    get_teacher_attendance_records
)

from src.ui.base_layout import (
    style_background_dashboard,
    style_base_layout
)


def _go_home():
    st.session_state.login_type = None
    st.session_state.teacher_login_type = "login"
    st.query_params.clear()
    st.rerun()


def _set_mode(mode):
    st.session_state.teacher_login_type = mode
    st.query_params["mode"] = mode
    st.rerun()


def _top_bar(action_label, action_key, on_click):
    c1, c2 = st.columns(
        2,
        vertical_alignment="center",
        gap="xxlarge"
    )

    with c1:
        header_dashboard()

    with c2:
        if st.button(
            action_label,
            type="secondary",
            key=action_key
        ):
            on_click()


def teacher_screen():
    style_background_dashboard()
    style_base_layout()

    st.session_state.setdefault(
        "teacher_login_type",
        st.query_params.get("mode", "login")
    )

    if st.session_state.get("teacher_authenticated") is True:
        teacher_dashboard()

    elif st.session_state.teacher_login_type == "register":
        teacher_screen_register()

    else:
        teacher_screen_login()


def teacher_screen_login():
    _top_bar(
        "Go Back To Home",
        "loginbackbtn",
        _go_home
    )

    st.header(
        "Login using password",
        text_alignment="center"
    )

    st.space()

    username = st.text_input(
        "Enter username",
        placeholder="Enter your username",
        key="login_username"
    )

    password = st.text_input(
        "Enter password",
        type="password",
        placeholder="Enter password",
        key="login_password"
    )

    st.divider()

    btnc1, btnc2 = st.columns(2)

    with btnc1:
        if st.button(
            "Login",
            type="secondary",
            icon=":material/passkey:",
            key="loginbtn",
            width="stretch"
        ):
            if not username.strip() or not password:
                st.error("Please enter username and password.")

            elif len(password.encode("utf-8")) > 72:
                st.error("Invalid username or password.")

            else:
                try:
                    clean_username = username.strip()

                    if teacher_login(clean_username, password):
                        teacher = get_teacher_by_username(
                            clean_username
                        )

                        if not teacher:
                            st.error("Teacher profile not found.")
                            return

                        st.session_state.teacher_authenticated = True
                        st.session_state.teacher_username = teacher["user_name"]
                        st.session_state.teacher_data = teacher

                        st.toast(
                            f"Welcome Back, {teacher['name']}!",
                            icon="👋"
                        )

                        time.sleep(1)
                        st.rerun()

                    else:
                        st.error(
                            "Invalid username or password. Please try again."
                        )

                except Exception:
                    logging.exception("Teacher login failed")
                    st.error("Login failed. Please try again.")

    with btnc2:
        if st.button(
            "Register",
            type="primary",
            icon=":material/person_add:",
            key="registerbtn",
            width="stretch"
        ):
            _set_mode("register")

    footer_dashboard()


def register_teacher(
    username,
    password,
    confirm_password,
    name
):
    username = username.strip()
    name = name.strip()

    if not all([
        username,
        password,
        confirm_password,
        name
    ]):
        return False, "Please fill all the fields."

    if password != confirm_password:
        return False, "Passwords do not match."

    if len(password.encode("utf-8")) > 72:
        return False, "Password is too long."

    try:
        if check_teacher_exists(username):
            return False, "Username already exists."

        created = create_teacher(
            username,
            password,
            name
        )

        if created:
            return True, "Teacher registered successfully. Login Now!"

        return False, "Unable to create teacher profile."

    except Exception as e:
        logging.exception("Teacher registration failed")

        if str(getattr(e, "code", "")) == "23505":
            return False, "Username already exists."

        return False, "Registration failed. Please try again."


def teacher_screen_register():
    _top_bar(
        "Go Back To Home",
        "registerbackbtn",
        _go_home
    )

    st.header("Register your teacher profile")

    st.space()

    username = st.text_input(
        "Enter username",
        placeholder="@username",
        key="register_username"
    )

    name = st.text_input(
        "Enter name",
        placeholder="Enter your full name",
        key="register_name"
    )

    password = st.text_input(
        "Enter password",
        type="password",
        placeholder="Enter your password",
        key="register_password"
    )

    confirm = st.text_input(
        "Confirm password",
        type="password",
        placeholder="Confirm your password",
        key="register_confirm_password"
    )

    st.divider()

    btnc1, btnc2 = st.columns(2)

    with btnc1:
        if st.button(
            "Register Now",
            type="primary",
            icon=":material/person_add:",
            key="submitregisterbtn",
            width="stretch"
        ):
            ok, msg = register_teacher(
                username,
                password,
                confirm,
                name
            )

            if ok:
                st.success(msg)
                time.sleep(2)
                _set_mode("login")

            else:
                st.error(msg)

    with btnc2:
        if st.button(
            "Login instead",
            type="secondary",
            icon=":material/passkey:",
            key="backtologinbtn",
            width="stretch"
        ):
            _set_mode("login")

    footer_dashboard()


def _logout_teacher():
    for key in list(st.session_state.keys()):
        if key.startswith("attendance_") or key in (
            "teacher_authenticated",
            "teacher_username",
            "teacher_data",
            "current_teacher_tab",
            "login_username",
            "login_password",
            "register_username",
            "register_name",
            "register_password",
            "register_confirm_password"
        ):
            st.session_state.pop(key, None)

    _set_mode("login")


def attendance_styles():
    st.markdown("""
        <style>

        div[class*="st-key-attendance_"] button {
            border-radius:50px !important;
            min-height:54px !important;
            font-size:16px !important;
            font-weight:500 !important;
            color:#FFFFFF !important;
            border:none !important;
        }

        div[class*="st-key-attendance_"] button p {
            color:#FFFFFF !important;
        }

        .st-key-attendance_add button,
        .st-key-attendance_camera button,
        .st-key-attendance_done button,
        .st-key-attendance_voice button,
        .st-key-attendance_confirm button,
        .st-key-attendance_analyze_audio button {
            background:#5956E9 !important;
        }

        .st-key-attendance_clear button,
        .st-key-attendance_upload button {
            background:#000000 !important;
        }

        .st-key-attendance_analysis button,
        .st-key-attendance_discard button {
            background:#E83E9B !important;
        }

        div[class*="st-key-attendance_"] button:hover {
            filter:brightness(1.08);
        }

        div[data-testid="stDialog"] div[role="dialog"] {
            background:#FFFFFF !important;
            border-radius:24px !important;
        }

        div[data-testid="stDialog"] h2 {
            color:#292929 !important;
            font-family:Outfit,sans-serif !important;
            font-weight:600 !important;
        }

        div[data-testid="stSelectbox"]
        div[data-baseweb="select"] {
            background:#F7F7F7 !important;
            border-radius:10px !important;
        }

        div[data-testid="stSelectbox"]
        div[data-baseweb="select"] svg {
            color:#5956E9 !important;
        }

        div[data-testid="stFileUploaderDropzone"] {
            background:#F7F7F7 !important;
            border:1px solid #DDDDDD !important;
            border-radius:12px !important;
        }

        div[data-testid="stFileUploaderDropzone"] button {
            background:#E83E9B !important;
            color:#FFFFFF !important;
            border:none !important;
            border-radius:50px !important;
        }

        div[data-testid="stCameraInput"] button {
            background:#5956E9 !important;
            color:#FFFFFF !important;
            border-radius:50px !important;
            border:none !important;
        }

        div[data-testid="stImage"] img {
            border-radius:10px !important;
        }

        </style>
    """, unsafe_allow_html=True)


def add_attendance_photo(photo):
    photos = st.session_state.setdefault(
        "attendance_photos", {}
    )

    data = photo.getvalue()

    if len(data) > 10 * 1024 * 1024:
        raise ValueError("Image exceeds the 10 MB limit.")

    with Image.open(BytesIO(data)) as image:
        if image.width * image.height > 20000000:
            raise ValueError("Image resolution is too large.")

        image.verify()

    photo_id = hashlib.sha256(data).hexdigest()

    if photo_id not in photos:
        if len(photos) >= 10:
            raise ValueError("Maximum 10 photos allowed.")

        # shrink the photo so the page and the AI stay fast
        with Image.open(BytesIO(data)) as im:
            im = im.convert("RGB")
            im.thumbnail((1800, 1800))

            buf = BytesIO()
            im.save(buf, format="JPEG", quality=85)

        photos[photo_id] = buf.getvalue()

        st.toast(
            "Photo Captured",
            icon="📷"
        )


@st.dialog("Capture or upload photos")
def attendance_photo_dialog():
    attendance_styles()

    st.write(
        "Add classroom photos for attendance review"
    )

    consent = st.checkbox(
        "Permission has been obtained from everyone photographed.",
        key="attendance_photo_consent"
    )

    if not consent:
        return

    st.session_state.setdefault(
        "attendance_photo_mode",
        "camera"
    )

    st.session_state.setdefault(
        "attendance_camera_version",
        0
    )

    c1, c2 = st.columns(2)

    with c1:
        if st.button(
            "Camera",
            type="primary",
            width="stretch",
            key="attendance_camera"
        ):
            st.session_state.attendance_photo_mode = "camera"

    with c2:
        if st.button(
            "Upload photos",
            type="secondary",
            width="stretch",
            key="attendance_upload"
        ):
            st.session_state.attendance_photo_mode = "upload"

    if st.session_state.attendance_photo_mode == "camera":
        photo = st.camera_input(
            "Take Snapshot",
            key=(
                f"attendance_snapshot_"
                f"{st.session_state.attendance_camera_version}"
            )
        )

        if photo:
            try:
                add_attendance_photo(photo)

            except ValueError as e:
                st.warning(str(e))

            except Exception:
                logging.exception("Photo capture failed")
                st.error("Unable to process photo.")

    else:
        uploaded_files = st.file_uploader(
            "Choose image files",
            type=["jpg", "jpeg", "png"],
            accept_multiple_files=True,
            key="attendance_uploaded_files"
        )

        for photo in uploaded_files or []:
            try:
                add_attendance_photo(photo)

            except ValueError as e:
                st.warning(str(e))

            except Exception:
                logging.exception("Photo upload failed")
                st.error("Invalid image file.")

    st.divider()

    photos = st.session_state.get(
        "attendance_photos", {}
    )

    if photos:
        st.caption(
            f"{len(photos)} photo(s) added"
        )

    if st.button(
        "Done",
        type="primary",
        width="stretch",
        key="attendance_done"
    ):
        st.session_state.attendance_camera_version += 1
        st.rerun()


def _run_face_matching(subject_id, teacher_id, photos):
    """
    Compare faces in the classroom photos with the saved faces of the
    students enrolled in this subject.

    Returns {student_id: {"present": True, "score": 0.63, "photo": 1}}.
    Never crashes the page: on any problem it returns {} so the teacher
    can mark attendance manually.
    """
    if not photos:
        return {}

    # The AI runs only once per set of photos, not on every click.
    cache = st.session_state.setdefault(
        "attendance_match_cache", {}
    )

    cache_key = (subject_id, "face", tuple(photos.keys()))

    if cache_key in cache:
        return cache[cache_key]

    try:
        from src.ai.face_match import match_faces
        from src.database.db import get_subject_student_embeddings

    except ImportError:
        logging.exception("Face matching is not set up")
        st.warning(
            "Face AI is not set up yet. Please mark attendance manually."
        )
        return {}

    try:
        embeddings = get_subject_student_embeddings(
            subject_id,
            teacher_id
        )

        if not embeddings:
            st.info(
                "No saved student faces found for this subject. "
                "Please mark attendance manually."
            )
            return {}

        with st.spinner("AI is checking faces..."):
            results = match_faces(
                list(photos.values()),
                embeddings
            )

    except Exception:
        logging.exception("Face matching failed")
        st.error(
            "Face matching failed. Please mark attendance manually."
        )
        return {}

    cache[cache_key] = results
    return results


def _run_voice_matching(subject_id, teacher_id, audio):
    """
    Match the voices in the classroom roll-call recording with the voices
    students saved at registration.

    Returns {student_id: {"present": True, "score": 0.81, "segment": 3}}.
    Never crashes the page: on any problem it returns {}.
    """
    if not audio:
        return {}

    cache = st.session_state.setdefault(
        "attendance_match_cache", {}
    )

    audio_key = hashlib.sha256(audio).hexdigest()
    cache_key = (subject_id, "voice", audio_key)

    if cache_key in cache:
        return cache[cache_key]

    try:
        from src.ai.voice_match import match_voices
        from src.database.db import (
            get_subject_student_voice_embeddings
        )

    except ImportError:
        logging.exception("Voice matching is not set up")
        st.warning(
            "Voice AI is not set up yet. Please mark attendance manually."
        )
        return {}

    try:
        embeddings = get_subject_student_voice_embeddings(
            subject_id,
            teacher_id
        )

        if not embeddings:
            st.info(
                "No saved student voices found for this subject. "
                "Students must record a voice when they register."
            )
            return {}

        with st.spinner("AI is checking voices..."):
            results = match_voices(audio, embeddings)

    except Exception:
        logging.exception("Voice matching failed")
        st.error(
            "Voice matching failed. Please mark attendance manually."
        )
        return {}

    cache[cache_key] = results
    return results


@st.dialog("Attendance Reports", width="large")
def attendance_report_dialog(subject_id, teacher_id):
    attendance_styles()

    st.write(
        "Please review attendance before confirming."
    )

    try:
        students = get_subject_students(
            subject_id,
            teacher_id
        )

    except Exception:
        logging.exception("Unable to load students")
        st.error("Unable to load students.")
        return

    if not students:
        st.warning(
            "No students enrolled in this course"
        )
        return

    photos = st.session_state.get(
        "attendance_photos", {}
    )

    if photos:
        with st.expander("Review classroom photos"):
            cols = st.columns(3)

            for index, photo in enumerate(
                photos.values()
            ):
                with cols[index % 3]:
                    st.image(
                        photo,
                        caption=f"Photo {index + 1}",
                        width="stretch"
                    )

    audio = st.session_state.get(
        "attendance_review_audio"
    )

    if audio:
        with st.expander("Review classroom audio"):
            st.audio(audio)

    # AI steps: match faces from photos and voices from the recording
    face_results = _run_face_matching(
        subject_id,
        teacher_id,
        photos
    )

    voice_results = _run_voice_matching(
        subject_id,
        teacher_id,
        audio
    )

    rows = []

    for student in students:
        sid = student["student_id"]

        by_face = sid in face_results
        by_voice = sid in voice_results

        scores = []

        if by_face:
            scores.append(face_results[sid]["score"])

        if by_voice:
            scores.append(voice_results[sid]["score"])

        if by_face and by_voice:
            source = "Face + Voice"
        elif by_face:
            source = "Face"
        elif by_voice:
            source = "Voice"
        else:
            source = "-"

        rows.append({
            "Name": student["name"],
            "ID": sid,
            "Present": by_face or by_voice,
            "Match %": round(max(scores) * 100) if scores else 0,
            "Source": source
        })

    edited = st.data_editor(
        pd.DataFrame(rows),
        hide_index=True,
        disabled=["Name", "ID", "Match %", "Source"],
        width="stretch",
        num_rows="fixed",
        column_config={
            "Present": st.column_config.CheckboxColumn(
                "Present",
                default=False
            )
        },
        key=f"attendance_review_{subject_id}"
    )

    present_count = int(
        edited["Present"].sum()
    )

    total_count = len(edited)

    c1, c2, c3 = st.columns(3)

    with c1:
        st.metric("Total", total_count)

    with c2:
        st.metric("Present", present_count)

    with c3:
        st.metric(
            "Absent",
            total_count - present_count
        )

    reviewed = st.checkbox(
        "I have verified the attendance of every student.",
        key="attendance_review_confirmed"
    )

    c1, c2 = st.columns(2)

    with c1:
        if st.button(
            "Discard",
            width="stretch",
            key="attendance_discard"
        ):
            st.session_state.pop(
                "attendance_review_audio",
                None
            )

            st.session_state.attendance_photos = {}
            st.session_state.pop("attendance_match_cache", None)
            st.session_state.pop("attendance_review_confirmed", None)
            st.rerun()

    with c2:
        if st.button(
            "Confirm & Save",
            type="primary",
            width="stretch",
            disabled=not reviewed,
            key="attendance_confirm"
        ):
            attendance = {
                row["ID"]: bool(row["Present"])
                for _, row in edited.iterrows()
            }

            try:
                with st.spinner("Saving attendance..."):
                    save_attendance(
                        subject_id,
                        teacher_id,
                        attendance
                    )

            except Exception:
                logging.exception("Attendance save failed")
                st.error("Unable to save attendance.")
                return

            st.session_state.attendance_photos = {}
            st.session_state.pop("attendance_match_cache", None)
            st.session_state.pop("attendance_review_confirmed", None)

            st.session_state.pop(
                "attendance_review_audio",
                None
            )

            st.session_state.attendance_saved = True

            st.rerun()


@st.dialog("Voice Attendance")
def voice_attendance_dialog(subject_id, teacher_id):
    attendance_styles()

    st.write(
        "Record classroom roll call for teacher review."
    )

    st.caption(
        "Ask each student to say their name one by one, with a short "
        "pause between students. Keep the room quiet."
    )

    consent = st.checkbox(
        "Permission has been obtained from everyone recorded.",
        key="attendance_voice_consent"
    )

    if not consent:
        return

    audio = st.audio_input(
        "Record classroom audio",
        key="attendance_classroom_audio"
    )

    if audio:
        st.audio(audio.getvalue())

    if st.button(
        "Review Audio",
        type="primary",
        width="stretch",
        disabled=audio is None,
        key="attendance_analyze_audio"
    ):
        st.session_state.attendance_review_audio = (
            audio.getvalue()
        )

        st.session_state.attendance_pending_review = (
            subject_id
        )

        st.rerun()


def teacher_tab_take_attendance():
    attendance_styles()

    st.header("Take AI Attendance")

    teacher_data = st.session_state.get(
        "teacher_data"
    ) or {}

    teacher_id = teacher_data.get(
        "teacher_id"
    )

    if teacher_id is None:
        st.error("Please log in again.")
        return

    if st.session_state.pop(
        "attendance_saved", False
    ):
        st.toast(
            "Attendance taken",
            icon="✅"
        )

    try:
        subjects = get_teacher_subjects(
            teacher_id=teacher_id
        )

    except Exception:
        logging.exception("Unable to load subjects")
        st.error("Unable to load subjects.")
        return

    if not subjects:
        st.info("Create a subject first.")
        return

    subject_map = {
        subject["subject_id"]: subject
        for subject in subjects
    }

    c1, c2 = st.columns(
        [3, 1],
        vertical_alignment="bottom"
    )

    with c1:
        subject_id = st.selectbox(
            "Select Subject",
            options=list(subject_map.keys()),
            format_func=lambda sid: (
                f"{subject_map[sid]['subject_code']} - "
                f"{subject_map[sid]['name']}"
            ),
            key="attendance_selected_subject"
        )

    if (
        st.session_state.get(
            "attendance_media_subject"
        ) != subject_id
    ):
        st.session_state.attendance_photos = {}

        st.session_state.pop(
            "attendance_review_audio",
            None
        )

        st.session_state.pop(
            "attendance_pending_review",
            None
        )

        st.session_state.attendance_media_subject = (
            subject_id
        )

    with c2:
        add_clicked = st.button(
            "Add Photos",
            type="primary",
            icon=":material/add_photo_alternate:",
            width="stretch",
            key="attendance_add"
        )

    st.divider()

    photos = st.session_state.setdefault(
        "attendance_photos", {}
    )

    if photos:
        st.header("Added Photos")

        cols = st.columns(4)

        for index, photo in enumerate(
            photos.values()
        ):
            with cols[index % 4]:
                st.image(
                    photo,
                    caption=f"Photo {index + 1}",
                    width="stretch"
                )

    st.space()

    c1, c2, c3 = st.columns(3)

    with c1:
        if st.button(
            "Clear all photos",
            icon=":material/delete:",
            width="stretch",
            key="attendance_clear"
        ):
            st.session_state.attendance_photos = {}

            st.session_state.attendance_camera_version = (
                st.session_state.get(
                    "attendance_camera_version", 0
                ) + 1
            )

            st.toast("All photos cleared")
            st.rerun()

    with c2:
        review_clicked = st.button(
            "Review Attendance",
            icon=":material/analytics:",
            width="stretch",
            key="attendance_analysis"
        )

    with c3:
        voice_clicked = st.button(
            "Use Voice Attendance",
            type="primary",
            icon=":material/mic:",
            width="stretch",
            key="attendance_voice"
        )

    pending = st.session_state.pop(
        "attendance_pending_review",
        None
    )

    if add_clicked:
        attendance_photo_dialog()

    elif review_clicked or pending == subject_id:
        attendance_report_dialog(
            subject_id,
            teacher_id
        )

    elif voice_clicked:
        voice_attendance_dialog(
            subject_id,
            teacher_id
        )


@st.dialog("Create New Subject")
def _create_subject_dialog(
    teacher_id=None,
    teacher_username=None
):
    with st.form(
        "create_subject_form",
        clear_on_submit=False
    ):
        name = st.text_input(
            "Subject Name",
            placeholder="e.g. Internet of Things"
        )

        subject_code = st.text_input(
            "Subject Code",
            placeholder="e.g. CS101"
        )

        section = st.text_input(
            "Section",
            placeholder="e.g. A"
        )

        submitted = st.form_submit_button(
            "Create Subject Now",
            type="primary",
            width="stretch"
        )

    if submitted:
        if not all([
            name.strip(),
            subject_code.strip(),
            section.strip()
        ]):
            st.error("Please fill all fields.")
            return

        try:
            created = create_subject(
                name=name,
                subject_code=subject_code,
                section=section,
                teacher_id=teacher_id,
                teacher_username=teacher_username
            )

            if created:
                if created.get("teacher_id") is not None:
                    teacher_data = st.session_state.setdefault(
                        "teacher_data", {}
                    )

                    teacher_data["teacher_id"] = (
                        created["teacher_id"]
                    )

                st.session_state.current_teacher_tab = (
                    "manage_subjects"
                )

                st.toast(
                    "Subject Created Successfully!",
                    icon="✅"
                )

                st.rerun()

            else:
                st.error("Unable to create subject.")

        except Exception as e:
            logging.exception("Failed to create subject")

            if str(getattr(e, "code", "")) == "23505":
                st.error(
                    "A subject with this code/section already exists."
                )
                return

            st.error("Could not create subject.")


@st.dialog("Delete Subject")
def _delete_subject_dialog(subj):
    st.warning(
        f"Delete **{subj['name']}** ({subj['subject_code']}, "
        f"Section {subj['section']})?"
    )

    st.caption(
        "This permanently removes the subject, its student enrollments "
        "and all its attendance records. This cannot be undone."
    )

    c1, c2 = st.columns(2)

    with c1:
        if st.button(
            "Cancel",
            width="stretch",
            key=f"cancel_del_{subj['subject_id']}"
        ):
            st.rerun()

    with c2:
        if st.button(
            "Yes, Delete",
            type="primary",
            width="stretch",
            key=f"confirm_del_{subj['subject_id']}"
        ):
            teacher_data = st.session_state.get(
                "teacher_data"
            ) or {}

            teacher_id = teacher_data.get(
                "teacher_id"
            )

            try:
                if delete_subject(
                    subj["subject_id"],
                    teacher_id
                ):
                    st.toast(
                        "Subject deleted.",
                        icon="🗑️"
                    )

                    st.rerun()

                else:
                    st.error(
                        "Subject not found or not yours."
                    )

            except Exception:
                logging.exception("Failed to delete subject")
                st.error("Could not delete subject.")


@st.dialog("Share Class Link")
def share_subject_dialog(subj):
    st.header("Scan to Join")

    subject_code = str(
        subj["subject_code"]
    )

    base_url = st.secrets.get(
        "APP_URL",
        "http://localhost:8501"
    ).rstrip("/")

    params = urlencode({
        "page": "student",
        "join": subj["subject_id"]
    })

    join_url = f"{base_url}/?{params}"

    c1, c2 = st.columns(2)

    with c1:
        st.subheader("Copy Link")

        st.code(
            join_url,
            language=None
        )

        st.code(
            subject_code,
            language=None
        )

        st.info(
            "Copy this link to share on WhatsApp or Email"
        )

    with c2:
        st.subheader("Scan to Join")

        qr = qrcode.QRCode(
            version=None,
            box_size=10,
            border=4
        )

        qr.add_data(join_url)
        qr.make(fit=True)

        image = qr.make_image(
            fill_color="black",
            back_color="white"
        )

        buffer = BytesIO()

        image.save(
            buffer,
            format="PNG"
        )

        st.image(
            buffer.getvalue(),
            width="stretch"
        )

        st.caption("QR CODE for class joining")

    if base_url.startswith(
        ("http://localhost", "http://127.0.0.1")
    ):
        st.caption(
            "Local testing link. Configure APP_URL before sharing with other devices."
        )


def _render_subject_card(subj, index=0):
    safe_name = html.escape(
        str(subj["name"])
    )

    safe_code = html.escape(
        str(subj["subject_code"])
    )

    safe_section = html.escape(
        str(subj["section"])
    )

    students = subj.get(
        "total_students", 0
    )

    classes = subj.get(
        "total_classes", 0
    )

    if not subj.get(
        "student_count_available", True
    ):
        students = "—"

    if not subj.get(
        "class_count_available", True
    ):
        classes = "—"

    st.html(
        f"""
        <div style="
            background:#FFFFFF;
            border:1px solid #222222;
            border-radius:24px;
            padding:30px;
            margin-bottom:16px;
            font-family:Outfit,sans-serif;
        ">

            <h3 style="
                color:#111827;
                font-size:25px;
                font-weight:600;
                margin:0 0 30px 0;
            ">
                {safe_name}
            </h3>

            <div style="
                color:#4B5563;
                font-size:17px;
                margin-bottom:18px;
            ">
                Code :

                <span style="
                    background:#E0E3FF;
                    color:#5865F2;
                    padding:5px 10px;
                    border-radius:6px;
                ">
                    {safe_code}
                </span>

                | Section : {safe_section}
            </div>

            <div style="
                display:flex;
                align-items:center;
                gap:12px;
                flex-wrap:wrap;
            ">

                <span style="
                    background:#FFF3F8;
                    color:#222222;
                    padding:8px 14px;
                    border-radius:12px;
                    font-size:15px;
                ">
                    👥 {students} Students
                </span>

                <span style="
                    background:#FFF3F8;
                    color:#222222;
                    padding:8px 14px;
                    border-radius:12px;
                    font-size:15px;
                ">
                    🕰️ {classes} Classes
                </span>

            </div>

        </div>
        """
    )

    b1, b2 = st.columns(2)

    with b1:
        if st.button(
            f"Share Code: {subj['subject_code']}",
            type="secondary",
            icon=":material/share:",
            key=f"share_subject_{subj['subject_id']}",
            width="stretch"
        ):
            share_subject_dialog(subj)

    with b2:
        if st.button(
            "Delete Subject",
            type="secondary",
            icon=":material/delete:",
            key=f"delete_subject_{subj['subject_id']}",
            width="stretch"
        ):
            _delete_subject_dialog(subj)


def teacher_tab_manage_subjects():
    teacher_data = st.session_state.get(
        "teacher_data"
    ) or {}

    teacher_id = teacher_data.get(
        "teacher_id"
    )

    teacher_username = (
        st.session_state.get("teacher_username")
        or teacher_data.get("user_name")
    )

    try:
        if teacher_id is None and teacher_username:
            teacher = get_teacher_by_username(
                teacher_username
            )

            if teacher:
                st.session_state.teacher_data = teacher
                teacher_id = teacher.get("teacher_id")

        if teacher_id is None:
            st.error("Teacher profile could not be loaded.")
            return

    except Exception:
        logging.exception("Failed to load teacher profile")
        st.error("Unable to load teacher profile.")
        return

    head_l, head_r = st.columns(
        2,
        vertical_alignment="center"
    )

    with head_l:
        st.header("Manage Subjects")

    with head_r:
        if st.button(
            "Create New Subject",
            type="secondary",
            key="create_subject_btn",
            width="stretch"
        ):
            _create_subject_dialog(
                teacher_id=teacher_id,
                teacher_username=teacher_username
            )

    try:
        subjects = get_teacher_subjects(
            teacher_id=teacher_id,
            teacher_username=teacher_username
        )

    except Exception:
        logging.exception("Failed to fetch subjects")
        st.error("Unable to load subjects right now.")
        return

    if not subjects:
        st.info(
            "NO SUBJECTS FOUND. CREATE ONE ABOVE"
        )
        return

    for idx, subj in enumerate(subjects):
        _render_subject_card(
            subj,
            index=idx
        )

        st.space()


def teacher_tab_attendance_records():
    attendance_styles()

    st.markdown("""
    <style>
    [data-testid="stDataFrame"] {
        border-radius: 12px;
    }

    [data-testid="stDataFrame"] [data-testid="stElementToolbar"] {
        opacity: 0;
        transition: opacity 0.2s ease;
        background: white;
        padding: 5px;
        border-radius: 14px;
    }

    [data-testid="stDataFrame"]:hover [data-testid="stElementToolbar"],
    [data-testid="stDataFrame"]:focus-within [data-testid="stElementToolbar"] {
        opacity: 1;
    }

    [data-testid="stDataFrame"] [data-testid="stElementToolbar"] button {
        background: #5956E9 !important;
        color: white !important;
        border: none !important;
        border-radius: 30px !important;
        width: 65px !important;
        height: 42px !important;
        min-height: 42px !important;
        padding: 10px !important;
        margin: 0 !important;
    }

    [data-testid="stDataFrame"] [data-testid="stElementToolbar"] button:hover {
        background: #E83E9B !important;
    }

    [data-testid="stDataFrame"] [data-testid="stElementToolbar"] button svg {
        color: white !important;
    }
    </style>
    """, unsafe_allow_html=True)

    st.header("Attendance Records")

    teacher_data = st.session_state.get(
        "teacher_data"
    ) or {}

    teacher_id = teacher_data.get(
        "teacher_id"
    )

    if teacher_id is None:
        st.error("Please log in again.")
        return

    try:
        records = get_teacher_attendance_records(
            teacher_id
        )

        if not records:
            st.info(
                "No attendance records found."
            )
            return

        df = pd.DataFrame(records)

        df["Time"] = (
            pd.to_datetime(
                df["Time"],
                utc=True
            )
            .dt.tz_convert("Asia/Kolkata")
            .dt.strftime("%Y-%m-%d %I:%M %p")
        )

        st.dataframe(
            df,
            hide_index=True,
            width="stretch",
            column_config={
                "Time": st.column_config.TextColumn(
                    "Time"
                ),
                "Subject": st.column_config.TextColumn(
                    "Subject"
                ),
                "Subject Code": st.column_config.TextColumn(
                    "Subject Code"
                ),
                "Attendance Stats": st.column_config.TextColumn(
                    "Attendance Stats"
                )
            }
        )

    except Exception:
        logging.exception(
            "Unable to load attendance records"
        )

        st.error(
            "Unable to load attendance records."
        )


def teacher_dashboard():
    teacher_data = st.session_state.get(
        "teacher_data"
    )

    if not teacher_data:
        _logout_teacher()
        return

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
                f"Welcome, {teacher_data['name']}!",
                text_alignment="center"
            )

            if st.button(
                "Logout",
                type="secondary",
                icon=":material/logout:",
                key="teacherlogoutbtn"
            ):
                _logout_teacher()

    st.space()

    current_tab = st.session_state.setdefault(
        "current_teacher_tab",
        "take_attendance"
    )

    st.markdown(
        """
        <style>

        .st-key-teacher_tabs [data-testid="stHorizontalBlock"] {
            align-items:stretch !important;
            gap:0.75rem !important;
        }

        .st-key-teacher_tabs button {
            width:100% !important;
            min-height:46px !important;
            border-radius:1rem !important;
            border:none !important;
            color:#FFFFFF !important;
            transition:transform 0.2s ease,
            box-shadow 0.2s ease,
            filter 0.2s ease !important;
        }

        .st-key-teacher_tabs button[kind="tertiary"],
        .st-key-teacher_tabs button[data-testid="baseButton-tertiary"] {
            background-color:#111111 !important;
        }

        .st-key-teacher_tabs button[kind="primary"],
        .st-key-teacher_tabs button[data-testid="baseButton-primary"] {
            background-color:#5865F2 !important;
        }

        .st-key-teacher_tabs button:hover {
            transform:translateY(-3px) !important;
            filter:brightness(1.12) !important;
            box-shadow:0 8px 20px rgba(88,101,242,0.35) !important;
        }

        </style>
        """,
        unsafe_allow_html=True
    )

    with st.container(key="teacher_tabs"):
        tab1, tab2, tab3 = st.columns(
            3,
            vertical_alignment="center",
            gap="small"
        )

        with tab1:
            type1 = (
                "primary"
                if current_tab == "take_attendance"
                else "tertiary"
            )

            if st.button(
                "Take Attendance",
                type=type1,
                width="stretch",
                icon=":material/ar_on_you:",
                key="tab_take_attendance"
            ):
                st.session_state.current_teacher_tab = (
                    "take_attendance"
                )

                st.rerun()

        with tab2:
            type2 = (
                "primary"
                if current_tab == "manage_subjects"
                else "tertiary"
            )

            if st.button(
                "Manage Subjects",
                type=type2,
                width="stretch",
                icon=":material/book_ribbon:",
                key="tab_manage_subjects"
            ):
                st.session_state.current_teacher_tab = (
                    "manage_subjects"
                )

                st.session_state.attendance_photos = {}

                st.session_state.pop(
                    "attendance_review_audio",
                    None
                )

                st.rerun()

        with tab3:
            type3 = (
                "primary"
                if current_tab == "attendance_records"
                else "tertiary"
            )

            if st.button(
                "Attendance Records",
                type=type3,
                width="stretch",
                icon=":material/cards_stack:",
                key="tab_attendance_records"
            ):
                st.session_state.current_teacher_tab = (
                    "attendance_records"
                )

                st.session_state.attendance_photos = {}

                st.session_state.pop(
                    "attendance_review_audio",
                    None
                )

                st.rerun()

    st.divider()

    if current_tab == "take_attendance":
        teacher_tab_take_attendance()

    elif current_tab == "manage_subjects":
        teacher_tab_manage_subjects()

    elif current_tab == "attendance_records":
        teacher_tab_attendance_records()

    footer_dashboard()