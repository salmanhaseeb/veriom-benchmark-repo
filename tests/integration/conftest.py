import os
import uuid

import pytest
import requests

API_BASE_URL = os.environ.get("API_BASE_URL", "http://localhost:8000/api/v1")


@pytest.fixture(scope="session")
def api_base_url() -> str:
    return API_BASE_URL


@pytest.fixture()
def registered_user(api_base_url: str) -> dict:
    email = f"integration-{uuid.uuid4().hex[:12]}@example.com"
    password = "correct-horse-battery-9"
    response = requests.post(
        f"{api_base_url}/auth/register",
        json={"email": email, "password": password, "full_name": "Integration Test User"},
        timeout=10,
    )
    response.raise_for_status()

    login = requests.post(f"{api_base_url}/auth/login", json={"email": email, "password": password}, timeout=10)
    login.raise_for_status()
    tokens = login.json()

    return {"email": email, "password": password, "access_token": tokens["access_token"]}
