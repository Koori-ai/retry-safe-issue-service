from fastapi.testclient import TestClient

from src.main import app


# TestClient sends simulated HTTP requests directly to our FastAPI application.
# It lets us test API behavior without starting a real server.
client = TestClient(app)


def test_create_issue() -> None:
    """Verify that a valid request creates an issue with server-managed fields."""
    # This is the valid issue data a client would send in the JSON request body.
    payload = {
        "title": "Login failure",
        "description": "Users receive an error after submitting credentials.",
        "priority": "high",
    }

    # POST /issues requires an Idempotency-Key header as request metadata.
    response = client.post(
        "/issues",
        json=payload,
        headers={"Idempotency-Key": "test-create-issue-001"},
    )

    # A successfully created resource should return HTTP 201 Created.
    assert response.status_code == 201

    # The response should retain valid client-provided fields.
    body = response.json()
    assert body["title"] == payload["title"]
    assert body["description"] == payload["description"]
    assert body["priority"] == payload["priority"]

    # The server—not the client—assigns the initial status, ID, and timestamp.
    assert body["status"] == "open"
    assert body["id"]
    assert body["created_at"]


def test_missing_idempotency_key_returns_validation_error() -> None:
    """Verify that issue creation is rejected when the required header is absent."""
    payload = {
        "title": "Login failure",
        "description": "Users receive an error after submitting credentials.",
        "priority": "high",
    }

    # This intentionally omits Idempotency-Key. Without a key, the service
    # cannot determine whether a later request is a safe retry or a new request.
    response = client.post("/issues", json=payload)

    # FastAPI returns 422 when a required request field, including a header,
    # is missing or invalid.
    assert response.status_code == 422


def test_repeated_idempotency_key_returns_original_issue() -> None:
    """Verify that a retry with identical data returns the original issue."""
    # Example:
    # First request:
    #   Key: request-123
    #   Body: {"title": "Login failure", "priority": "high"}
    #
    # Retry after a timeout or lost response:
    #   Key: request-123
    #   Body: {"title": "Login failure", "priority": "high"}
    #
    # Both requests represent one logical create operation because the key and
    # request data are the same. The service must return the original issue
    # rather than create a duplicate issue with a new ID.
    payload = {
        "title": "Login failure",
        "description": "Users receive an error after submitting credentials.",
        "priority": "high",
    }

    # Both requests intentionally share the same key to represent one logical action.
    headers = {"Idempotency-Key": "test-retry-safe-request-001"}

    # The first request creates and stores the issue.
    first_response = client.post(
        "/issues",
        json=payload,
        headers=headers,
    )

    # The second request simulates a client retry after an uncertain outcome.
    second_response = client.post(
        "/issues",
        json=payload,
        headers=headers,
    )

    # Both responses are successful create responses in this learning API.
    assert first_response.status_code == 201
    assert second_response.status_code == 201

    # The retry must return the exact original result, not a duplicate issue.
    first_issue = first_response.json()
    second_issue = second_response.json()
    assert second_issue == first_issue


def test_reused_idempotency_key_with_different_data_returns_conflict() -> None:
    """Verify that one key cannot be reused for two different create operations."""
    # Example:
    # First request:
    #   Key: request-123
    #   Body: {"title": "Login failure", "priority": "high"}
    #
    # Later request with the same key:
    #   Key: request-123
    #   Body: {"title": "Database outage", "priority": "high"}
    #
    # The key identifies the original logical operation, but the bodies differ.
    # The service must reject the second request with 409 Conflict rather than
    # return the wrong original issue or create a second issue.
    first_payload = {
        "title": "Login failure",
        "description": "Users receive an error after submitting credentials.",
        "priority": "high",
    }
    second_payload = {
        "title": "Database outage",
        "description": "The application cannot connect to the database.",
        "priority": "high",
    }

    # This key is deliberately reused to test the unsafe/conflicting scenario.
    headers = {"Idempotency-Key": "test-conflicting-request-001"}

    # The first request establishes the key-to-request mapping.
    first_response = client.post(
        "/issues",
        json=first_payload,
        headers=headers,
    )

    # The second request has the same key but different request data.
    second_response = client.post(
        "/issues",
        json=second_payload,
        headers=headers,
    )

    # The original request succeeds; conflicting reuse is rejected.
    assert first_response.status_code == 201
    assert second_response.status_code == 409

    # The API should return a clear explanation for the conflict.
    assert second_response.json() == {
        "detail": (
            "Idempotency-Key has already been used with different request data"
        )
    }
