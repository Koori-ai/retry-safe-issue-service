from fastapi.testclient import TestClient

from src.main import app


# TestClient sends simulated HTTP requests directly to our FastAPI application.
# It lets us verify the API without running a separate local server.
client = TestClient(app)


def test_get_existing_issue() -> None:
    """Verify that an issue created by POST can later be retrieved by its ID."""
    # First create a real issue. We cannot test successful retrieval with a
    # made-up ID because the temporary in-memory store has never saved it.
    create_payload = {
        "title": "Login failure",
        "description": "Users receive an error after submitting credentials.",
        "priority": "high",
    }

    # This key represents the logical create request used for test setup.
    create_response = client.post(
        "/issues",
        json=create_payload,
        headers={"Idempotency-Key": "test-get-existing-issue-001"},
    )

    # The API generates the ID, so we read it from the create response.
    created_issue = create_response.json()

    # Use the server-generated ID to retrieve the same stored issue.
    get_response = client.get(f"/issues/{created_issue['id']}")

    # The issue exists, so retrieval should succeed.
    assert get_response.status_code == 200

    # The retrieved record should be exactly the issue created during this test.
    assert get_response.json() == created_issue


def test_get_missing_issue_returns_not_found() -> None:
    """Verify that requesting an unknown issue ID returns a clear 404 response."""
    # This ID was never created, so the API should not find a matching record.
    response = client.get("/issues/not-a-real-id")

    # HTTP 404 means the requested resource does not exist.
    assert response.status_code == 404

    # The API response should clearly explain why the request failed.
    assert response.json() == {"detail": "Issue not found"}
