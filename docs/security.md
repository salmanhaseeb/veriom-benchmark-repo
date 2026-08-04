# Security baseline

This document summarizes the secure-by-default practices applied in this
repository's initial (clean) baseline.

- **Password hashing**: `passlib` with `bcrypt` (`app/core/security.py`).
  Passwords are never logged or returned in any API response.
- **JWT authentication**: short-lived access tokens + longer-lived refresh
  tokens, both signed with `SECRET_KEY` (env-configured, no default in code).
  Token type (`access` / `refresh` / `password_reset`) is checked on decode so
  a refresh token can't be used as an access token or vice versa.
- **Parameterised ORM queries**: all data access goes through SQLAlchemy's
  query builder (`app/repositories/*`); no raw/string-interpolated SQL.
- **Organization-level access control**: every tenant-scoped service method
  re-checks membership via `AuthorizationService`; cross-tenant reads return
  `404`, not `403`, to avoid confirming a resource's existence in another
  tenant.
- **Role-based authorization**: `owner` / `admin` / `member` roles gate
  specific actions (e.g. only owners can create/revoke API keys; only
  admin-or-above can archive a project or manage webhooks). An organization
  can never be left without at least one owner.
- **System-admin isolation**: `is_system_admin` is a separate flag from any
  organization role and is checked explicitly server-side on every
  `/admin/*` request.
- **Input validation**: request bodies are validated via Pydantic schemas
  (`app/schemas/*`) with explicit length/format constraints (e.g. minimum
  password length).
- **Safe error responses**: unhandled exceptions are caught by a global
  FastAPI exception handler that logs the full error server-side and returns
  a generic `"Internal server error"` to the client — no stack traces, SQL,
  or file paths are ever returned.
- **No hardcoded secrets**: `SECRET_KEY` and `DATABASE_URL` are required
  environment variables with no default value (`Settings` in
  `app/core/config.py` raises on startup if they're missing). `.env` files
  are gitignored; `.env.example` documents the required variables without
  real values.
- **CORS via environment**: allowed origins come from `CORS_ORIGINS`, not a
  hardcoded list.
- **File upload validation**: content type and size are validated before a
  file is persisted (`DocumentService._validate_upload`); the local storage
  adapter also rejects path-traversal or absolute-path storage keys.
- **API key hashing**: API keys are generated as high-entropy random tokens,
  stored only as a keyed hash (HMAC-SHA256 over `SECRET_KEY`), and the plain
  key is returned exactly once, at creation time.
- **Sensitive values excluded from logs**: audit log metadata never includes
  passwords, tokens, or API keys — only IDs and non-sensitive descriptive
  fields.
- **Least-privilege GitHub Actions**: every workflow sets
  `permissions: contents: read` explicitly at the top level.
- **Non-root containers**: the `api`, `worker`, and `web` Docker images each
  create and run as an unprivileged `appuser` rather than root.

## Known v1 simplifications (not vulnerabilities, but worth tracking)

- The frontend stores the JWT access token in `localStorage` rather than
  behind a backend-for-frontend cookie layer (see `docs/architecture.md`).
- There is no token revocation list; logout is a client-side token discard.
  A compromised access token remains valid until it expires
  (`ACCESS_TOKEN_EXPIRE_MINUTES`).
- Password reset tokens are minted by the service layer but there is no email
  transport wired up; `/auth/password-reset/request` always returns a
  generic 202 without revealing whether the email exists, and the token
  itself is not returned in the response (see `benchmark/README.md` — this
  is a candidate area for future benchmark cases, not a defect in itself).
