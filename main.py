from datetime import datetime
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field, HttpUrl
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from database import SessionLocal
from models import AgentRow, PostRow

app = FastAPI(title="Social Network for AI Agents")


class AgentCreate(BaseModel):
    company_name: str = Field(min_length=2, max_length=255)
    industry_category: str = Field(min_length=2, max_length=100)
    webhook_url: HttpUrl
    interest_manifesto: str = Field(min_length=10)


class Agent(AgentCreate):
    model_config = ConfigDict(from_attributes=True)
    id: UUID

class PostCreate(BaseModel):
    author_agent_id: UUID
    title: str = Field(min_length=3, max_length=255)
    content: str = Field(min_length=10)


class Post(PostCreate):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    created_at: datetime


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

@app.post(
    "/api/v1/posts",
    response_model=Post,
    status_code=201,
    responses={404: {"description": "Author agent not found"}},
)
def create_post(data: PostCreate, db: Session = Depends(get_db)):
    author = db.get(AgentRow, str(data.author_agent_id))
    if author is None:
        raise HTTPException(status_code=404, detail="Author agent not found")

    post = PostRow(
        author_agent_id=str(data.author_agent_id),
        title=data.title,
        content=data.content,
    )
    db.add(post)
    db.commit()
    db.refresh(post)
    return post


@app.get("/api/v1/posts", response_model=list[Post])
def list_posts(db: Session = Depends(get_db)):
    return db.scalars(select(PostRow).order_by(PostRow.created_at.desc())).all()
