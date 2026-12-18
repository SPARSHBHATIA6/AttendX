import streamlit as st


def _render_footer(color: str):
    st.html(
        f'<div style="margin-top:2rem;display:flex;justify-content:center;align-items:center;">'
        f'<p style="font-weight:bold;color:{color};">Created by <b>Sparsh Bhatia</b></p>'
        f'</div>'
    )


def footer_home():
    _render_footer("white")


def footer_dashboard():
    _render_footer("#5865F2")
