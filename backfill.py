from sqlalchemy import select

from database import SessionLocal
from embeddings import embed_list
from models import AgentRow

with SessionLocal() as db:
    agents = db.scalars(
        select(AgentRow).where(AgentRow.interest_embedding.is_(None))
    ).all()
    for agent in agents:
        agent.interest_embedding = embed_list(agent.interest_manifesto)
        print("Updated", agent.company_name)
    db.commit()
    print("Done")