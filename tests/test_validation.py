from fastapi.testclient import TestClient

from src.main import app


# TestClient sends simulated requests directly to our FastAPI application.
client = TestClient(app)


def test_empty_issue_title_returns_validation_error() -> None:
    """Verify that an issue cannot be created with an empty title."""
    payload = {
        "title": "",
        "description": "Users receive an error after submitting credentials.",
        "priority": "high",
    }

    # Include the required header so this test isolates title validation,
    # rather than failing because the Idempotency-Key is missing.
    response = client.post(
        "/issues",
        json=payload,
        headers={"Idempotency-Key": "test-empty-title-001"},
    )

    # FastAPI returns 422 when request data fails Pydantic validation.
    assert response.status_code == 422


def test_invalid_priority_returns_validation_error() -> None:
    """Verify that an issue priority must be low, medium, or high."""
    payload = {
        "title": "Login failure",
        "description": "Users receive an error after submitting credentials.",
        "priority": "urgent",
    }

    # Include the required header so this test isolates priority validation.
    response = client.post(
        "/issues",
        json=payload,
        headers={"Idempotency-Key": "test-invalid-priority-001"},
    )

    # "urgent" is not an allowed priority, so the request is rejected.
    assert response.status_code == 422
