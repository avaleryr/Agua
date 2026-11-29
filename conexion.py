import os
import streamlit as st
from supabase import create_client, Client

def conectar_supabase() -> Client:
    # 1. Verificar si existen los Secrets en Streamlit Cloud
    if "SUPABASE_URL" in st.secrets and "SUPABASE_KEY" in st.secrets:
        url = st.secrets["SUPABASE_URL"].strip()
        key = st.secrets["SUPABASE_KEY"].strip()
    else:
        # 2. Respaldo para tu PC local (Docker en puerto 54331)
        url = os.getenv("SUPABASE_URL", "http://127.0.0.1:54331")
        key = os.getenv("SUPABASE_KEY", "sb_secret_FUASMz8Yk0U5kPAXFY6_vQ_3rxoh10l")

    return create_client(url, key)
