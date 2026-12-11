import os
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

def verifier_connexion():
    """Affiche un ecran de login et bloque l'acces tant que l'utilisateur n'est pas connecte."""
    if st.session_state.get("authentifie"):
        with st.sidebar:
            st.success(f"Connecte : {st.session_state.get('utilisateur', '')}")
            if st.button("Se deconnecter"):
                st.session_state.clear()
                st.rerun()
        return

    st.title("🔐 RetailIQ — Connexion")
    user = st.text_input("Utilisateur")
    pwd = st.text_input("Mot de passe", type="password")
    if st.button("Se connecter"):
        if user == os.getenv("APP_USER") and pwd == os.getenv("APP_PASSWORD"):
            st.session_state["authentifie"] = True
            st.session_state["utilisateur"] = user
            st.rerun()
        else:
            st.error("Identifiants incorrects.")
    st.stop()