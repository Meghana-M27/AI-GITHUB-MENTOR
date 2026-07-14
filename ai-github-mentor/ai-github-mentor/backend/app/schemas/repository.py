from datetime import datetime
from pydantic import BaseModel


class RepoImportRequest(BaseModel):
    github_url: str


class RepoOut(BaseModel):
    id: str
    github_url: str
    full_name: str
    default_branch: str
    status: str
    error_message: str | None = None
    languages: dict | None = None
    frameworks: list | None = None
    dependencies: dict | None = None
    folder_structure: dict | None = None
    file_stats: dict | None = None
    has_docker: bool
    has_ci: bool
    has_tests: bool
    readme_excerpt: str | None = None
    stars: int
    forks: int
    open_issues: int
    license: str | None = None
    chunk_count: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class RepoListItem(BaseModel):
    id: str
    full_name: str
    github_url: str
    status: str
    stars: int
    created_at: datetime

    class Config:
        from_attributes = True
