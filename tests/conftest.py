"""Shared test fixtures for Flask demo.

This file sets up:
1. A Microcks container that mocks the external Pastry API
2. A Flask test client that talks to the Microcks mock
"""

from pathlib import Path

import pytest

from microcks_testcontainers import MicrocksContainer

RESOURCES = Path(__file__).parent.parent / "test-resources"


@pytest.fixture(scope="session")
def microcks():
    """Start a Microcks container for the entire test session.

    Loads:
    - The Pastry API spec (third-party API we depend on) as main artifact
    - The Order Service spec (our own API) as main artifact
    """
    with (
        MicrocksContainer()
        .with_main_artifacts(
            [
                str(RESOURCES / "third-parties" / "apipastries-openapi.yaml"),
                str(RESOURCES / "order-service-openapi.yaml"),
            ]
        )
    ) as mc:
        yield mc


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
