import streamlit as st


def style_background_home():
    st.markdown(
        """
        <style>
        .stApp { background-color: #5865F2 !important; }

        div[data-testid="stHorizontalBlock"]:has(.login-heading) {
            width: 100% !important;
            max-width: 540px !important;
            margin: 0 auto !important;
            gap: 2.5rem !important;
            justify-content: center !important;
            align-items: stretch !important;
        }
        div[data-testid="stHorizontalBlock"]:has(.login-heading) > div[data-testid="stColumn"] {
            background-color: #E0E3FF !important;
            flex: 1 1 0 !important;
            width: 0 !important;
            min-width: 0 !important;
            padding: 1.6rem !important;
            border-radius: 3rem !important;
            min-height: 280px !important;
            box-sizing: border-box !important;
        }
        div[data-testid="stColumn"] [data-testid="stImage"] { height: 110px !important; }
        div[data-testid="stColumn"] [data-testid="stImage"] img { max-height: 110px !important; object-fit: contain !important; }

        @media (max-width: 600px) {
            div[data-testid="stHorizontalBlock"]:has(.login-heading) {
                flex-direction: column !important;
                gap: 1.5rem !important;
                max-width: 320px !important;
            }
            div[data-testid="stHorizontalBlock"]:has(.login-heading) > div[data-testid="stColumn"] {
                width: 100% !important;
                flex: 1 1 auto !important;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def style_background_dashboard():
    st.markdown("<style>.stApp { background-color: #E0E3FF !important; }</style>", unsafe_allow_html=True)


def style_base_layout():
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Climate+Crisis:YEAR@1979&display=swap');
        @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@100..900&display=swap');

        #MainMenu, footer, header { visibility: hidden; }
        .block-container { padding-top: 1.5rem !important; }

        h1, h2 { font-family: 'Climate Crisis', sans-serif !important; line-height: 1.1 !important; margin-bottom: 0 !important; }
        h1 { font-size: 3.5rem !important; }
        h2 { font-size: 2rem !important; white-space: normal !important; }
        h2.login-heading {
            font-size: 1.6rem !important;
            line-height: 0.95 !important;
            text-align: left !important;
            padding: 0 !important;
            margin: 0 0 12px !important;
        }
        h3, h4, p { font-family: 'Outfit', sans-serif !important; }

        button[KIND="primary"], button[KIND="secondary"], button[KIND="tertiary"] {
            border-radius: 1.5rem !important;
            color: white !important;
            padding: 10px 20px !important;
            border: none !important;
            transition: transform 0.25s ease-in-out !important;
        }
        button[KIND="primary"] { background-color: #5865F2 !important; }
        button[KIND="secondary"] { background-color: #EB459E !important; }
        button[KIND="tertiary"] { background-color: black !important; }

        @media (max-width: 600px) {
            h1 { font-size: 2.5rem !important; }
            h2 { font-size: 1.5rem !important; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
