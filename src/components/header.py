import streamlit as st

LOGO_URL = "https://i.ibb.co/YTYGn5qV/logo.png"


def header_home():
    st.markdown(
        f"""
        <div style='display:flex;flex-direction:column;align-items:center;justify-content:center;margin:30px 0 15px;'>
            <img src='{LOGO_URL}' style='height:100px;margin:0 auto 10px;transform:translateX(-12px);'/>
            <h1 style='text-align:center;color:#E0E3FF;padding:0;'>AttendX</h1>
        </div>
        """,
        unsafe_allow_html=True,
    )


def header_dashboard():
    st.markdown(
        f"""
        <div style='display:flex;align-items:center;justify-content:center;gap:10px;'>
            <img src='{LOGO_URL}' style='height:85px;margin:0;'/>
            <h2 style='text-align:left;color:#5865F2;padding:0;margin:0;'>AttendX</h2>
        </div>
        """,
        unsafe_allow_html=True,
    )
