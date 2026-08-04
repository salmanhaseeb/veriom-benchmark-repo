"""Service-layer exceptions. The API layer maps these to HTTP responses so
that services never depend on FastAPI or HTTP status codes directly."""


class ServiceError(Exception):
    pass


class NotFoundError(ServiceError):
    pass


class PermissionDeniedError(ServiceError):
    pass


class ConflictError(ServiceError):
    pass


class ValidationFailedError(ServiceError):
    pass


class AuthenticationError(ServiceError):
    pass
