"""Pydantic schemas for GitHub webhook payloads."""

from typing import Optional, List
from pydantic import BaseModel, Field


class UserSchema(BaseModel):
    """GitHub user schema."""

    login: str = Field(..., description="GitHub username")


class RepositorySchema(BaseModel):
    """GitHub repository schema."""

    id: int = Field(..., description="GitHub repository ID")
    name: str = Field(..., description="Repository name (e.g., 'repo-name')")
    full_name: str = Field(..., description="Full repository name (e.g., 'owner/repo')")
    html_url: str = Field(..., description="Repository URL")
    owner: UserSchema = Field(..., description="Repository owner")


class PullRequestSchema(BaseModel):
    """GitHub pull request schema."""

    id: int = Field(..., description="GitHub PR ID")
    number: int = Field(..., description="PR number")
    title: str = Field(..., description="PR title")
    state: str = Field(..., description="PR state (open, closed)")
    html_url: str = Field(..., description="PR URL")
    user: UserSchema = Field(..., description="PR author")
    merged: bool = Field(default=False, description="Whether PR is merged")
    changed_files: Optional[int] = Field(default=None, description="Number of files changed")

    # Additional fields that might be useful
    body: Optional[str] = Field(default=None, description="PR description")
    created_at: Optional[str] = Field(default=None, description="PR creation timestamp")
    updated_at: Optional[str] = Field(default=None, description="PR update timestamp")


class WebhookPayload(BaseModel):
    """GitHub webhook payload schema."""

    action: str = Field(..., description="Webhook action (opened, closed, edited, etc.)")
    pull_request: PullRequestSchema = Field(..., description="Pull request data")
    repository: RepositorySchema = Field(..., description="Repository data")
    sender: Optional[UserSchema] = Field(default=None, description="User who triggered the event")

    class Config:
        """Pydantic config."""

        # Allow extra fields from GitHub that we don't explicitly define
        extra = "ignore"

