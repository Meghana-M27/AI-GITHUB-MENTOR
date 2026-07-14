"""
Authentication routes: GitHub OAuth flow + JWT issuance.

Flow:
1. GET /api/auth/github/login -> redirects browser to GitHub's consent screen
2. GitHub redirects back to /api/auth/github/callback?code=...
3. We exchange the code for an access token, fetch the GitHub profile,
   upsert a User row, and redirect to the frontend with our own JWT.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import create_access_token
from app.db.database import get_db
from app.db.models import User
from app.schemas.user import UserOut, TokenResponse
from app.services.github_service import exchange_code_for_token, fetch_github_user, GitHubServiceError
from app.api.deps import get_current_user

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.get("/github/login")
def github_login():
    params = (
        f"client_id={settings.GITHUB_CLIENT_ID}"
        f"&redirect_uri={settings.GITHUB_OAUTH_REDIRECT_URI}"
        f"&scope=repo,read:user,user:email"
    )
    return RedirectResponse(url=f"https://github.com/login/oauth/authorize?{params}")


@router.get("/github/callback")
async def github_callback(code: str, db: Session = Depends(get_db)):
    try:
        access_token = await exchange_code_for_token(code)
        profile = await fetch_github_user(access_token)
    except GitHubServiceError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    github_id = str(profile["id"])
    user = db.query(User).filter(User.github_id == github_id).first()
    if user is None:
        user = User(
            github_id=github_id,
            username=profile.get("login", "unknown"),
            avatar_url=profile.get("avatar_url"),
            email=profile.get("email"),
            access_token=access_token,
        )
        db.add(user)
    else:
        user.username = profile.get("login", user.username)
        user.avatar_url = profile.get("avatar_url", user.avatar_url)
        user.access_token = access_token
    db.commit()
    db.refresh(user)

    jwt_token = create_access_token(subject=user.id)
    return RedirectResponse(url=f"{settings.FRONTEND_URL}/auth/callback?token={jwt_token}")


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user
