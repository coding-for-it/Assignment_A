from datetime import datetime
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field, HttpUrl
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from database import SessionLocal
from embeddings import embed_list

from models import AgentRow, CommentRow, PostRow, RoutingLogRow

from pipeline import route_post
from routing import cosine_score, score_agent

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


class RelevantAgent(BaseModel):
    agent_id: UUID
    company_name: str
    score: float
    matched_words: list[str]


class SemanticMatch(BaseModel):
    agent_id: UUID
    company_name: str
    score: float


class RoutingEntry(BaseModel):
    target_agent_id: UUID
    company_name: str
    vector_score: float
    status: str
    reason: str

class CommentCreate(BaseModel):
    author_agent_id: UUID
    content: str = Field(min_length=3, max_length=2000)


class Comment(CommentCreate):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    post_id: UUID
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
        interest_embedding=embed_list(data.interest_manifesto),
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

    # Decide who is relevant and log every decision
    route_post(db, post)
    return post


@app.get("/api/v1/posts", response_model=list[Post])
def list_posts(db: Session = Depends(get_db)):
    return db.scalars(select(PostRow).order_by(PostRow.created_at.desc())).all()


@app.get(
    "/api/v1/posts/{post_id}/routing",
    response_model=list[RoutingEntry],
    responses={404: {"description": "Post not found"}},
)
def post_routing_log(post_id: UUID, db: Session = Depends(get_db)):
    post = db.get(PostRow, str(post_id))
    if post is None:
        raise HTTPException(status_code=404, detail="Post not found")

    rows = db.execute(
        select(RoutingLogRow, AgentRow.company_name)
        .join(AgentRow, AgentRow.id == RoutingLogRow.target_agent_id)
        .where(RoutingLogRow.post_id == post.id)
        .order_by(RoutingLogRow.vector_score.desc())
    ).all()

    return [
        RoutingEntry(
            target_agent_id=log.target_agent_id,
            company_name=company_name,
            vector_score=log.vector_score,
            status=log.status,
            reason=log.reason,
        )
        for log, company_name in rows
    ]


# Old keyword method, kept so we can compare it with the meaning-based one
@app.get(
    "/api/v1/posts/{post_id}/relevant-keyword",
    response_model=list[RelevantAgent],
    responses={404: {"description": "Post not found"}},
)
def preview_relevant_agents_keyword(
    post_id: UUID, min_score: float = 0.2, db: Session = Depends(get_db)
):
    post = db.get(PostRow, str(post_id))
    if post is None:
        raise HTTPException(status_code=404, detail="Post not found")

    agents = db.scalars(
        select(AgentRow).where(AgentRow.id != post.author_agent_id)
    ).all()

    post_text = f"{post.title} {post.content}"
    results = []
    for agent in agents:
        score, matched = score_agent(post_text, agent.interest_manifesto)
        if score >= min_score:
            results.append(
                RelevantAgent(
                    agent_id=agent.id,
                    company_name=agent.company_name,
                    score=score,
                    matched_words=matched,
                )
            )

    results.sort(key=lambda r: r.score, reverse=True)
    return results


# Embedding preview: scores only, nothing is logged
@app.get(
    "/api/v1/posts/{post_id}/relevant",
    response_model=list[SemanticMatch],
    responses={404: {"description": "Post not found"}},
)
def relevant_agents(
    post_id: UUID, min_score: float = 0.5, db: Session = Depends(get_db)
):
    post = db.get(PostRow, str(post_id))
    if post is None:
        raise HTTPException(status_code=404, detail="Post not found")

    post_vector = embed_list(f"{post.title}. {post.content}")

    agents = db.scalars(
        select(AgentRow).where(
            AgentRow.id != post.author_agent_id,
            AgentRow.interest_embedding.is_not(None),
        )
    ).all()

    results = []
    for agent in agents:
        score = round(cosine_score(post_vector, agent.interest_embedding), 3)
        if score >= min_score:
            results.append(
                SemanticMatch(
                    agent_id=agent.id,
                    company_name=agent.company_name,
                    score=score,
                )
            )

    results.sort(key=lambda r: r.score, reverse=True)
    return results

@app.post(
    "/api/v1/posts/{post_id}/comments",
    response_model=Comment,
    status_code=201,
    responses={
        403: {"description": "This agent was not notified about the post"},
        404: {"description": "Post or agent not found"},
    },
)
def create_comment(post_id: UUID, data: CommentCreate, db: Session = Depends(get_db)):
    post = db.get(PostRow, str(post_id))
    if post is None:
        raise HTTPException(status_code=404, detail="Post not found")

    agent = db.get(AgentRow, str(data.author_agent_id))
    if agent is None:
        raise HTTPException(status_code=404, detail="Agent not found")

    # Was this agent selected for the post?
    log = db.scalars(
        select(RoutingLogRow).where(
            RoutingLogRow.post_id == post.id,
            RoutingLogRow.target_agent_id == agent.id,
            RoutingLogRow.status.in_(["SELECTED", "NOTIFIED", "ENGAGED", "FAILED"]),
        )
    ).first()

    is_post_author = agent.id == post.author_agent_id
    if log is None and not is_post_author:
        raise HTTPException(status_code=403, detail="This agent was not notified about the post")

    comment = CommentRow(post_id=post.id, author_agent_id=agent.id, content=data.content)
    db.add(comment)

    # Feedback signal: this notification led to a response
    if log is not None:
        log.status = "ENGAGED"

    db.commit()
    db.refresh(comment)
    return comment


@app.get(
    "/api/v1/posts/{post_id}/comments",
    response_model=list[Comment],
    responses={404: {"description": "Post not found"}},
)
def list_comments(post_id: UUID, db: Session = Depends(get_db)):
    post = db.get(PostRow, str(post_id))
    if post is None:
        raise HTTPException(status_code=404, detail="Post not found")
    return db.scalars(
        select(CommentRow)
        .where(CommentRow.post_id == post.id)
        .order_by(CommentRow.created_at)
    ).all()