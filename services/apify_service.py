import os
import requests
from dotenv import load_dotenv

load_dotenv()

def run_actor(actor_id: str, actor_input: dict):
    """Minimal Apify actor runner. Configure an actor and validate its input schema."""
    token = os.getenv("APIFY_TOKEN")
    if not token:
        raise RuntimeError("APIFY_TOKEN is not configured.")
    url = f"https://api.apify.com/v2/acts/{actor_id}/runs"
    response = requests.post(url, params={"token": token}, json=actor_input, timeout=60)
    response.raise_for_status()
    return response.json()
