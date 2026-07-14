"""
Normalized ORM models.

users              -> authenticated developers (GitHub OAuth)
repositories       -> imported repos + analysis snapshot
chat_messages      -> per-repo chat history (RAG conversation)
embedding_records  -> metadata about what's been embedded into ChromaDB per repo
reports            -> generated README / docs / export artifacts
"""
import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    Column, String, Integer, Boolean, DateTime, ForeignKey, Text, JSON, Enum
)
from sqlalchemy.orm import relationship

from app.db.database import Base


def gen_uuid() -> str:
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=gen_uuid)
    github_id = Column(String, unique=True, index=True, nullable=False)
    username = Column(String, nullable=False)
    avatar_url = Column(String, nullable=True)
    email = Column(String, nullable=True)
    access_token = Column(String, nullable=True)  # encrypted at rest in production
    created_at = Column(DateTime, default=datetime.utcnow)

    repositories = relationship("Repository", back_populates="owner", cascade="all, delete-orphan")


class RepoStatus(str, enum.Enum):
    pending = "pending"
    cloning = "cloning"
    analyzing = "analyzing"
    embedding = "embedding"
    ready = "ready"
    failed = "failed"


class Repository(Base):
    __tablename__ = "repositories"

    id = Column(String, primary_key=True, default=gen_uuid)
    owner_id = Column(String, ForeignKey("users.id"), nullable=False)
    github_url = Column(String, nullable=False)
    full_name = Column(String, nullable=False)  # e.g. "octocat/hello-world"
    default_branch = Column(String, default="main")
    local_path = Column(String, nullable=True)
    status = Column(Enum(RepoStatus), default=RepoStatus.pending)
    error_message = Column(Text, nullable=True)

    # analysis snapshot (JSON blobs keep this flexible for Phase 2/3 additions)
    languages = Column(JSON, nullable=True)
    frameworks = Column(JSON, nullable=True)
    dependencies = Column(JSON, nullable=True)
    folder_structure = Column(JSON, nullable=True)
    file_stats = Column(JSON, nullable=True)
    has_docker = Column(Boolean, default=False)
    has_ci = Column(Boolean, default=False)
    has_tests = Column(Boolean, default=False)
    readme_excerpt = Column(Text, nullable=True)

    stars = Column(Integer, default=0)
    forks = Column(Integer, default=0)
    open_issues = Column(Integer, default=0)
    license = Column(String, nullable=True)

    chunk_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    owner = relationship("User", back_populates="repositories")
    chat_messages = relationship("ChatMessage", back_populates="repository", cascade="all, delete-orphan")
    reports = relationship("Report", back_populates="repository", cascade="all, delete-orphan")


class ChatRole(str, enum.Enum):
    user = "user"
    assistant = "assistant"


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(String, primary_key=True, default=gen_uuid)
    repository_id = Column(String, ForeignKey("repositories.id"), nullable=False)
    role = Column(Enum(ChatRole), nullable=False)
    content = Column(Text, nullable=False)
    source_files = Column(JSON, nullable=True)  # files cited by the AI in this answer
    created_at = Column(DateTime, default=datetime.utcnow)

    repository = relationship("Repository", back_populates="chat_messages")


class ReportType(str, enum.Enum):
    readme = "readme"
    documentation = "documentation"


class Report(Base):
    __tablename__ = "reports"

    id = Column(String, primary_key=True, default=gen_uuid)
    repository_id = Column(String, ForeignKey("repositories.id"), nullable=False)
    type = Column(Enum(ReportType), nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    repository = relationship("Repository", back_populates="reports")


class EmbeddingRecord(Base):
    __tablename__ = "embedding_records"

    id = Column(String, primary_key=True, default=gen_uuid)
    repository_id = Column(String, ForeignKey("repositories.id"), nullable=False)
    collection_name = Column(String, nullable=False)
    file_path = Column(String, nullable=False)
    chunk_index = Column(Integer, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
