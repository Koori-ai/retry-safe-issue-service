# Retry-Safe Issue Service

A Python/FastAPI API service that safely handles retried issue-creation requests using idempotency keys.

## Problem

Clients may retry an API request after a timeout, network failure, or uncertain response. Without protection, a retry can create duplicate issues.

For example:

1. A client sends a request to create an issue.
2. The service creates the issue successfully.
3. The response is lost because of a network timeout.
4. The client retries the request.
5. Without idempotency handling, the service may create a duplicate issue.

## Goal

Build a REST API that creates and retrieves issues while ensuring that repeated requests with the same idempotency key do not create duplicate records.

## Current Implementation

The current MVP implements:

- `GET /health` endpoint
- `POST /issues` endpoint
- `GET /issues/{issue_id}` endpoint
- Request validation with Pydantic models
- Server-generated UUID issue IDs
- UTC creation timestamps
- Required `Idempotency-Key` request header
- Safe retry behavior for the same key and identical request data
- Request hashing with SHA-256
- `409 Conflict` behavior for reuse of the same key with different request data
- Automated tests with Pytest
- Continuous integration with GitHub Actions

## API Behavior

### Health Check

```http
GET /health
```

Successful response:

```json
{
  "status": "ok"
}
```

### Create an Issue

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

A successful new issue returns `201 Created`.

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

The ID and timestamp above are examples. The service generates real values at runtime.

### Retrieve an Issue

```http
GET /issues/{issue_id}
```

- Returns `200 OK` and the issue when the ID exists.
- Returns `404 Not Found` when no issue matches the requested ID.

## Idempotency Rules

The `Idempotency-Key` header represents one logical create operation.

| Request condition | Service behavior |
|---|---|
| New idempotency key with valid issue data | Creates a new issue and returns `201 Created` |
| Same key with identical issue data | Returns the original issue; does not create a duplicate |
| Same key with different issue data | Returns `409 Conflict` |
| Missing idempotency key | Returns `422 Unprocessable Entity` |
| Invalid issue fields | Returns `422 Unprocessable Entity` |

### Safe Retry Example

First request:

```http
POST /issues
Idempotency-Key: request-123
```

```json
{
  "title": "Login failure",
  "description": "Users receive an error after submitting credentials.",
  "priority": "high"
}
```

If the client does not receive the response and retries the same request with the same key and same data, the service returns the original issue. It does not create a second issue.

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

The service rejects the later request with `409 Conflict` because the same idempotency key cannot represent two different create operations.

## Request Hashing Design

For each new issue request, the service creates a SHA-256 hash from the validated client-supplied fields:

```text
title + description + priority
```

The service stores:

```text
Idempotency-Key → request hash + original issue
```

When the same key is received again:

- A matching request hash means it is a safe retry.
- A different request hash means the key was reused with different data, so the service returns `409 Conflict`.

## Testing and Continuous Integration

The project uses Pytest for automated API tests.

Current tests cover:

- Health-check behavior
- Successful issue creation
- Missing idempotency-key rejection
- Retrieval of an existing issue
- `404 Not Found` for an unknown issue ID
- Safe retries using the same key and identical data
- `409 Conflict` for reuse of one key with different request data

GitHub Actions runs the test suite automatically on every commit to the `main` branch.

## Current Limitations

This is a MVP. It currently uses Python dictionaries for in-memory storage.

That means:

- Issues and idempotency records disappear when the service restarts.
- Multiple service instances would not share the same data.
- The in-memory implementation does not protect against concurrent requests.
- The service has no authentication, authorization, rate limiting, database, monitoring, or deployment environment yet.

## Planned Improvements

- PostgreSQL persistence for issues and idempotency records
- Database constraints, transactions, and concurrency protection
- Database migrations
- Structured logging and observability
- Improved health checks for dependencies
- Authentication and authorization
- Rate limiting
- Docker and Docker Compose
- Continuous delivery workflow with controlled deployment approval
- Architecture diagram and API documentation
- Integration tests against PostgreSQL
- Demo script walkthrough

## Summary

This project demonstrates practical backend reliability design.

> I built a FastAPI issue service that prevents duplicate resource creation during client retries. The service uses a client-provided idempotency key and a SHA-256 hash of validated request data. A matching key and hash returns the original issue, while reuse of a key with different request data returns HTTP 409 Conflict. I added automated API tests and GitHub Actions CI to validate the behavior on every commit.
