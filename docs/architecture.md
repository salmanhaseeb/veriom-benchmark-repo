# Architecture

## Overview

Veriom Benchmark SaaS is a small multi-tenant SaaS platform, structured as a
monorepo:

```
apps/web       Next.js (App Router, TypeScript, Tailwind) frontend
apps/api       FastAPI backend (the system of record)
apps/worker    Celery worker, sharing the api's application code
packages/shared TypeScript types shared by the frontend
infra          Deployment-related configuration
docs           This documentation
tests          Cross-cutting/integration test placeholders
benchmark      Benchmark case infrastructure (see benchmark/README.md)
```

## Backend layering (apps/api)

The backend follows a strict layered architecture. Each layer only depends on
the layer(s) below it, never sideways or upward:

```
app/api/routes/*        Controllers: HTTP concerns only (parse request,
                         call a service, shape the response). No DB queries,
                         no business rules.
app/api/deps.py         FastAPI dependency wiring (auth, DB session,
                         infrastructure ports).
app/services/*          Application services: business rules, authorization
                         checks, orchestration across repositories and
                         infrastructure. This is where "can this user do
                         this?" and "what happens when X occurs?" live.
app/domain/*            Domain enums/constants with no framework dependency.
app/repositories/*      Data access: SQLAlchemy queries only, no business
                         rules, no authorization checks.
app/models/*             SQLAlchemy ORM models (the persistence schema).
app/infrastructure/*     Adapters for things outside our process: file
                         storage, outbound webhooks, the task queue. Each is
                         defined as an abstract `*Port` interface with one
                         concrete implementation today, so the implementation
                         can be swapped (e.g. local disk -> S3) without
                         touching any calling code.
app/worker/*             Celery app + task definitions. Tasks are thin: they
                         open a DB session and delegate to `app/services`.
```

**Why controllers never touch the database directly:** every route handler
constructs a service (e.g. `ProjectService(db)`) and calls a method on it. The
service is responsible for authorization (via `AuthorizationService`) and for
using repositories to read/write data. This means the same business rule and
the same access check apply whether it's invoked from an HTTP route, a test,
or (in principle) another entry point, and it can be unit-tested without
spinning up HTTP.

**Why authorization is centralized:** `app/services/authorization_service.py`
is the single place that answers "is this user a member/admin/owner of this
organization?" and "is this user a system admin?". Every service that needs
an access check calls into it rather than re-implementing role logic inline.

**Avoiding circular imports between `app.services` and `app.worker`:**
`app.services.document_service` needs to enqueue background work, and
`app.worker.tasks` needs to call back into `app.services` to do the actual
processing. To avoid a circular import, services depend on an abstract
`TaskQueuePort` (`app/infrastructure/task_queue.py`) and enqueue work *by task
name* via `celery_app.send_task(...)` rather than importing the task function
directly.

## Multi-tenancy model

- A `User` can belong to multiple `Organization`s via `Membership`, which
  carries a `role` (`owner`, `admin`, `member`).
- Every tenant-scoped resource (`Project`, `Document`, `ProcessingJob`,
  `ApiKey`, `WebhookEndpoint`, `AuditLog`) is reachable only through its
  parent `Organization`.
- Every service method that reads or writes tenant data takes the
  `organization_id` from the URL path, re-validates that the requesting user
  is a member of *that* organization, and then filters queries by it. A
  resource that exists but belongs to a different organization is treated
  identically to a resource that doesn't exist (`404`), so org membership
  can't be probed by ID.
- `User.is_system_admin` is a separate, orthogonal flag: being an owner of
  an organization grants no cross-tenant access, and the admin endpoints
  (`/admin/*`) check `is_system_admin` explicitly server-side.

## Background processing

Document uploads create a `Document` row and a `ProcessingJob` row (status
`queued`), then enqueue a Celery task by name. The worker:

1. Marks the job `processing`.
2. Runs the (currently placeholder) processing step.
3. Marks the job `completed` or `failed`, with retry/backoff for transient
   failures (`_RecoverableProcessingError`) up to `CELERY_TASK_MAX_RETRIES`,
   and a soft/hard time limit per task.
4. Delivers a `document.processing.completed` / `.failed` webhook event to
   every active webhook endpoint registered on the document's organization,
   with its own bounded retry loop (`WEBHOOK_MAX_RETRIES`) independent of the
   task's own retries.

## Frontend (apps/web)

The frontend is a Next.js App Router application that talks to the FastAPI
backend directly over HTTP/CORS from the browser (no server-side proxy layer
in this v1). Authentication state (the JWT access token) is held in a React
context and persisted to `localStorage` so the frontend doesn't need its own
session store.

**Known v1 simplification:** storing the access token in `localStorage`
(rather than an httpOnly cookie behind a backend-for-frontend layer) is a
deliberate scope trade-off for this baseline, not an oversight — it keeps the
frontend a pure API client with no proxy layer to maintain. It is documented
here so it can be revisited explicitly (e.g. as a benchmark case) rather than
discovered as a surprise.

## Admin area

`/admin/*` endpoints are gated by the `SystemAdminUser` FastAPI dependency,
which checks `User.is_system_admin` on every request. The frontend hides the
"Admin" nav link for non-admins as a convenience, but that is not the
security boundary — the backend check is enforced independently of whatever
the UI shows.
