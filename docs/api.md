# API reference

The API is self-documenting via OpenAPI/Swagger. With the backend running:

- Interactive docs: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- Raw OpenAPI schema: `http://localhost:8000/openapi.json`

All endpoints below are prefixed with `/api/v1`. Authenticated endpoints
expect `Authorization: Bearer <access_token>`.

## Health

| Method | Path      | Auth | Description                                          |
| ------ | --------- | ---- | ----------------------------------------------------- |
| GET    | `/health` | none | Overall status + DB / Redis / worker connectivity      |

## Auth

| Method | Path                            | Auth | Description                          |
| ------ | -------------------------------- | ---- | ------------------------------------- |
| POST   | `/auth/register`                 | none | Create a user account                 |
| POST   | `/auth/login`                    | none | Exchange credentials for a token pair |
| POST   | `/auth/refresh`                  | none | Exchange a refresh token for a new access token |
| POST   | `/auth/logout`                   | user | Client-side token discard             |
| POST   | `/auth/password-reset/request`   | none | Request a password reset (generic response either way) |
| POST   | `/auth/password-reset/confirm`   | none | Confirm a password reset with a token |
| GET    | `/auth/me`                       | user | Current user                          |

## Organizations

| Method | Path                                          | Auth              | Description                     |
| ------ | ---------------------------------------------- | ----------------- | -------------------------------- |
| POST   | `/organizations`                               | user              | Create an organization (creator becomes owner) |
| GET    | `/organizations`                               | user              | List organizations the caller belongs to |
| GET    | `/organizations/{organization_id}`             | member            | Get an organization                |
| GET    | `/organizations/{organization_id}/members`     | member            | List members                       |
| POST   | `/organizations/{organization_id}/members`     | admin/owner       | Invite an existing user by email  |
| PATCH  | `/organizations/{organization_id}/members/{membership_id}` | admin/owner (owner for owner role) | Change a member's role |
| DELETE | `/organizations/{organization_id}/members/{membership_id}` | admin/owner | Remove a member |

## Projects

| Method | Path                                                        | Auth        | Description       |
| ------ | ------------------------------------------------------------ | ----------- | ------------------ |
| GET    | `/organizations/{organization_id}/projects`                  | member      | List projects      |
| POST   | `/organizations/{organization_id}/projects`                  | member      | Create a project    |
| GET    | `/organizations/{organization_id}/projects/{project_id}`     | member      | Get a project       |
| PATCH  | `/organizations/{organization_id}/projects/{project_id}`     | member      | Update a project    |
| POST   | `/organizations/{organization_id}/projects/{project_id}/archive` | admin/owner | Archive a project |

## Documents

| Method | Path                                                                          | Auth   | Description              |
| ------ | ------------------------------------------------------------------------------ | ------ | -------------------------- |
| GET    | `/organizations/{organization_id}/projects/{project_id}/documents`             | member | List documents             |
| POST   | `/organizations/{organization_id}/projects/{project_id}/documents`             | member | Upload a document (multipart `file`); creates a queued processing job |

## API keys

| Method | Path                                                | Auth  | Description                         |
| ------ | ----------------------------------------------------- | ----- | ------------------------------------- |
| GET    | `/organizations/{organization_id}/api-keys`           | admin/owner | List keys (never includes the plain key or hash) |
| POST   | `/organizations/{organization_id}/api-keys`           | owner | Create a key; plain key returned once |
| DELETE | `/organizations/{organization_id}/api-keys/{api_key_id}` | owner | Revoke a key                      |

## Webhooks

| Method | Path                                                    | Auth        | Description               |
| ------ | ---------------------------------------------------------| ----------- | --------------------------- |
| GET    | `/organizations/{organization_id}/webhooks`               | member      | List webhook endpoints      |
| POST   | `/organizations/{organization_id}/webhooks`               | admin/owner | Register a webhook endpoint |
| DELETE | `/organizations/{organization_id}/webhooks/{endpoint_id}` | admin/owner | Delete a webhook endpoint   |

Delivered events: `document.processing.completed`, `document.processing.failed`.
Each delivery is signed with `X-Webhook-Signature` (HMAC-SHA256 of the raw
body using the endpoint's per-endpoint secret) and retried up to
`WEBHOOK_MAX_RETRIES` times with exponential backoff.

## Audit logs

| Method | Path                                             | Auth   | Description                  |
| ------ | --------------------------------------------------| ------ | ------------------------------- |
| GET    | `/organizations/{organization_id}/audit-logs`      | member | List recent audit log entries (most recent first) |

## Admin (system-admin only)

| Method | Path                  | Auth          | Description            |
| ------ | ----------------------| ------------- | ------------------------- |
| GET    | `/admin/organizations`| system admin  | List every organization   |
| GET    | `/admin/users`        | system admin  | List every user           |
