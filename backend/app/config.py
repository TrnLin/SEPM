"""Application configuration and settings management."""

from typing import Literal
from pydantic import Field, PostgresDsn
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Database Configuration
    database_url: PostgresDsn = Field(
        default="postgresql://postgres:password@localhost:5432/github_pr_automation_dev",
        description="PostgreSQL database connection URL",
    )

    # GitHub Webhook Configuration
    github_webhook_secret: str = Field(
        default="",
        description="Secret key for verifying GitHub webhook signatures",
    )

    # Jira Configuration
    jira_url: str = Field(
        default="",
        description="Jira instance URL (e.g., https://your-domain.atlassian.net)",
    )
    jira_email: str = Field(
        default="",
        description="Jira user email for authentication",
    )
    jira_api_token: str = Field(
        default="",
        description="Jira API token for authentication",
    )
    jira_project_key: str = Field(
        default="",
        description="Jira project key to create issues in",
    )

    # Slack Configuration
    slack_webhook_url: str = Field(
        default="",
        description="Slack incoming webhook URL for notifications",
    )

    # Application Configuration
    environment: Literal["development", "production"] = Field(
        default="development",
        description="Application environment",
    )
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(
        default="DEBUG",
        description="Logging level",
    )

    # Server Configuration
    host: str = Field(default="0.0.0.0", description="Server host")
    port: int = Field(default=8000, description="Server port")

    @property
    def database_url_str(self) -> str:
        """Get database URL as string for SQLAlchemy."""
        return str(self.database_url)


# Global settings instance
settings = Settings()

