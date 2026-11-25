import os
import httpx

USER_SERVICE_URL = os.getenv('USER_SERVICE_URL', 'http://localhost:8001')

def get_user_from_provider(user_id: int):
    """Fetch user data from User Service. Used by consumer contract test."""
    url = f"{USER_SERVICE_URL}/users/{user_id}"
    resp = httpx.get(url, timeout=5.0)
    resp.raise_for_status()
    return resp.json()
