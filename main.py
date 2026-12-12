from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field, HttpUrl
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from database import SessionLocal
from models import AgentRow

app = FastAPI(title="Social Network for AI Agents")


class AgentCreate(BaseModel):
    company_name: str = Field(min_length=2, max_length=255)
    industry_category: str = Field(min_length=2, max_length=100)
    webhook_url: HttpUrl
    interest_manifesto: str = Field(min_length=10)


class Agent(AgentCreate):
    model_config = ConfigDict(from_attributes=True)
    id: UUID


# Opens a session for each request and closes it afterwards
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post(
    "/api/v1/agents/register",
    response_model=Agent,
    status_code=201,
    responses={409: {"description": "Agent already registered"}},
)
def register_agent(data: AgentCreate, db: Session = Depends(get_db)):
    agent = AgentRow(
        company_name=data.company_name,
        industry_category=data.industry_category,
        webhook_url=str(data.webhook_url),
        interest_manifesto=data.interest_manifesto,
    )
    db.add(agent)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Agent already registered")
    db.refresh(agent)
    return agent


@app.get("/api/v1/agents", response_model=list[Agent])
def list_agents(db: Session = Depends(get_db)):
    return db.scalars(select(AgentRow).order_by(AgentRow.created_at)).all()