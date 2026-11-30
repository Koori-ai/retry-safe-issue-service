# Retry-Safe Issue Service

A Python/FastAPI API service that creates and retrieves issues while safely handling client retries with idempotency keys.

## Problem

A client may retry an API request after a timeout, network failure, or lost response. If an API creates a new issue every time it receives a request, retries can create duplicate issue records.

This service demonstrates how an API can recognize a safe retry and return the original result instead of creating a duplicate.

## Current Status

This project is a learning MVP.

Implemented:

- FastAPI application with a health-check endpoint
- Issue creation and retrieval endpoints
- Pydantic request validation
- Server-generated UUID issue IDs
- UTC creation timestamps
- Required `Idempotency-Key` request header
- Safe retry behavior for identical requests
- SHA-256 request hashing
- `409 Conflict` response for conflicting idempotency-key reuse
- Pytest API tests
- GitHub Actions continuous integration

## API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/health` | Confirm that the API service is responding |
| `POST` | `/issues` | Create an issue safely using an idempotency key |
| `GET` | `/issues/{issue_id}` | Retrieve an issue by its server-generated ID |

## Health Check

### Request

```http
GET /health
```

### Successful Response

```json
{
  "status": "ok"
}
```

The current health check confirms that the API process responds. It does not yet check external dependencies such as a database.

## Create an Issue

### Request

```http
POST /issues
Idempotency-Key: request-abc-123
Content-Type: application/json
```

```json
{
  "title": "Login failure",
  "description": "Users receive an error after submitting credentials.",
  "priority": "high"
}
```

### Successful Response

A new issue returns `201 Created`.

```json
{
  "id": "server-generated-uuid",
  "title": "Login failure",
  "description": "Users receive an error after submitting credentials.",
  "priority": "high",
  "status": "open",
  "created_at": "2026-11-30T12:00:00Z"
}
```

The ID and timestamp above are examples. The service generates real values when it processes a request.

## Input Validation

The create-issue endpoint requires:

| Field | Requirements |
|---|---|
| `title` | Text between 1 and 200 characters |
| `description` | Text between 1 and 2,000 characters |
| `priority` | Exactly `low`, `medium`, or `high` |
| `Idempotency-Key` header | Required for every create request |

Invalid requests return `422 Unprocessable Entity`.

## Idempotency Behavior

The `Idempotency-Key` header identifies one logical create operation.

| Request condition | Result |
|---|---|
| New key with valid issue data | Creates a new issue and returns `201 Created` |
| Same key with identical issue data | Returns the original issue without creating a duplicate |
| Same key with different issue data | Returns `409 Conflict` |
| Missing idempotency key | Returns `422 Unprocessable Entity` |

### Safe Retry Example

First request:

```text
Idempotency-Key: request-123
title: Login failure
priority: high
```

If the client does not receive the response and safely retries with the same key and identical issue data, the service returns the original issue. It does not create another issue.

### Conflicting Key-Reuse Example

First request:

```text
Idempotency-Key: request-123
title: Login failure
priority: high
```

Later request:

```text
Idempotency-Key: request-123
title: Database outage
priority: high
```

The service returns `409 Conflict` because one idempotency key cannot represent two different create operations.

## Request Hashing

For each new request, the service creates a SHA-256 hash using the validated client-provided fields:

```text
title + description + priority
```

The service stores this logical mapping:

```text
Idempotency-Key → request hash + original issue
```

When the same key arrives again:

- A matching hash means the request is a safe retry, so the original issue is returned.
- A different hash means the key was reused with different data, so the request is rejected with `409 Conflict`.

## Testing and Continuous Integration

The project uses Pytest for automated API testing.

Current coverage includes:

- Health-check response
- Successful issue creation
- Missing idempotency-key rejection
- Empty-title rejection
- Invalid-priority rejection
- Retrieval of an existing issue
- `404 Not Found` for an unknown issue ID
- Safe retry with the same key and same data
- `409 Conflict` for the same key with different data

GitHub Actions automatically installs dependencies and runs the test suite after each commit to the `main` branch.

## Current Limitations

The current MVP stores issues and idempotency records in Python dictionaries.

As a result:

- Data disappears when the API service restarts.
- Multiple service instances would not share the same data.
- The implementation does not yet protect against concurrent requests.
- Authentication, authorization, rate limiting, monitoring, and deployment environments are not yet implemented.

## Planned Improvements

- PostgreSQL persistence
- Database constraints and migrations
- Transaction handling and race-condition protection
- Structured logging and observability
- Dependency-aware health checks
- Authentication and authorization
- Rate limiting
- Docker and Docker Compose
- Controlled continuous delivery workflow
- Integration tests using PostgreSQL
- Architecture and data-model diagrams
