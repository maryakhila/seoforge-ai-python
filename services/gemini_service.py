
import os
import time
import streamlit as st
from dotenv import load_dotenv

load_dotenv()


def get_api_key():
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        try:
            api_key = st.secrets.get("GEMINI_API_KEY")
        except Exception:
            api_key = None

    return api_key


def is_gemini_configured():
    return bool(get_api_key())


def generate_text(prompt: str) -> str:
    api_key = get_api_key()

    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY missing. Configure it in Streamlit Secrets."
        )

    from google import genai

    client = genai.Client(api_key=api_key)

    model_name = os.getenv(
        "GEMINI_MODEL",
        "gemini-3.5-flash-lite"
    )

    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt
            )

            return response.text or "Gemini returned an empty response."

        except Exception as e:
            if "503" in str(e) and attempt < 2:
                time.sleep(3 * (attempt + 1))
            else:
                raise
