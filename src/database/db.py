import json
import logging
import bcrypt
import numpy as np
import uuid

from datetime import datetime, timezone
from src.database.config import supabase


MAX_BCRYPT_BYTES = 72


def _to_list(vec):
    if vec is None:
        return None

    return np.asarray(vec, dtype=np.float32).tolist()


def hash_pass(pwd):
    if not pwd or len(pwd.encode("utf-8")) > MAX_BCRYPT_BYTES:
        raise ValueError("Invalid password length.")

    return bcrypt.hashpw(
        pwd.encode("utf-8"),
        bcrypt.gensalt()
    ).decode("utf-8")


def check_pass(pwd, hashed):
    if not pwd or not hashed:
        return False

    if len(pwd.encode("utf-8")) > MAX_BCRYPT_BYTES:
        return False

    try:
        return bcrypt.checkpw(
            pwd.encode("utf-8"),
            hashed.encode("utf-8")
        )

    except (ValueError, TypeError):
        return False


def _exists(table, column, value):
    res = (
        supabase.table(table)
        .select(column)
        .eq(column, value.strip())
        .limit(1)
        .execute()
    )

    return bool(res.data)


def _verify_login(table, column, value, password):
    res = (
        supabase.table(table)
        .select("password_hash")
        .eq(column, value.strip())
        .limit(1)
        .execute()
    )

    return bool(res.data) and check_pass(
        password,
        res.data[0].get("password_hash")
    )


def check_teacher_exists(username):
    return _exists(
        "teachers",
        "user_name",
        username
    )


def get_teacher_by_username(username):
    res = (
        supabase.table("teachers")
        .select("teacher_id, user_name, name")
        .eq("user_name", username.strip())
        .limit(1)
        .execute()
    )

    return res.data[0] if res.data else None


def create_teacher(username, password, name):
    data = {
        "user_name": username.strip(),
        "password_hash": hash_pass(password),
        "name": name.strip()
    }

    return (
        supabase.table("teachers")
        .insert(data)
        .execute()
        .data
    )


def teacher_login(username, password):
    return _verify_login(
        "teachers",
        "user_name",
        username,
        password
    )


def check_student_exists(student_id):
    return _exists(
        "students",
        "student_id",
        student_id
    )


def get_student_by_id(student_id):
    res = (
        supabase.table("students")
        .select("student_id, name")
        .eq("student_id", student_id.strip())
        .limit(1)
        .execute()
    )

    return res.data[0] if res.data else None


def create_student(
    student_id,
    password,
    name,
    face_embedding=None,
    voice_embedding=None
):
    data = {
        "student_id": student_id.strip(),
        "name": name.strip(),
        "password_hash": hash_pass(password),
        "face_embedding": _to_list(face_embedding),
        "voice_embedding": _to_list(voice_embedding)
    }

    return (
        supabase.table("students")
        .insert(data)
        .execute()
        .data
    )


def student_login(student_id, password):
    return _verify_login(
        "students",
        "student_id",
        student_id,
        password
    )


def get_all_students():
    return (
        supabase.table("students")
        .select("student_id, name")
        .execute()
        .data
    )


def get_all_face_embeddings():
    res = (
        supabase.table("students")
        .select("student_id, face_embedding")
        .not_.is_("face_embedding", "null")
        .execute()
    )

    return [
        (
            row["student_id"],
            np.array(
                row["face_embedding"],
                dtype=np.float32
            )
        )
        for row in (res.data or [])
    ]


def _resolve_teacher_id(
    teacher_id=None,
    teacher_username=None
):
    if teacher_id is not None:
        return teacher_id

    if teacher_username:
        teacher = get_teacher_by_username(
            teacher_username
        )

        if teacher:
            return teacher.get("teacher_id")

    return None


def create_subject(
    name,
    subject_code,
    section,
    teacher_id=None,
    teacher_username=None
):
    resolved_id = _resolve_teacher_id(
        teacher_id=teacher_id,
        teacher_username=teacher_username
    )

    if resolved_id is None:
        raise ValueError(
            "Unable to resolve teacher_id."
        )

    if not all([
        name.strip(),
        subject_code.strip(),
        section.strip()
    ]):
        raise ValueError(
            "Please fill all the fields."
        )

    data = {
        "teacher_id": resolved_id,
        "name": name.strip(),
        "subject_code": subject_code.strip().upper(),
        "section": section.strip().upper()
    }

    response = (
        supabase.table("subjects")
        .insert(data)
        .execute()
    )

    return response.data[0] if response.data else None


def verify_subject_owner(subject_id, teacher_id):
    if teacher_id is None:
        raise ValueError("Please log in again.")

    response = (
        supabase.table("subjects")
        .select("subject_id")
        .eq("subject_id", subject_id)
        .eq("teacher_id", teacher_id)
        .limit(1)
        .execute()
    )

    if not response.data:
        raise ValueError(
            "Subject not found or access denied."
        )


