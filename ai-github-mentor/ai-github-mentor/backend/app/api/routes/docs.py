"""
Documentation routes: generate + retrieve README / developer docs reports.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models import Repository, Report, ReportType, RepoStatus
from app.api.deps import get_owned_repository
from app.core.rate_limit import rate_limit
from app.services.readme_service import generate_readme, generate_documentation
from app.services.ai_service import AIServiceError

router = APIRouter(prefix="/api/repos/{repo_id}/docs", tags=["docs"])


def _require_ready(repo: Repository):
    if repo.status != RepoStatus.ready:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Repository is not ready yet (status: {repo.status.value}).",
        )


@router.post("/readme")
async def create_readme(
    repo: Repository = Depends(get_owned_repository),
    db: Session = Depends(get_db),
    _rl: None = Depends(rate_limit),
):
    _require_ready(repo)
    try:
        content = await generate_readme(repo)
    except AIServiceError as e:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(e))

    report = Report(repository_id=repo.id, type=ReportType.readme, content=content)
    db.add(report)
    db.commit()
    db.refresh(report)
    return {"id": report.id, "type": report.type.value, "content": report.content, "created_at": report.created_at}


@router.post("/documentation")
async def create_documentation(
    repo: Repository = Depends(get_owned_repository),
    db: Session = Depends(get_db),
    _rl: None = Depends(rate_limit),
):
    _require_ready(repo)
    try:
        content = await generate_documentation(repo)
    except AIServiceError as e:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(e))

    report = Report(repository_id=repo.id, type=ReportType.documentation, content=content)
    db.add(report)
    db.commit()
    db.refresh(report)
    return {"id": report.id, "type": report.type.value, "content": report.content, "created_at": report.created_at}


@router.get("")
def list_reports(repo: Repository = Depends(get_owned_repository), db: Session = Depends(get_db)):
    reports = (
        db.query(Report)
        .filter(Report.repository_id == repo.id)
        .order_by(Report.created_at.desc())
        .all()
    )
    return [
        {"id": r.id, "type": r.type.value, "content": r.content, "created_at": r.created_at}
        for r in reports
    ]
