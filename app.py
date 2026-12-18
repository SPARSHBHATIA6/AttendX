import streamlit as st

st.set_page_config(page_title="AttendX", page_icon="🎓", layout="centered")

from src.screens.home_screen import home_screen
from src.screens.student_screen import student_screen
from src.screens.teacher_screen import teacher_screen

ROUTES = {
    "teacher": teacher_screen,
    "student": student_screen,
}


def main():
    st.set_page_config(page_title="AttendX", page_icon="https://i.ibb.co/YTYGn5qV/logo.png")
    if "login_type" not in st.session_state:
        page = st.query_params.get("page")
        st.session_state.login_type = page if page in ROUTES else None

    ROUTES.get(st.session_state.login_type, home_screen)()


if __name__ == "__main__":
    main()
