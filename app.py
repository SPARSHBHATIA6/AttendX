
import streamlit as st
import sys
import importlib.util
import importlib.metadata

st.set_page_config(
    page_title="AttendX",
    page_icon="https://i.ibb.co/YTYGn5qV/logo.png",
    layout="centered"
)


def check_dependencies():
    st.title("AttendX Dependency Diagnostics")

    st.write("Python version:", sys.version)

    packages = {
        "dlib": "dlib",
        "face_recognition_models": "face-recognition-models",
        "torch": "torch",
        "resemblyzer": "Resemblyzer"
    }

    for module, package in packages.items():
        st.subheader(package)

        try:
            version = importlib.metadata.version(package)
            st.write("Installed version:", version)
        except importlib.metadata.PackageNotFoundError:
            st.error("Package not installed")

        try:
            spec = importlib.util.find_spec(module)
            st.write("Module found:", spec is not None)

            if spec is not None:
                __import__(module)
                st.success("Import successful")
        except Exception as e:
            st.error(f"{type(e).__name__}: {e}")


def main():
    if st.query_params.get("debug") == "1":
        check_dependencies()
        return

    try:
        from src.screens.home_screen import home_screen
        from src.screens.student_screen import student_screen
        from src.screens.teacher_screen import teacher_screen

        routes = {
            "teacher": teacher_screen,
            "student": student_screen
        }

        if "login_type" not in st.session_state:
            page = st.query_params.get("page")
            st.session_state.login_type = (
                page if page in routes else None
            )

        routes.get(
            st.session_state.login_type,
            home_screen
        )()

    except ModuleNotFoundError as e:
        st.error(f"Missing module: {e.name}")
        st.exception(e)


if __name__ == "__main__":
    main()
