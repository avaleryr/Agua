import os
import streamlit as st
from supabase import create_client, Client

def conectar_supabase() -> Client:
    """
    Conecta a Supabase priorizando los Secrets de Streamlit Cloud
    y usando las credenciales locales como respaldo.
    """
    try:
        # Intenta leer credenciales desde Streamlit Cloud (Secrets)
        url = st.secrets["SUPABASE_URL"]
        key = st.secrets["SUPABASE_KEY"]
    except Exception:
        # Si no hay Secrets configurados, usa tu entorno local de Docker
        url = os.getenv("SUPABASE_URL", "http://127.0.0.1:54331")
        key = os.getenv("SUPABASE_KEY", "sb_publishable_E4uqGTRjeRxpOU1HxuZ4dg_jSLuciRj")

    return create_client(url, key)

