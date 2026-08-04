"""Storage abstraction for uploaded documents.

`StoragePort` is the interface application services depend on. `LocalFileStorage`
is the only implementation today; a future `S3Storage` adapter can be dropped in
without changing any calling code, since services depend on the interface, not
the concrete implementation.
"""

from abc import ABC, abstractmethod
from pathlib import Path


class StoragePort(ABC):
    @abstractmethod
    def save(self, *, key: str, content: bytes) -> str:
        """Persist content under `key` and return the storage key actually used."""

    @abstractmethod
    def read(self, *, key: str) -> bytes:
        """Read back the content stored under `key`."""

    @abstractmethod
    def delete(self, *, key: str) -> None:
        """Remove content stored under `key`, if present."""


class LocalFileStorage(StoragePort):
    def __init__(self, base_path: str):
        self._base_path = Path(base_path)
        self._base_path.mkdir(parents=True, exist_ok=True)

    def _resolve(self, key: str) -> Path:
        # Reject any key that could escape the storage root (path traversal).
        candidate = (self._base_path / key).resolve()
        if self._base_path.resolve() not in candidate.parents and candidate != self._base_path.resolve():
            raise ValueError("Invalid storage key")
        return candidate

    def save(self, *, key: str, content: bytes) -> str:
        path = self._resolve(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        return key

    def read(self, *, key: str) -> bytes:
        return self._resolve(key).read_bytes()

    def delete(self, *, key: str) -> None:
        path = self._resolve(key)
        if path.exists():
            path.unlink()


def get_storage() -> StoragePort:
    from app.core.config import get_settings

    settings = get_settings()
    if settings.STORAGE_BACKEND == "local":
        return LocalFileStorage(settings.STORAGE_LOCAL_PATH)
    raise NotImplementedError(f"Unsupported storage backend: {settings.STORAGE_BACKEND}")
