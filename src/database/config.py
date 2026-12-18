import base64
import json
import streamlit as st
import os
from supabase import create_client, Client
from urllib.parse import urlparse


def _jwt_role(key):
    """Returns the role inside a legacy eyJ... Supabase key, else None."""
    try:
        payload = key.split(".")[1]
        payload += "=" * (-len(payload) % 4)
        data = json.loads(base64.urlsafe_b64decode(payload))
        return data.get("role")
    except Exception:
        return None


def get_secret(name):
    value = os.getenv(name)

    if value:
        return value

    return st.secrets[name]


url = get_secret("SUPABASE_URL").strip().rstrip("/")
key = get_secret("SUPABASE_KEY").strip()
parsed_url = urlparse(url)

if parsed_url.scheme != "https" or not parsed_url.netloc:
    raise ValueError("Invalid Supabase URL.")

if parsed_url.path or parsed_url.query or parsed_url.fragment:
    raise ValueError("Use the base Supabase project URL.")

if not key:
    raise ValueError("Supabase key is missing.")

if key.startswith("sb_publishable_"):
    raise ValueError("A server-side Supabase key is required.")

if key.startswith("eyJ") and _jwt_role(key) != "service_role":
    raise ValueError(
        "SUPABASE_KEY is not the service_role key. "
        "Copy the service_role key from Project Settings > API."
    )

supabase: Client = create_client(url, key)