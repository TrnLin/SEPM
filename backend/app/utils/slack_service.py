"""Slack integration service for sending notifications."""

import logging
from typing import Optional, Dict, Any, List
import httpx

from app.config import settings

logger = logging.getLogger(__name__)


class SlackService:
    """Service for sending messages to Slack."""

    def __init__(self):
        """Initialize Slack service with configuration."""
        self.webhook_url = settings.slack_webhook_url

    def is_configured(self) -> bool:
        """Check if Slack is properly configured."""
        return bool(self.webhook_url and self.webhook_url.startswith("https://hooks.slack.com"))

    async def send_message(
        self,
        text: str,
        blocks: Optional[List[Dict[str, Any]]] = None,
    ) -> bool:
        """
        Send a message to Slack.
        
        Args:
            text: Plain text message (used as fallback and notification text)
            blocks: Optional list of Block Kit blocks for rich formatting
            
        Returns:
            bool: True if successful, False otherwise
        """
        if not self.is_configured():
            logger.warning("Slack is not configured. Skipping message sending.")
            return False

        payload = {"text": text}
        if blocks:
            payload["blocks"] = blocks

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.webhook_url,
                    json=payload,
                    timeout=10.0,
                )
                
                if response.status_code == 200 and response.text == "ok":
                    logger.info("Successfully sent Slack message")
                    return True
                else:
                    logger.error(
                        f"Failed to send Slack message. Status: {response.status_code}, "
                        f"Response: {response.text}"
                    )
                    return False
                    
        except httpx.TimeoutException:
            logger.error("Timeout while sending Slack message")
            return False
        except Exception as e:
            logger.error(f"Error sending Slack message: {e}", exc_info=True)
            return False

    async def notify_pr_created(
        self,
        pr_number: int,
        pr_title: str,
        pr_author: str,
        pr_url: str,
        repository_name: str,
    ) -> bool:
        """
        Send a formatted notification about a new PR to Slack.
        
        Args:
            pr_number: Pull request number
            pr_title: Pull request title
            pr_author: Pull request author
            pr_url: Pull request URL
            repository_name: Repository name
            
        Returns:
            bool: True if successful, False otherwise
        """
        # Plain text fallback
        text = f"🔔 New PR #{pr_number}: {pr_title}"
        
        # Rich formatted blocks using Slack Block Kit
        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"🔔 New Pull Request #{pr_number}",
                    "emoji": True
                }
            },
            {
                "type": "section",
                "fields": [
                    {
                        "type": "mrkdwn",
                        "text": f"*Repository:*\n{repository_name}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Author:*\n{pr_author}"
                    }
                ]
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*Title:*\n{pr_title}"
                }
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"<{pr_url}|View Pull Request on GitHub>"
                }
            },
            {
                "type": "divider"
            },
            {
                "type": "context",
                "elements": [
                    {
                        "type": "mrkdwn",
                        "text": "Please review this pull request when you have a chance! 👀"
                    }
                ]
            }
        ]
        
        return await self.send_message(text=text, blocks=blocks)

    async def notify_pr_merged(
        self,
        pr_number: int,
        pr_title: str,
        pr_author: str,
        pr_url: str,
        repository_name: str,
    ) -> bool:
        """
        Send a notification about a merged PR to Slack.
        
        Args:
            pr_number: Pull request number
            pr_title: Pull request title
            pr_author: Pull request author
            pr_url: Pull request URL
            repository_name: Repository name
            
        Returns:
            bool: True if successful, False otherwise
        """
        text = f"✅ PR #{pr_number} merged: {pr_title}"
        
        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"✅ Pull Request #{pr_number} Merged!",
                    "emoji": True
                }
            },
            {
                "type": "section",
                "fields": [
                    {
                        "type": "mrkdwn",
                        "text": f"*Repository:*\n{repository_name}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Author:*\n{pr_author}"
                    }
                ]
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*Title:*\n{pr_title}"
                }
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"<{pr_url}|View Pull Request on GitHub>"
                }
            },
            {
                "type": "context",
                "elements": [
                    {
                        "type": "mrkdwn",
                        "text": "🎉 Great work!"
                    }
                ]
            }
        ]
        
        return await self.send_message(text=text, blocks=blocks)

    async def notify_pr_closed(
        self,
        pr_number: int,
        pr_title: str,
        pr_author: str,
        pr_url: str,
        repository_name: str,
    ) -> bool:
        """
        Send a notification about a closed PR to Slack.
        
        Args:
            pr_number: Pull request number
            pr_title: Pull request title
            pr_author: Pull request author
            pr_url: Pull request URL
            repository_name: Repository name
            
        Returns:
            bool: True if successful, False otherwise
        """
        text = f"❌ PR #{pr_number} closed: {pr_title}"
        
        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"❌ Pull Request #{pr_number} Closed",
                    "emoji": True
                }
            },
            {
                "type": "section",
                "fields": [
                    {
                        "type": "mrkdwn",
                        "text": f"*Repository:*\n{repository_name}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Author:*\n{pr_author}"
                    }
                ]
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*Title:*\n{pr_title}"
                }
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"<{pr_url}|View Pull Request on GitHub>"
                }
            }
        ]
        
        return await self.send_message(text=text, blocks=blocks)


# Global Slack service instance
slack_service = SlackService()

