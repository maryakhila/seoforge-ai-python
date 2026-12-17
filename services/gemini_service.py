import time
from google import genai

def generate_text(prompt: str) -> str:
    api_key = get_api_key()

    if not api_key:
        raise RuntimeError("GEMINI_API_KEY missing.")

    client = genai.Client(api_key=api_key)
    model_name = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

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