def delete_subject(subject_id, teacher_id):
    if teacher_id is None:
        raise ValueError(
            "Teacher not loaded. Please log in again."
        )

    owned = (
        supabase.table("subjects")
        .select("subject_id")
        .eq("subject_id", subject_id)
        .eq("teacher_id", teacher_id)
        .limit(1)
        .execute()
    )

    if not owned.data:
        return False

    for child_table in (
        "attendance_logs",
        "attendance_sessions",
        "subject_students"
    ):
        (
            supabase.table(child_table)
            .delete()
            .eq("subject_id", subject_id)
            .execute()
        )

    (
        supabase.table("subjects")
        .delete()
        .eq("subject_id", subject_id)
        .eq("teacher_id", teacher_id)
        .execute()
    )

    return True


def get_subject_student_count(subject_id):
    response = (
        supabase.table("subject_students")
        .select("student_id", count="exact")
        .eq("subject_id", subject_id)
        .limit(1)
        .execute()
    )

    return response.count or 0


def get_subject_class_count(subject_id):
    response = (
        supabase.table("attendance_sessions")
        .select("session_id", count="exact")
        .eq("subject_id", subject_id)
        .eq("is_active", False)
        .limit(1)
        .execute()
    )

    return response.count or 0


def get_teacher_subjects(
    teacher_id=None,
    teacher_username=None
):
    resolved_id = _resolve_teacher_id(
        teacher_id=teacher_id,
        teacher_username=teacher_username
    )

    if resolved_id is None:
        raise ValueError(
            "Unable to resolve teacher_id."
        )

    response = (
        supabase.table("subjects")
        .select(
            "subject_id, subject_code, name, section, teacher_id"
        )
        .eq("teacher_id", resolved_id)
        .order("subject_id", desc=True)
        .execute()
    )

    subjects = response.data or []

    for sub in subjects:
        subject_id = sub["subject_id"]

        sub["total_students"] = 0
        sub["total_classes"] = 0
        sub["student_count_available"] = True
        sub["class_count_available"] = True

        try:
            sub["total_students"] = (
                get_subject_student_count(subject_id)
            )

        except Exception:
            sub["student_count_available"] = False

            logging.exception(
                "Unable to fetch student count for subject %s",
                subject_id
            )

        try:
            sub["total_classes"] = (
                get_subject_class_count(subject_id)
            )

        except Exception:
            sub["class_count_available"] = False

            logging.exception(
                "Unable to fetch class count for subject %s",
                subject_id
            )

    return subjects


def get_subject_by_code(subject_code):
    response = (
        supabase.table("subjects")
        .select(
            "subject_id, subject_code, name, section"
        )
        .eq(
            "subject_code",
            subject_code.strip().upper()
        )
        .limit(2)
        .execute()
    )

    rows = response.data or []

    if len(rows) > 1:
        raise ValueError(
            "Multiple subjects have this code. "
            "Please contact your teacher."
        )

    return rows[0] if rows else None


def check_enrollment(student_id, subject_id):
    response = (
        supabase.table("subject_students")
        .select("student_id")
        .eq("student_id", student_id)
        .eq("subject_id", subject_id)
        .limit(1)
        .execute()
    )

    return bool(response.data)


def enroll_student(student_id, subject_id):
    if check_enrollment(student_id, subject_id):
        return False

    data = {
        "student_id": student_id,
        "subject_id": subject_id
    }

    response = (
        supabase.table("subject_students")
        .insert(data)
        .execute()
    )

    return bool(response.data)


def unenroll_student(student_id, subject_id):
    response = (
        supabase.table("subject_students")
        .delete()
        .eq("student_id", student_id)
        .eq("subject_id", subject_id)
        .execute()
    )

    return bool(response.data)


def get_student_attendance_count(
    student_id,
    subject_id
):
    response = (
        supabase.table("attendance_logs")
        .select("session_id", count="exact")
        .eq("student_id", student_id)
        .eq("subject_id", subject_id)
        .eq("is_present", True)
        .limit(1)
        .execute()
    )

    return response.count or 0


def get_enrolled_subjects(student_id):
    response = (
        supabase.table("subject_students")
        .select("subject_id")
        .eq("student_id", student_id)
        .execute()
    )

    subject_ids = [
        row["subject_id"]
        for row in (response.data or [])
    ]

    if not subject_ids:
        return {}

    response = (
        supabase.table("subjects")
        .select(
            "subject_id, subject_code, name, section"
        )
        .in_("subject_id", subject_ids)
        .order("subject_id", desc=True)
        .execute()
    )

    subjects = {}

    for subject in response.data or []:
        subject_id = subject["subject_id"]

        subjects[subject_id] = {
            "subject_id": subject_id,
            "code": subject["subject_code"],
            "name": subject["name"],
            "section": subject["section"],
            "total": get_subject_class_count(
                subject_id
            ),
            "attended": get_student_attendance_count(
                student_id,
                subject_id
            )
        }

    return subjects


