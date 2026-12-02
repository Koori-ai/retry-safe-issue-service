# Data Model

## Purpose

This document describes the planned PostgreSQL data model for the Retry-Safe Issue Service.

The current implementation uses in-memory Python dictionaries. The PostgreSQL design will replace that temporary storage so issue and idempotency data persists across service restarts and can be safely shared by multiple API instances.

## Entity Relationship

```text
issues
------
id                         ← primary key
title
description
priority
status
created_at

idempotency_records
-------------------
idempotency_key            ← primary key and unique
request_hash
issue_id                   ← foreign key referencing issues.id
created_at
```

Relationship:

```text
One idempotency record → one original issue
```

## Issues Table

The `issues` table stores the authoritative record for each issue created by the service.

| Column | Planned PostgreSQL Type | Constraints | Purpose |
|---|---|---|---|
| `id` | `UUID` | Primary key | Server-generated identifier for an issue |
| `title` | `VARCHAR(200)` | Required | Short issue summary |
| `description` | `TEXT` | Required | Detailed issue context |
| `priority` | `VARCHAR(10)` | Required; allowed values: `low`, `medium`, `high` | Issue priority |
| `status` | `VARCHAR(20)` | Required; initial value: `open` | Current issue state |
| `created_at` | `TIMESTAMPTZ` | Required | UTC time when the service created the issue |

## Idempotency Records Table

The `idempotency_records` table maps one client-provided idempotency key to the original issue created by that logical request.

| Column | Planned PostgreSQL Type | Constraints | Purpose |
|---|---|---|---|
| `idempotency_key` | `VARCHAR(255)` | Primary key and unique | Identifies one logical create operation |
| `request_hash` | `CHAR(64)` | Required | SHA-256 hash of validated request data |
| `issue_id` | `UUID` | Required; foreign key to `issues.id` | Links the idempotency record to the original issue |
| `created_at` | `TIMESTAMPTZ` | Required | UTC time when the record was created |

## Idempotency Behavior

The service will calculate a SHA-256 hash from:

```text
title + description + priority
```

The service will use the `idempotency_records` table as follows:

| Request condition | Database/API behavior |
|---|---|
| Idempotency key does not exist | Create an issue and save a matching idempotency record |
| Key exists and request hash matches | Retrieve and return the original linked issue |
| Key exists and request hash differs | Return `409 Conflict` |
| Key is missing | Return `422 Unprocessable Entity` before database work begins |

## Data Integrity Rules

The database design should enforce important rules rather than relying only on application code:

- `issues.id` must be unique.
- `idempotency_records.idempotency_key` must be unique.
- Every `idempotency_records.issue_id` must reference an existing issue.
- Required issue fields must not be null.
- Priority values must be restricted to `low`, `medium`, or `high`.
- A database transaction must create the issue and idempotency record together.

## Current Scope

The current version treats `idempotency_key` as globally unique because authentication and client identity are not implemented.

A future multi-client design should scope idempotency keys by client or tenant:

```text
UNIQUE (client_id, idempotency_key)
```

That would allow separate authorized clients to use the same key value without conflicting.

## Future Considerations

- Add expiration/retention rules for idempotency records.
- Store the original response status and response data if future endpoints have more complex response behavior.
- Add issue ownership once authentication and authorization are implemented.
- Use database migrations to manage schema changes consistently across environments.
