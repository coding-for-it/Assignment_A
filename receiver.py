import hashlib
import hmac
import os

from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException, Request

load_dotenv()
SECRET = os.environ["WEBHOOK_SECRET"]

app = FastAPI(title="Test agent receiver")


@app.post("/agents/{agent_name}/events")
async def receive_event(
    agent_name: str, request: Request, x_signature: str = Header(default="")
):
    body = await request.body()
    expected = hmac.new(SECRET.encode(), body, hashlib.sha256).hexdigest()

    # compare_digest avoids leaking information through timing
    if not hmac.compare_digest(expected, x_signature):
        raise HTTPException(status_code=401, detail="Bad signature")

    print(f"[{agent_name}] got event: {body.decode()}")
    return {"received": True}