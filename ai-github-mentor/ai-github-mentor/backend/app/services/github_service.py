"""
GitHub integration: OAuth token exchange, user profile fetch,
repository metadata fetch, and local cloning via GitPython.
"""
import os
import re
import shutil
import stat
import uuid

import httpx
from git import Repo, GitCommandError

from app.core.config import settings


class GitHubServiceError(Exception):
    pass


async def exchange_code_for_token(code: str) -> str:
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.post(
            "https://github.com/login/oauth/access_token",
            headers={"Accept": "application/json"},
            data={
                "client_id": settings.GITHUB_CLIENT_ID,
                "client_secret": settings.GITHUB_CLIENT_SECRET,
                "code": code,
                "redirect_uri": settings.GITHUB_OAUTH_REDIRECT_URI,
            },
        )
        data = resp.json()
        if "access_token" not in data:
            raise GitHubServiceError(f"GitHub OAuth failed: {data}")
        return data["access_token"]


async def fetch_github_user(access_token: str) -> dict:
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.get(
            f"{settings.GITHUB_API_BASE}/user",
            headers={"Authorization": f"Bearer {access_token}", "Accept": "application/vnd.github+json"},
        )
        if resp.status_code != 200:
            raise GitHubServiceError("Failed to fetch GitHub user profile")
        return resp.json()


def parse_repo_url(github_url: str) -> tuple[str, str]:
    """Extract (owner, repo) from a github.com URL."""
    pattern = r"github\.com[/:]([\w.-]+)/([\w.-]+?)(?:\.git)?/?$"
    match = re.search(pattern, github_url.strip())
    if not match:
        raise GitHubServiceError("Invalid GitHub repository URL")
    return match.group(1), match.group(2)


async def fetch_repo_metadata(owner: str, repo: str, access_token: str | None = None) -> dict:
    headers = {"Accept": "application/vnd.github+json"}
    if access_token:
        headers["Authorization"] = f"Bearer {access_token}"
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.get(f"{settings.GITHUB_API_BASE}/repos/{owner}/{repo}", headers=headers)
        if resp.status_code == 404:
            raise GitHubServiceError("Repository not found or private (login required)")
        if resp.status_code != 200:
            raise GitHubServiceError(f"GitHub API error: {resp.status_code}")
        return resp.json()


def _handle_remove_readonly(func, path, exc_info):
    os.chmod(path, stat.S_IWRITE)
    func(path)


def clone_repository(github_url: str, owner: str, repo: str) -> str:
    """Shallow-clones the repo into a unique local directory and returns the path."""
    dest_dir = os.path.join(settings.REPO_STORAGE_PATH, f"{owner}__{repo}__{uuid.uuid4().hex[:8]}")
    os.makedirs(settings.REPO_STORAGE_PATH, exist_ok=True)

    clone_url = github_url if github_url.endswith(".git") else f"{github_url}.git"
    try:
        Repo.clone_from(clone_url, dest_dir, depth=50, single_branch=True)
    except GitCommandError as e:
        if os.path.exists(dest_dir):
            shutil.rmtree(dest_dir, onerror=_handle_remove_readonly)
        raise GitHubServiceError(f"Failed to clone repository: {e}")

    return dest_dir


def get_directory_size_mb(path: str) -> float:
    total = 0
    for dirpath, _, filenames in os.walk(path):
        for f in filenames:
            fp = os.path.join(dirpath, f)
            if os.path.exists(fp):
                total += os.path.getsize(fp)
    return total / (1024 * 1024)


def cleanup_repo_dir(path: str) -> None:
    if path and os.path.exists(path):
        shutil.rmtree(path, onerror=_handle_remove_readonly)
