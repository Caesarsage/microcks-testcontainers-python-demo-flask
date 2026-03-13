"""Test the Pastry API client against Microcks mock.

This test proves that our PastryAPIClient correctly:
1. Calls the right endpoints
2. Deserializes responses into Pastry objects
3. Handles different query parameters

The "real" Pastry API is replaced by Microcks running in Docker.
Microcks reads the OpenAPI spec and returns matching example responses.
"""

import pytest

from app.pastry_client import PastryAPIClient


@pytest.mark.integration
class TestPastryAPIClient:

    def test_get_pastry_by_name(self, microcks):
        """Fetch a single pastry — Microcks returns the example from the spec."""
        pastries_url = microcks.get_rest_mock_endpoint("API Pastries", "0.0.1")
        client = PastryAPIClient(pastries_url)

        pastry = client.get_pastry("Millefeuille")
        assert pastry.name == "Millefeuille"
        assert pastry.status == "available"

        pastry = client.get_pastry("Eclair Cafe")
        assert pastry.name == "Eclair Cafe"
        assert pastry.status == "available"

        pastry = client.get_pastry("Eclair Chocolat")
        assert pastry.name == "Eclair Chocolat"
        assert pastry.status == "unknown"

    def test_list_pastries_by_size(self, microcks):
        """List pastries by size — Microcks returns different examples per query."""
        pastries_url = microcks.get_rest_mock_endpoint("API Pastries", "0.0.1")
        client = PastryAPIClient(pastries_url)

        small = client.list_pastries("S")
        assert len(small) == 1

        medium = client.list_pastries("M")
        assert len(medium) == 2

        large = client.list_pastries("L")
        assert len(large) == 2

    def test_verify_mock_was_invoked(self, microcks):
        """Prove that Microcks actually received and counted our requests."""
        assert microcks.verify("API Pastries", "0.0.1") is True
        count = microcks.get_service_invocations_count("API Pastries", "0.0.1")
        assert count > 0, "Expected at least one invocation"
