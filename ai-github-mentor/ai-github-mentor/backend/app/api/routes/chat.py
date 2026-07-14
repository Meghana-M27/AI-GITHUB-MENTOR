"""
Chat routes: ask repository-aware questions, backed by the RAG pipeline
in ai_service.py. Persists full conversation history per repository.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models import Repository, ChatMessage, ChatRole, RepoStatus
from app.schemas.chat import ChatRequest, ChatMessageOut, ChatResponse
from app.api.deps import get_owned_repository
from app.core.rate_limit import rate_limit
from app.services.ai_service import answer_repository_question, AIServiceError

router = APIRouter(prefix="/api/repos/{repo_id}/chat", tags=["chat"])


@router.get("", response_model=list[ChatMessageOut])
def get_chat_history(repo: Repository = Depends(get_owned_repository), db: Session = Depends(get_db)):
    return (
        db.query(ChatMessage)
        .filter(ChatMessage.repository_id == repo.id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )


@router.post("", response_model=ChatResponse)
async def ask_question(
    payload: ChatRequest,
    repo: Repository = Depends(get_owned_repository),
    db: Session = Depends(get_db),
    _rl: None = Depends(rate_limit),
):
    if repo.status != RepoStatus.ready:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Repository is not ready yet (status: {repo.status.value}). Please wait for processing to finish.",
        )

    if not payload.message.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Message cannot be empty")

    user_msg = ChatMessage(repository_id=repo.id, role=ChatRole.user, content=payload.message.strip())
    db.add(user_msg)
    db.commit()

    history = (
        db.query(ChatMessage)
        .filter(ChatMessage.repository_id == repo.id)
        .order_by(ChatMessage.created_at.desc())
        .limit(10)
        .all()
    )
    history_payload = [{"role": m.role.value, "content": m.content} for m in reversed(history)]

    try:
        answer, cited_files = await answer_repository_question(
            repo.id, repo.full_name, payload.message.strip(), chat_history=history_payload
        )
    except AIServiceError as e:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(e))

    assistant_msg = ChatMessage(
        repository_id=repo.id,
        role=ChatRole.assistant,
        content=answer,
        source_files=cited_files,
    )
    db.add(assistant_msg)
    db.commit()
    db.refresh(assistant_msg)

    return ChatResponse(message=assistant_msg)
