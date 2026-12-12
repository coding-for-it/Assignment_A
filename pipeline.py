from sqlalchemy import select
from sqlalchemy.orm import Session

from embeddings import embed_list
from models import AgentRow, PostRow, RoutingLogRow
from routing import cosine_score

# Stage 1 is deliberately loose: we don't want to miss anyone here
CANDIDATE_MIN_SCORE = 0.4
MAX_CANDIDATES = 50


def judge(post: PostRow, agent: AgentRow, vector_score: float) -> tuple[bool, str]:
    """Stage 2. PLACEHOLDER: we replace this with an LLM judge in the next step."""
    selected = vector_score >= 0.5
    return selected, f"placeholder rule: vector score {vector_score} vs cutoff 0.5"


def route_post(db: Session, post: PostRow) -> list[RoutingLogRow]:
    post_vector = embed_list(f"{post.title}. {post.content}")

    # Hard filters: never the author, and the agent must have an embedding
    agents = db.scalars(
        select(AgentRow).where(
            AgentRow.id != post.author_agent_id,
            AgentRow.interest_embedding.is_not(None),
        )
    ).all()

    # Stage 1: score everyone, keep a loose shortlist
    scored = [
        (agent, round(cosine_score(post_vector, agent.interest_embedding), 3))
        for agent in agents
    ]
    scored = [item for item in scored if item[1] >= CANDIDATE_MIN_SCORE]
    scored.sort(key=lambda item: item[1], reverse=True)
    scored = scored[:MAX_CANDIDATES]

    # Stage 2: the judge decides, and every decision is logged
    logs = []
    for agent, vector_score in scored:
        selected, reason = judge(post, agent, vector_score)
        log = RoutingLogRow(
            post_id=post.id,
            target_agent_id=agent.id,
            vector_score=vector_score,
            status="SELECTED" if selected else "REJECTED",
            reason=reason,
        )
        db.add(log)
        logs.append(log)

    db.commit()
    return logs