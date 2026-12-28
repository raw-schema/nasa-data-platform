import os

def get_nasa_api_key():
    key = (os.getenv("NASA_API_KEY") or "").strip()
    if not key:
        raise ValueError("Не задан NASA_API_KEY")
    return key
