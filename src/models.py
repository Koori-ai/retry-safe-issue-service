from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class IssueCreate(BaseModel):
    """Validated data that a client must provide to create a new issue."""

    # A short, non-empty summary makes an issue identifiable in lists and logs.
    title: str = Field(min_length=1, max_length=200)

    # A non-empty description provides the context needed to investigate the issue.
    description: str = Field(min_length=1, max_length=2_000)

    # Restrict priority to a known set of values to prevent inconsistent data,
    # such as "urgent", "High", or other client-specific variations.
    priority: Literal["low", "medium", "high"]


class IssueResponse(BaseModel):
    """The issue record returned by the API after successful creation or retrieval."""

    # The API service generates the ID rather than trusting a client-provided value.
    id: str

    # These fields come from the validated IssueCreate request.
    title: str
    description: str
    priority: Literal["low", "medium", "high"]

    # A new issue always begins in the open state in this learning MVP.
    status: Literal["open"]

    # The API service records the creation time in UTC.
    created_at: datetime


class IdempotencyRecord(BaseModel):
    """Internal record used to safely identify retries of a create request."""

    # A SHA-256 fingerprint of the client-supplied issue fields. It lets the
    # service distinguish a safe retry from reuse of the same key with new data.
    request_hash: str

    # The original issue returned when a client safely retries the same request.
    issue: IssueResponse
