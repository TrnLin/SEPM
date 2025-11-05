"""Jira integration service for creating issues and notifications."""

import logging
from typing import Optional, Dict, Any
import httpx
from base64 import b64encode

from app.config import settings

logger = logging.getLogger(__name__)


class JiraService:
    """Service for interacting with Jira API."""

    def __init__(self):
        """Initialize Jira service with configuration."""
        self.base_url = settings.jira_url.rstrip("/")
        self.email = settings.jira_email
        self.api_token = settings.jira_api_token
        self.project_key = settings.jira_project_key
        
        # Create basic auth header
        auth_str = f"{self.email}:{self.api_token}"
        auth_bytes = auth_str.encode("utf-8")
        auth_b64 = b64encode(auth_bytes).decode("utf-8")
        
        self.headers = {
            "Authorization": f"Basic {auth_b64}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    def is_configured(self) -> bool:
        """Check if Jira is properly configured."""
        return bool(
            self.base_url
            and self.email
            and self.api_token
            and self.project_key
        )

    async def create_issue(
        self,
        summary: str,
        description: str,
        issue_type: str = "Task",
    ) -> Optional[Dict[str, Any]]:
        """
        Create a new Jira issue.
        
        Args:
            summary: Issue summary/title
            description: Issue description
            issue_type: Jira issue type (Task, Story, Bug, etc.)
            
        Returns:
            dict: Created issue data or None if failed
        """
        if not self.is_configured():
            logger.warning("Jira is not configured. Skipping issue creation.")
            return None

        endpoint = f"{self.base_url}/rest/api/3/issue"
        
        payload = {
            "fields": {
                "project": {
                    "key": self.project_key
                },
                "summary": summary,
                "description": {
                    "type": "doc",
                    "version": 1,
                    "content": [
                        {
                            "type": "paragraph",
                            "content": [
                                {
                                    "type": "text",
                                    "text": description
                                }
                            ]
                        }
                    ]
                },
                "issuetype": {
                    "name": issue_type
                }
            }
        }

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    endpoint,
                    json=payload,
                    headers=self.headers,
                    timeout=10.0,
                )
                
                if response.status_code in (200, 201):
                    issue_data = response.json()
                    logger.info(
                        f"Successfully created Jira issue: {issue_data.get('key')} - {summary}"
                    )
                    return issue_data
                else:
                    logger.error(
                        f"Failed to create Jira issue. Status: {response.status_code}, "
                        f"Response: {response.text}"
                    )
                    return None
                    
        except httpx.TimeoutException:
            logger.error("Timeout while creating Jira issue")
            return None
        except Exception as e:
            logger.error(f"Error creating Jira issue: {e}", exc_info=True)
            return None

    async def add_comment(
        self,
        issue_key: str,
        comment_text: str,
    ) -> bool:
        """
        Add a comment to an existing Jira issue.
        
        Args:
            issue_key: Jira issue key (e.g., "PROJ-123")
            comment_text: Comment text to add
            
        Returns:
            bool: True if successful, False otherwise
        """
        if not self.is_configured():
            logger.warning("Jira is not configured. Skipping comment addition.")
            return False

        endpoint = f"{self.base_url}/rest/api/3/issue/{issue_key}/comment"
        
        payload = {
            "body": {
                "type": "doc",
                "version": 1,
                "content": [
                    {
                        "type": "paragraph",
                        "content": [
                            {
                                "type": "text",
                                "text": comment_text
                            }
                        ]
                    }
                ]
            }
        }

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    endpoint,
                    json=payload,
                    headers=self.headers,
                    timeout=10.0,
                )
                
                if response.status_code in (200, 201):
                    logger.info(f"Successfully added comment to Jira issue: {issue_key}")
                    return True
                else:
                    logger.error(
                        f"Failed to add comment to Jira issue. Status: {response.status_code}, "
                        f"Response: {response.text}"
                    )
                    return False
                    
        except httpx.TimeoutException:
            logger.error("Timeout while adding comment to Jira issue")
            return False
        except Exception as e:
            logger.error(f"Error adding comment to Jira issue: {e}", exc_info=True)
            return False

    async def notify_pr_created(
        self,
        pr_number: int,
        pr_title: str,
        pr_author: str,
        pr_url: str,
        repository_name: str,
    ) -> Optional[Dict[str, Any]]:
        """
        Create a Jira issue to notify about a new PR.
        
        Args:
            pr_number: Pull request number
            pr_title: Pull request title
            pr_author: Pull request author
            pr_url: Pull request URL
            repository_name: Repository name
            
        Returns:
            dict: Created issue data or None if failed
        """
        summary = f"New PR #{pr_number}: {pr_title}"
        
        description = (
            f"A new pull request has been created:\n\n"
            f"Repository: {repository_name}\n"
            f"PR Number: #{pr_number}\n"
            f"Title: {pr_title}\n"
            f"Author: {pr_author}\n"
            f"URL: {pr_url}\n\n"
            f"Please review the pull request."
        )
        
        return await self.create_issue(
            summary=summary,
            description=description,
            issue_type="Task",
        )


# Global Jira service instance
jira_service = JiraService()

