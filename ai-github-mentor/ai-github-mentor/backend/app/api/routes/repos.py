"""
Repository routes: import a GitHub URL, run the analysis + embedding
pipeline in the background, list/get/delete repos.
"""
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models import User, Repository, RepoStatus
from app.schemas.repository import RepoImportRequest, RepoOut, RepoListItem
from app.api.deps import get_current_user, get_owned_repository
from app.core.rate_limit import rate_limit
from app.services import github_service, analyzer_service, embedding_service
from app.services.github_service import GitHubServiceError

router = APIRouter(prefix="/api/repos", tags=["repositories"])


def _process_repository(repo_id: str):
    """Runs clone -> analyze -> embed. Executed as a background task after the
    API has already returned the pending Repository row to the client."""
    from app.db.database import SessionLocal

    db = SessionLocal()
    try:
        repo = db.query(Repository).filter(Repository.id == repo_id).first()
        if repo is None:
            return

        try:
            owner, name = github_service.parse_repo_url(repo.github_url)

            repo.status = RepoStatus.cloning
            db.commit()
            local_path = github_service.clone_repository(repo.github_url, owner, name)
            repo.local_path = local_path

            size_mb = github_service.get_directory_size_mb(local_path)
            if size_mb > 300:
                raise GitHubServiceError(f"Repository too large ({size_mb:.0f}MB) for Phase 1 limits")

            repo.status = RepoStatus.analyzing
            db.commit()
            analysis = analyzer_service.analyze_repository(local_path)
            repo.languages = analysis["languages"]
            repo.frameworks = analysis["frameworks"]
            repo.dependencies = analysis["dependencies"]
            repo.folder_structure = analysis["folder_structure"]
            repo.file_stats = analysis["file_stats"]
            repo.has_docker = analysis["has_docker"]
            repo.has_ci = analysis["has_ci"]
            repo.has_tests = analysis["has_tests"]
            repo.readme_excerpt = analysis["readme_excerpt"]

            try:
                metadata = None
                owner_user = db.query(User).filter(User.id == repo.owner_id).first()
                token = owner_user.access_token if owner_user else None
                import asyncio
                metadata = asyncio.run(github_service.fetch_repo_metadata(owner, name, token))
                repo.stars = metadata.get("stargazers_count", 0)
                repo.forks = metadata.get("forks_count", 0)
                repo.open_issues = metadata.get("open_issues_count", 0)
                repo.default_branch = metadata.get("default_branch", "main")
                license_info = metadata.get("license") or {}
                repo.license = license_info.get("name")
            except Exception:
                pass  # metadata enrichment is best-effort, never fails the pipeline

            repo.status = RepoStatus.embedding
            db.commit()
            chunk_count = embedding_service.embed_repository(repo.id, local_path)
            repo.chunk_count = chunk_count

            repo.status = RepoStatus.ready
            repo.error_message = None
            db.commit()

        except Exception as e:
            repo.status = RepoStatus.failed
            repo.error_message = str(e)[:1000]
            db.commit()
    finally:
        db.close()


@router.post("", response_model=RepoOut, status_code=status.HTTP_201_CREATED)
def import_repository(
    payload: RepoImportRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _rl: None = Depends(rate_limit),
):
    try:
        owner, name = github_service.parse_repo_url(payload.github_url)
    except GitHubServiceError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    full_name = f"{owner}/{name}"
    existing = (
        db.query(Repository)
        .filter(Repository.owner_id == current_user.id, Repository.full_name == full_name)
        .first()
    )
    if existing:
        return existing

    repo = Repository(
        owner_id=current_user.id,
        github_url=payload.github_url,
        full_name=full_name,
        status=RepoStatus.pending,
    )
    db.add(repo)
    db.commit()
    db.refresh(repo)

    background_tasks.add_task(_process_repository, repo.id)
    return repo


@router.get("", response_model=list[RepoListItem])
def list_repositories(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return (
        db.query(Repository)
        .filter(Repository.owner_id == current_user.id)
        .order_by(Repository.created_at.desc())
        .all()
    )


@router.get("/{repo_id}", response_model=RepoOut)
def get_repository(repo: Repository = Depends(get_owned_repository)):
    return repo


@router.delete("/{repo_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_repository(
    repo: Repository = Depends(get_owned_repository),
    db: Session = Depends(get_db),
):
    if repo.local_path:
        github_service.cleanup_repo_dir(repo.local_path)
    embedding_service.delete_repository_embeddings(repo.id)
    db.delete(repo)
    db.commit()
    return None


@router.post("/{repo_id}/reprocess", response_model=RepoOut)
def reprocess_repository(
    background_tasks: BackgroundTasks,
    repo: Repository = Depends(get_owned_repository),
    db: Session = Depends(get_db),
):
    repo.status = RepoStatus.pending
    repo.error_message = None
    db.commit()
    background_tasks.add_task(_process_repository, repo.id)
    return repo
