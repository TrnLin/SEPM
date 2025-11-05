"""Tests for webhook endpoints and signature verification."""

import hmac
import hashlib
import json
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.database import Base, get_db
from app.utils.security import verify_github_signature
from app.models.repository import Repository
from app.models.pull_request import PullRequest

# Test database setup (SQLite in-memory for speed)
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    """Override database dependency for testing."""
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_database():
    """Create tables before each test and drop after."""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


# Test data
WEBHOOK_SECRET = "test_secret_key_12345"
SAMPLE_WEBHOOK_PAYLOAD = {
    "action": "opened",
    "pull_request": {
        "id": 123456789,
        "number": 42,
        "title": "Add new feature",
        "state": "open",
        "html_url": "https://github.com/owner/repo/pull/42",
        "user": {"login": "testuser"},
        "merged": False,
        "changed_files": 5,
        "body": "This PR adds a new feature",
        "created_at": "2024-01-01T12:00:00Z",
        "updated_at": "2024-01-01T12:00:00Z",
    },
    "repository": {
        "id": 987654321,
        "name": "repo",
        "full_name": "owner/repo",
        "html_url": "https://github.com/owner/repo",
        "owner": {"login": "owner"},
    },
    "sender": {"login": "testuser"},
}


def generate_signature(payload: dict, secret: str) -> str:
    """Generate GitHub webhook signature for testing."""
    payload_bytes = json.dumps(payload).encode("utf-8")
    signature = hmac.new(
        key=secret.encode("utf-8"),
        msg=payload_bytes,
        digestmod=hashlib.sha256,
    ).hexdigest()
    return f"sha256={signature}"


class TestSignatureVerification:
    """Tests for GitHub webhook signature verification."""

    def test_valid_signature(self):
        """Test that valid signature passes verification."""
        payload = b"test payload"
        secret = "test_secret"
        
        # Generate valid signature
        signature = hmac.new(
            key=secret.encode("utf-8"),
            msg=payload,
            digestmod=hashlib.sha256,
        ).hexdigest()
        signature_header = f"sha256={signature}"
        
        assert verify_github_signature(payload, signature_header, secret) is True

    def test_invalid_signature(self):
        """Test that invalid signature fails verification."""
        payload = b"test payload"
        secret = "test_secret"
        invalid_signature = "sha256=invalid_signature_here"
        
        assert verify_github_signature(payload, invalid_signature, secret) is False

    def test_missing_signature_header(self):
        """Test that missing signature header fails verification."""
        payload = b"test payload"
        secret = "test_secret"
        
        assert verify_github_signature(payload, "", secret) is False

    def test_wrong_signature_format(self):
        """Test that wrong signature format fails verification."""
        payload = b"test payload"
        secret = "test_secret"
        wrong_format = "sha1=some_signature"  # Should be sha256
        
        assert verify_github_signature(payload, wrong_format, secret) is False

    def test_empty_secret(self):
        """Test that empty secret fails verification."""
        payload = b"test payload"
        signature = "sha256=some_signature"
        
        assert verify_github_signature(payload, signature, "") is False


class TestWebhookEndpoint:
    """Tests for the webhook endpoint."""

    def test_health_check(self):
        """Test that health check endpoint works."""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "database" in data

    def test_root_endpoint(self):
        """Test that root endpoint works."""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "version" in data

    def test_webhook_with_valid_signature(self, monkeypatch):
        """Test webhook endpoint with valid signature and payload."""
        # Mock the webhook secret
        monkeypatch.setenv("GITHUB_WEBHOOK_SECRET", WEBHOOK_SECRET)
        
        # Reload settings to pick up the new environment variable
        from app import config
        config.settings = config.Settings()
        
        payload_str = json.dumps(SAMPLE_WEBHOOK_PAYLOAD)
        signature = generate_signature(SAMPLE_WEBHOOK_PAYLOAD, WEBHOOK_SECRET)
        
        response = client.post(
            "/webhooks/github",
            content=payload_str,
            headers={
                "X-Hub-Signature-256": signature,
                "Content-Type": "application/json",
            },
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert data["data"]["pr_number"] == 42
        assert data["data"]["pr_title"] == "Add new feature"

    def test_webhook_without_signature(self):
        """Test that webhook without signature returns 401."""
        response = client.post(
            "/webhooks/github",
            json=SAMPLE_WEBHOOK_PAYLOAD,
        )
        
        assert response.status_code == 401
        assert "signature" in response.json()["detail"].lower()

    def test_webhook_with_invalid_signature(self, monkeypatch):
        """Test that webhook with invalid signature returns 401."""
        monkeypatch.setenv("GITHUB_WEBHOOK_SECRET", WEBHOOK_SECRET)
        from app import config
        config.settings = config.Settings()
        
        response = client.post(
            "/webhooks/github",
            json=SAMPLE_WEBHOOK_PAYLOAD,
            headers={"X-Hub-Signature-256": "sha256=invalid_signature"},
        )
        
        assert response.status_code == 401

    def test_webhook_with_invalid_payload(self, monkeypatch):
        """Test that webhook with invalid payload returns 400."""
        monkeypatch.setenv("GITHUB_WEBHOOK_SECRET", WEBHOOK_SECRET)
        from app import config
        config.settings = config.Settings()
        
        invalid_payload = {"invalid": "data"}
        signature = generate_signature(invalid_payload, WEBHOOK_SECRET)
        
        response = client.post(
            "/webhooks/github",
            json=invalid_payload,
            headers={"X-Hub-Signature-256": signature},
        )
        
        assert response.status_code == 400

    def test_pr_creation_in_database(self, monkeypatch):
        """Test that webhook creates PR record in database."""
        monkeypatch.setenv("GITHUB_WEBHOOK_SECRET", WEBHOOK_SECRET)
        from app import config
        config.settings = config.Settings()
        
        payload_str = json.dumps(SAMPLE_WEBHOOK_PAYLOAD)
        signature = generate_signature(SAMPLE_WEBHOOK_PAYLOAD, WEBHOOK_SECRET)
        
        response = client.post(
            "/webhooks/github",
            content=payload_str,
            headers={
                "X-Hub-Signature-256": signature,
                "Content-Type": "application/json",
            },
        )
        
        assert response.status_code == 200
        
        # Check database
        db = TestingSessionLocal()
        try:
            repo = db.query(Repository).filter(
                Repository.github_repo_id == SAMPLE_WEBHOOK_PAYLOAD["repository"]["id"]
            ).first()
            assert repo is not None
            assert repo.name == "owner/repo"
            
            pr = db.query(PullRequest).filter(
                PullRequest.github_pr_id == SAMPLE_WEBHOOK_PAYLOAD["pull_request"]["id"]
            ).first()
            assert pr is not None
            assert pr.pr_number == 42
            assert pr.title == "Add new feature"
            assert pr.author == "testuser"
        finally:
            db.close()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

