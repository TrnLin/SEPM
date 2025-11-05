"""Repository model for storing GitHub repository information."""

from datetime import datetime
from sqlalchemy import Column, Integer, BigInteger, String, DateTime, Index
from sqlalchemy.orm import relationship

from app.database import Base


class Repository(Base):
    """GitHub repository model."""

    __tablename__ = "repositories"

    # Primary key
    id = Column(Integer, primary_key=True, index=True)

    # GitHub repository data
    github_repo_id = Column(BigInteger, unique=True, nullable=False, index=True)
    name = Column(String, nullable=False)  # Format: "owner/repo"
    owner = Column(String, nullable=False)
    url = Column(String, nullable=False)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    pull_requests = relationship("PullRequest", back_populates="repository", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Repository(id={self.id}, name='{self.name}', github_id={self.github_repo_id})>"


# Create index on github_repo_id for fast lookups
Index("ix_repositories_github_repo_id", Repository.github_repo_id)

