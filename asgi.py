"""Entrypoint ASGI untuk dashboard di Vercel dan server ASGI lokal."""

from pathlib import Path

import streamlit as st


ROOT = Path(__file__).resolve().parent
app = st.App(ROOT / "app" / "streamlit_app.py")

