"""Webhook endpoints for receiving GitHub events."""

import logging
from typing import Dict, Any
from fastapi import APIRouter, Request, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import ValidationError

from app.database import get_db
from app.config import settings
from app.schemas.webhook_schema import WebhookPayload
from app.models.repository import Repository
from app.models.pull_request import PullRequest, PRStatus
from app.utils.security import verify_github_signature
from app.utils.jira_service import jira_service
from app.utils.slack_service import slack_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


@router.post("/github")
async def receive_github_webhook(
    request: Request,
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """
    Receive and process GitHub webhook events.
    
    This endpoint:
    1. Verifies the webhook signature for security
    2. Parses and validates the payload
    3. Stores/updates repository and PR data in the database
    4. Logs the complete webhook details
    
    Args:
        request: FastAPI request object
        db: Database session dependency
        
    Returns:
        dict: Success response with processed data
        
    Raises:
        HTTPException: 401 if signature is invalid, 400 if payload is invalid
    """
    # Step 1: Check event type
    event_type = request.headers.get("X-GitHub-Event", "")
    logger.info(f"Received GitHub webhook: event_type={event_type}")
    
    # Only process pull_request events
    if event_type != "pull_request":
        logger.info(f"Ignoring non-pull_request event: {event_type}")
        return {
            "status": "ignored",
            "message": f"Event type '{event_type}' is not processed by this endpoint",
        }
    
    # Step 2: Extract signature header
    signature = request.headers.get("X-Hub-Signature-256", "")
    if not signature:
        logger.warning("Webhook received without signature header")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing X-Hub-Signature-256 header",
        )

    # Step 3: Get raw request body for signature verification
    raw_body = await request.body()

    # Step 4: Verify signature
    if not verify_github_signature(raw_body, signature, settings.github_webhook_secret):
        logger.error("Webhook signature verification failed")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid webhook signature",
        )

    logger.info("Webhook signature verified successfully")

    # Step 5: Parse and validate JSON payload
    try:
        body_json = await request.json()
        payload = WebhookPayload(**body_json)
    except ValidationError as e:
        logger.error(f"Invalid webhook payload: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid webhook payload: {str(e)}",
        )
    except Exception as e:
        logger.error(f"Failed to parse webhook payload: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to parse webhook payload",
        )

    # Step 6: Log webhook details
    logger.info(f"Pull request webhook: action={payload.action}")
    logger.info(f"Repository: {payload.repository.full_name} (ID: {payload.repository.id})")
    logger.info(f"PR #{payload.pull_request.number}: {payload.pull_request.title}")
    logger.info(f"Author: {payload.pull_request.user.login}")
    logger.info(f"State: {payload.pull_request.state}, Merged: {payload.pull_request.merged}")
    logger.info(f"Files changed: {payload.pull_request.changed_files}")
    logger.info(f"URL: {payload.pull_request.html_url}")

    try:
        # Step 7: Create or update repository record
        repository = db.query(Repository).filter(
            Repository.github_repo_id == payload.repository.id
        ).first()

        if repository:
            # Update existing repository
            repository.name = payload.repository.full_name
            repository.owner = payload.repository.owner.login
            repository.url = payload.repository.html_url
            logger.info(f"Updated existing repository: {repository.name}")
        else:
            # Create new repository
            repository = Repository(
                github_repo_id=payload.repository.id,
                name=payload.repository.full_name,
                owner=payload.repository.owner.login,
                url=payload.repository.html_url,
            )
            db.add(repository)
            db.flush()  # Flush to get the repository.id
            logger.info(f"Created new repository: {repository.name}")

        # Step 8: Determine PR status
        if payload.pull_request.merged:
            pr_status = PRStatus.MERGED
        elif payload.pull_request.state == "closed":
            pr_status = PRStatus.CLOSED
        else:
            pr_status = PRStatus.OPEN

        # Step 9: Create or update pull request record
        pull_request = db.query(PullRequest).filter(
            PullRequest.github_pr_id == payload.pull_request.id
        ).first()

        if pull_request:
            # Update existing PR
            pull_request.pr_number = payload.pull_request.number
            pull_request.title = payload.pull_request.title
            pull_request.author = payload.pull_request.user.login
            pull_request.url = payload.pull_request.html_url
            pull_request.status = pr_status
            logger.info(f"Updated existing PR #{pull_request.pr_number}")
        else:
            # Create new PR
            pull_request = PullRequest(
                github_pr_id=payload.pull_request.id,
                pr_number=payload.pull_request.number,
                title=payload.pull_request.title,
                author=payload.pull_request.user.login,
                url=payload.pull_request.html_url,
                status=pr_status,
                repository_id=repository.id,
                files_changed=[],  # Will be populated in future enhancements
            )
            db.add(pull_request)
            logger.info(f"Created new PR #{pull_request.pr_number}")

        # Step 10: Commit changes to database
        db.commit()

        logger.info("Webhook processed successfully and stored in database")

        # Step 11: Notify external services based on action
        jira_issue = None
        slack_sent = False
        
        if payload.action == "opened":
            # Notify Jira
            logger.info("PR was opened, notifying Jira...")
            jira_issue = await jira_service.notify_pr_created(
                pr_number=payload.pull_request.number,
                pr_title=payload.pull_request.title,
                pr_author=payload.pull_request.user.login,
                pr_url=payload.pull_request.html_url,
                repository_name=payload.repository.full_name,
            )
            
            if jira_issue:
                logger.info(f"Jira issue created: {jira_issue.get('key')}")
            else:
                logger.warning("Failed to create Jira issue for new PR")
            
            # Notify Slack
            logger.info("PR was opened, notifying Slack...")
            slack_sent = await slack_service.notify_pr_created(
                pr_number=payload.pull_request.number,
                pr_title=payload.pull_request.title,
                pr_author=payload.pull_request.user.login,
                pr_url=payload.pull_request.html_url,
                repository_name=payload.repository.full_name,
            )
            
            if slack_sent:
                logger.info("Slack notification sent successfully")
            else:
                logger.warning("Failed to send Slack notification for new PR")
        
        elif payload.action == "closed" and payload.pull_request.merged:
            # PR was merged
            logger.info("PR was merged, notifying Slack...")
            slack_sent = await slack_service.notify_pr_merged(
                pr_number=payload.pull_request.number,
                pr_title=payload.pull_request.title,
                pr_author=payload.pull_request.user.login,
                pr_url=payload.pull_request.html_url,
                repository_name=payload.repository.full_name,
            )
        
        elif payload.action == "closed" and not payload.pull_request.merged:
            # PR was closed without merging
            logger.info("PR was closed, notifying Slack...")
            slack_sent = await slack_service.notify_pr_closed(
                pr_number=payload.pull_request.number,
                pr_title=payload.pull_request.title,
                pr_author=payload.pull_request.user.login,
                pr_url=payload.pull_request.html_url,
                repository_name=payload.repository.full_name,
            )

        # Step 12: Return success response
        response_data = {
            "status": "success",
            "message": "Webhook processed successfully",
            "data": {
                "action": payload.action,
                "repository": payload.repository.full_name,
                "pr_number": payload.pull_request.number,
                "pr_title": payload.pull_request.title,
                "pr_author": payload.pull_request.user.login,
                "pr_status": pr_status.value,
            },
        }
        
        # Add Jira issue info if created
        if jira_issue:
            response_data["data"]["jira_issue_key"] = jira_issue.get("key")
            response_data["data"]["jira_issue_url"] = f"{jira_service.base_url}/browse/{jira_issue.get('key')}"
        
        # Add Slack notification status
        if slack_sent:
            response_data["data"]["slack_notified"] = True
        
        return response_data

    except Exception as e:
        logger.error(f"Failed to process webhook: {e}", exc_info=True)
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process webhook: {str(e)}",
        )

