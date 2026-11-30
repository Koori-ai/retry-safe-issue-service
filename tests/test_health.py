from fastapi.testclient import TestClient

from src.main import app


# TestClient sends simulated HTTP requests directly to our FastAPI application.
# It lets us test endpoint behavior without running a separate web server.
client = TestClient(app)


def test_health_check() -> None:
    """Verify that the API health endpoint reports a successful basic status."""
    # Send a simulated GET request to the endpoint used by monitors, load
    # balancers, or developers to confirm that the API process responds.
    response = client.get("/health")

    # HTTP 200 means the API successfully received and handled the request.
    assert response.status_code == 200

    # The endpoint should return the specific JSON health status we defined.
    assert response.json() == {"status": "ok"}
