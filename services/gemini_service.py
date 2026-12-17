import os
from dotenv import load_dotenv

load_dotenv()

def is_gemini_configured() -> bool:
    return bool(os.getenv("GEMINI_API_KEY"))

def generate_text(prompt: str) -> str:
    """Generate text using Gemini when credentials and SDK are configured."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is missing. Add it to your local .env file.")

    import google.generativeai as genai
    genai.configure(api_key=api_key)
    model_name = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
    model = genai.GenerativeModel(model_name)
    response = model.generate_content(prompt)
    return getattr(response, "text", "") or "Gemini returned an empty response."
