import json
import secrets
import sys
from pathlib import Path

from sqlalchemy import select

from database import SessionLocal
from models import AgentRow
from security import hash_key

KEY_FILE = Path("agent_keys.json")
rotate = "--rotate" in sys.argv

keys = json.loads(KEY_FILE.read_text()) if KEY_FILE.exists() else {}

with SessionLocal() as db:
    for agent in db.scalars(select(AgentRow)).all():
        if agent.api_key_hash is not None and not rotate:
            if agent.id not in keys:
                print(f"{agent.company_name} has a key that is not in the file. Run with --rotate")
            continue
        key = secrets.token_urlsafe(32)
        agent.api_key_hash = hash_key(key)
        keys[agent.id] = {"company": agent.company_name, "key": key}
        print(f"Issued key for {agent.company_name}")
    db.commit()

# Written only after the database is updated
KEY_FILE.write_text(json.dumps(keys, indent=2))
print(f"Saved keys to {KEY_FILE}. Never commit this file.")