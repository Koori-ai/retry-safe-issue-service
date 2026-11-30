import hashlib
import json
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import FastAPI, Header, HTTPException, status

from src.models import IdempotencyRecord, IssueCreate, IssueResponse


app = FastAPI(
    title="Retry-Safe Issue Service",
    version="0.1.0",
)

# Temporary in-memory storage for the learning MVP.
# This data disappears whenever the API service restarts.
issues: dict[str, IssueResponse] = {}

# Each key maps to both the original issue and a fingerprint of its request data.
idempotency_records: dict[str, IdempotencyRecord] = {}


def calculate_request_hash(issue: IssueCreate) -> str:
    """Create a repeatable SHA-256 fingerprint from client-supplied issue fields."""
    request_data = {
        "title": issue.title,
        "description": issue.description,
        "priority": issue.priority,
    }

    # Sorting keys ensures the same logical JSON data produces the same hash,
    # even if field order differs in a client request.
    canonical_request = json.dumps(
        request_data,
        sort_keys=True,
        separators=(",", ":"),
    )

    return hashlib.sha256(canonical_request.encode("utf-8")).hexdigest()


@app.get("/health")
def health_check() -> dict[str, str]:
    """Return a basic indication that the API process is responding."""
    return {"status": "ok"}


@app.post(
    "/issues",
    response_model=IssueResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_issue(
    issue: IssueCreate,
    idempotency_key: str = Header(alias="Idempotency-Key"),
) -> IssueResponse:
    request_hash = calculate_request_hash(issue)
    existing_record = idempotency_records.get(idempotency_key)

    if existing_record is not None:
        # Reusing a key for different issue data is ambiguous and unsafe.
        if existing_record.request_hash != request_hash:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Idempotency-Key has already been used with different "
                    "request data"
                ),
            )

        # Same key and same request data: safely return the original result.
        return existing_record.issue

    # Server-managed fields prevent clients from choosing issue IDs or timestamps.
    created_issue = IssueResponse(
        id=str(uuid4()),
        title=issue.title,
        description=issue.description,
        priority=issue.priority,
        status="open",
        created_at=datetime.now(timezone.utc),
    )

    issues[created_issue.id] = created_issue
    idempotency_records[idempotency_key] = IdempotencyRecord(
        request_hash=request_hash,
        issue=created_issue,
    )

    return created_issue


@app.get("/issues/{issue_id}")
def get_issue(issue_id: str) -> IssueResponse:
    """Return a stored issue or a clear 404 response when it does not exist."""
    saved_issue = issues.get(issue_id)

    if saved_issue is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Issue not found",
        )

    return saved_issue
