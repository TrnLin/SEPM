"""Security utilities for webhook verification."""

import hmac
import hashlib
import logging

logger = logging.getLogger(__name__)


def verify_github_signature(payload_body: bytes, signature_header: str, secret: str) -> bool:
    """
    Verify that the webhook payload was sent from GitHub by validating the signature.
    
    GitHub signs webhook payloads with HMAC-SHA256 using the webhook secret.
    The signature is sent in the X-Hub-Signature-256 header in the format: sha256=<signature>
    
    Reference: https://docs.github.com/en/webhooks/using-webhooks/validating-webhook-deliveries
    
    Args:
        payload_body: Raw request body as bytes
        signature_header: Value of X-Hub-Signature-256 header
        secret: Webhook secret configured in GitHub App
        
    Returns:
        bool: True if signature is valid, False otherwise
        
    Example:
        signature = request.headers.get("X-Hub-Signature-256", "")
        is_valid = verify_github_signature(await request.body(), signature, settings.github_webhook_secret)
    """
    if not signature_header:
        logger.warning("No signature header provided")
        return False

    if not secret:
        logger.error("Webhook secret is not configured")
        return False

    # GitHub signature format is "sha256=<signature>"
    if not signature_header.startswith("sha256="):
        logger.warning(f"Invalid signature format: {signature_header[:20]}...")
        return False

    # Extract the signature from the header
    github_signature = signature_header[7:]  # Remove "sha256=" prefix

    # Compute HMAC-SHA256 hash of the payload using the secret
    computed_hash = hmac.new(
        key=secret.encode("utf-8"),
        msg=payload_body,
        digestmod=hashlib.sha256,
    )
    computed_signature = computed_hash.hexdigest()

    # Use constant-time comparison to prevent timing attacks
    is_valid = hmac.compare_digest(computed_signature, github_signature)

    if not is_valid:
        logger.warning("Webhook signature verification failed")
        logger.debug(f"Expected: {computed_signature[:20]}...")
        logger.debug(f"Received: {github_signature[:20]}...")

    return is_valid

