import tempfile

import pytest

from app.infrastructure.storage import LocalFileStorage


@pytest.fixture()
def storage() -> LocalFileStorage:
    return LocalFileStorage(tempfile.mkdtemp(prefix="veriom-storage-test-"))


def test_save_and_read_round_trips(storage: LocalFileStorage) -> None:
    storage.save(key="org1/proj1/file.txt", content=b"hello")
    assert storage.read(key="org1/proj1/file.txt") == b"hello"


def test_delete_removes_content(storage: LocalFileStorage) -> None:
    storage.save(key="org1/file.txt", content=b"hello")
    storage.delete(key="org1/file.txt")
    with pytest.raises(FileNotFoundError):
        storage.read(key="org1/file.txt")


def test_path_traversal_key_is_rejected(storage: LocalFileStorage) -> None:
    with pytest.raises(ValueError):
        storage.save(key="../../etc/passwd", content=b"malicious")


def test_absolute_path_key_is_rejected(storage: LocalFileStorage) -> None:
    with pytest.raises(ValueError):
        storage.save(key="/etc/passwd", content=b"malicious")
