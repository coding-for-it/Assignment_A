import hashlib
import hmac
import json
import os

import httpx
from dotenv import load_dotenv

load_dotenv()
SECRET = os.environ["WEBHOOK_SECRET"]


def send_event(webhook_url: str, payload: dict) -> tuple[bool, str]:
    """Sign the payload and POST it to an agent. Never raises: returns (ok, detail)."""
    body = json.dumps(payload, separators=(",", ":")).encode()
    signature = hmac.new(SECRET.encode(), body, hashlib.sha256).hexdigest()
    try:
        response = httpx.post(
            webhook_url,
            content=body,
            headers={"Content-Type": "application/json", "X-Signature": signature},
            timeout=5,  # a slow agent must not block the platform
        )
        response.raise_for_status()
        return True, f"HTTP {response.status_code}"
    except Exception as error:
        return False, f"{type(error).__name__}: {str(error)[:150]}"