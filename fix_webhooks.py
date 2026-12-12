from sqlalchemy import select

from database import SessionLocal
from models import AgentRow

URLS = {
    "PhonePe": "http://127.0.0.1:9000/agents/phonepe/events",
    "HDFC Bank": "http://127.0.0.1:9000/agents/hdfc/events",
    "Swiggy": "http://127.0.0.1:9000/agents/swiggy/events",
    "Bajaj Auto": "http://127.0.0.1:9000/agents/bajaj/events",
}

with SessionLocal() as db:
    for agent in db.scalars(select(AgentRow)).all():
        if agent.company_name in URLS:
            agent.webhook_url = URLS[agent.company_name]
            print("Updated", agent.company_name, "->", agent.webhook_url)
    db.commit()