"""Shared test fixtures for Flask demo.

This file sets up:
1. A Microcks container that mocks the external Pastry API
2. A Flask test client that talks to the Microcks mock

Set KEEP_MICROCKS=1 to leave Microcks running after the tests, on a fixed
port, so you can open its UI and inspect the results:

    KEEP_MICROCKS=1 pytest -v -m integration
    open http://localhost:8585
    docker rm -f microcks-demo      # when you are done
"""

import os
from pathlib import Path

import docker
import pytest
import requests
from testcontainers.core.config import testcontainers_config

from microcks_testcontainers import MicrocksContainer

RESOURCES = Path(__file__).parent.parent / "test-resources"

KEEP_MICROCKS = os.environ.get("KEEP_MICROCKS", "").lower() in ("1", "true", "yes")
KEPT_NAME = "microcks-demo"
KEPT_PORT = 8585


def _remove_kept_container():
    """Remove the container left behind by a previous KEEP_MICROCKS run."""
    try:
        docker.from_env().containers.get(KEPT_NAME).remove(force=True)
    except docker.errors.NotFound:
        pass


@pytest.fixture(scope="session")
def microcks():
    """Start a Microcks container for the entire test session.

    Loads:
    - The Pastry API spec (third-party API we depend on) as main artifact
    - The Order Service spec (our own API) as main artifact
    """
    container = (
        MicrocksContainer()
        .with_main_artifacts(
            [
                str(RESOURCES / "third-parties" / "apipastries-openapi.yaml"),
                str(RESOURCES / "order-service-openapi.yaml"),
            ]
        )
        # The contract test asks Microcks to call our Flask app on the host.
        # Docker Desktop resolves host.docker.internal by itself; on Linux
        # (and so on CI runners) it has to be mapped to the host gateway.
        .with_kwargs(extra_hosts={"host.docker.internal": "host-gateway"})
    )

    if not KEEP_MICROCKS:
        with container as mc:
            yield mc
        return

    # Keep mode: fixed name and port, and no automatic clean-up.
    _remove_kept_container()
    testcontainers_config.ryuk_disabled = True
    container.with_name(KEPT_NAME).with_bind_ports(MicrocksContainer.MICROCKS_HTTP_PORT, KEPT_PORT)
    container.start()
    yield container


@pytest.fixture(scope="session")
def flask_app(microcks):
    """Create a Flask app configured to use the Microcks mock for Pastry API."""
    from app.main import create_app

    pastries_url = microcks.get_rest_mock_endpoint("API Pastries", "0.0.1")
    app = create_app(pastries_base_url=pastries_url)
    app.config["TESTING"] = True
    return app


@pytest.fixture(scope="session")
def client(flask_app):
    """Flask test client for making HTTP requests."""
    return flask_app.test_client()


def _latest_contract_test_url(base_url: str) -> str | None:
    """Link to the most recent Order Service contract test in the Microcks UI."""
    try:
        services = requests.get(f"{base_url}/api/services", timeout=5).json()
        service_id = next(s["id"] for s in services if s["name"] == "Order Service API")
        tests = requests.get(f"{base_url}/api/tests/service/{service_id}", timeout=5).json()
        latest = max(tests, key=lambda t: t["testNumber"])
        return f"{base_url}/#/tests/{latest['id']}"
    except (requests.RequestException, StopIteration, ValueError, KeyError):
        return None


def pytest_terminal_summary(terminalreporter):
    """Tell the user where the kept Microcks is, and how to stop it."""
    if not KEEP_MICROCKS:
        return
    base_url = f"http://localhost:{KEPT_PORT}"
    terminalreporter.section("Microcks is still running")
    terminalreporter.write_line(f"UI:            {base_url}")
    contract_test_url = _latest_contract_test_url(base_url)
    if contract_test_url:
        terminalreporter.write_line(f"Contract test: {contract_test_url}")
    terminalreporter.write_line(f"Stop it with:  docker rm -f {KEPT_NAME}")
