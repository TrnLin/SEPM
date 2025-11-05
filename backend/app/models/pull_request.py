"""Pull Request model for storing GitHub PR information."""

from datetime import datetime
from sqlalchemy import Column, Integer, BigInteger, String, DateTime, ForeignKey, JSON, Enum, Index
from sqlalchemy.orm import relationship
import enum

from app.database import Base


class PRStatus(str, enum.Enum):
    """Pull request status enum."""

    OPEN = "open"
    CLOSED = "closed"
    MERGED = "merged"


class PullRequest(Base):
    """GitHub pull request model."""

    __tablename__ = "pull_requests"

    # Primary key
    id = Column(Integer, primary_key=True, index=True)

    # GitHub PR data
    github_pr_id = Column(BigInteger, unique=True, nullable=False, index=True)
    pr_number = Column(Integer, nullable=False)
    title = Column(String, nullable=False)
    author = Column(String, nullable=False)
    url = Column(String, nullable=False)
    status = Column(Enum(PRStatus), nullable=False, default=PRStatus.OPEN)

    # Files changed in the PR (stored as JSON list)
    files_changed = Column(JSON, nullable=True, default=list)

    # Foreign key to repository
    repository_id = Column(Integer, ForeignKey("repositories.id"), nullable=False)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    repository = relationship("Repository", back_populates="pull_requests")

    def __repr__(self):
        return f"<PullRequest(id={self.id}, pr_number={self.pr_number}, title='{self.title}', status={self.status})>"


# Create index on github_pr_id for fast lookups
Index("ix_pull_requests_github_pr_id", PullRequest.github_pr_id)