def get_subject_students(subject_id, teacher_id):
    verify_subject_owner(
        subject_id,
        teacher_id
    )

    response = (
        supabase.table("subject_students")
        .select("student_id")
        .eq("subject_id", subject_id)
        .execute()
    )

    student_ids = list({
        row["student_id"]
        for row in response.data or []
    })

    if not student_ids:
        return []

    response = (
        supabase.table("students")
        .select("student_id, name")
        .in_("student_id", student_ids)
        .order("name")
        .execute()
    )

    return response.data or []


def get_subject_student_embeddings(subject_id, teacher_id):
    """
    Face embeddings of the students enrolled in a subject.
    Used by the AI to match faces in classroom photos.
    Returns [{"student_id": ..., "embedding": [floats]}, ...]
    """
    students = get_subject_students(
        subject_id,
        teacher_id
    )

    ids = [s["student_id"] for s in students]

    if not ids:
        return []

    res = (
        supabase.table("students")
        .select("student_id, face_embedding")
        .in_("student_id", ids)
        .not_.is_("face_embedding", "null")
        .execute()
    )

    out = []

    for row in res.data or []:
        emb = row["face_embedding"]

        if isinstance(emb, str):
            emb = json.loads(emb)

        out.append({
            "student_id": row["student_id"],
            "embedding": [float(x) for x in emb]
        })

    return out


def save_attendance(
    subject_id,
    teacher_id,
    attendance
):
    students = get_subject_students(
        subject_id,
        teacher_id
    )

    expected_ids = {
        student["student_id"]
        for student in students
    }

    if not expected_ids:
        raise ValueError(
            "No students enrolled in this course."
        )

    if set(attendance) != expected_ids:
        raise ValueError(
            "Student list changed. Please review again."
        )

    if any(
        not isinstance(value, bool)
        for value in attendance.values()
    ):
        raise ValueError(
            "Invalid attendance status."
        )

    now = datetime.now(
        timezone.utc
    ).isoformat()

    session_code = uuid.uuid4().hex

    response = (
        supabase.table("attendance_sessions")
        .insert({
            "subject_id": subject_id,
            "session_code": session_code,
            "created_at": now,
            "expires_at": now,
            "is_active": False
        })
        .execute()
    )

    if not response.data:
        raise RuntimeError(
            "Unable to create attendance session."
        )

    session_id = response.data[0]["session_id"]

    records = [
        {
            "session_id": session_id,
            "subject_id": subject_id,
            "student_id": student_id,
            "is_present": present,
            "timestamp": now
        }
        for student_id, present in attendance.items()
    ]

    try:
        (
            supabase.table("attendance_logs")
            .insert(records)
            .execute()
        )

    except Exception:
        logging.exception(
            "Unable to save attendance logs."
        )

        try:
            (
                supabase.table("attendance_logs")
                .delete()
                .eq("session_id", session_id)
                .execute()
            )

            (
                supabase.table("attendance_sessions")
                .delete()
                .eq("session_id", session_id)
                .execute()
            )

        except Exception:
            logging.exception(
                "Unable to clean up failed attendance session."
            )

        raise

    return session_id


def get_teacher_attendance_records(teacher_id):
    if teacher_id is None:
        raise ValueError(
            "Please log in again."
        )

    response = (
        supabase.table("subjects")
        .select(
            "subject_id, name, subject_code"
        )
        .eq("teacher_id", teacher_id)
        .execute()
    )

    subjects = {
        row["subject_id"]: row
        for row in response.data or []
    }

    if not subjects:
        return []

    response = (
        supabase.table("attendance_sessions")
        .select(
            "session_id, subject_id, created_at"
        )
        .in_("subject_id", list(subjects))
        .eq("is_active", False)
        .order("created_at", desc=True)
        .execute()
    )

    records = []

    for session in response.data or []:
        subject = subjects[
            session["subject_id"]
        ]

        logs = (
            supabase.table("attendance_logs")
            .select("student_id, is_present")
            .eq(
                "session_id",
                session["session_id"]
            )
            .execute()
            .data or []
        )

        if not logs:
            continue

        present = sum(
            row["is_present"] is True
            for row in logs
        )

        total = len(logs)

        records.append({
            "Time": session["created_at"],
            "Subject": subject["name"],
            "Subject Code": subject["subject_code"],
            "Attendance Stats": (
                f"✅ {present}/{total} Students"
            )
        })

    return records
def get_subject_student_voice_embeddings(subject_id, teacher_id):
    """
    Voice embeddings of the students enrolled in a subject.
    Used by the AI to match voices in the classroom roll-call recording.
    Returns [{"student_id": ..., "embedding": [floats]}, ...]
    """
    students = get_subject_students(
        subject_id,
        teacher_id
    )

    ids = [s["student_id"] for s in students]

    if not ids:
        return []

    res = (
        supabase.table("students")
        .select("student_id, voice_embedding")
        .in_("student_id", ids)
        .not_.is_("voice_embedding", "null")
        .execute()
    )

    out = []

    for row in res.data or []:
        emb = row["voice_embedding"]

        if isinstance(emb, str):
            emb = json.loads(emb)

        out.append({
            "student_id": row["student_id"],
            "embedding": [float(x) for x in emb]
        })

    return out