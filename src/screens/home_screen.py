import streamlit as st
from src.components.footer import footer_home
from src.components.header import header_home
from src.ui.base_layout import style_background_home, style_base_layout


def _portal_column(heading, image_url, width, label, key, role):
    st.markdown(f"<h2 class='login-heading'>{heading}</h2>", unsafe_allow_html=True)
    st.image(image_url, width=width)
    if st.button(label, type="primary", icon=":material/arrow_outward:", icon_position="right", key=key):
        st.session_state.login_type = role
        st.session_state[f"{role}_login_type"] = "login"
        st.query_params.clear()
        st.query_params["page"] = role
        st.rerun()


def home_screen():
    style_background_home()
    style_base_layout()
    header_home()

    col1, col2 = st.columns(2, gap="large")
    with col1:
        _portal_column(
            "Student<br>Login",
            "https://i.ibb.co/844D9Lrt/mascot-teacher.png",
            120,
            "Student Portal",
            "studentportalbtn",
            "student",
        )
    with col2:
        _portal_column(
            "Teacher<br>Login",
            "https://i.ibb.co/CsmQQV6X/mascot-prof.png",
            145,
            "Teacher Portal",
            "teacherportalbtn",
            "teacher",
        )

    footer_home()
