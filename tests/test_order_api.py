"""Test the Order Service API endpoints.

These tests verify that our Flask app:
1. Creates orders when all pastries are available
2. Returns 422 when a pastry is unavailable

The Pastry API is mocked by Microcks, so we get consistent behavior.
"""

import pytest


@pytest.mark.integration
class TestOrderAPI:

    def test_create_valid_order(self, client):
        """POST /api/orders with available pastries returns 201."""
        response = client.post("/api/orders", json={
            "customerId": "test-customer",
            "productQuantities": [
                {"productName": "Millefeuille", "quantity": 1},
                {"productName": "Eclair Cafe", "quantity": 2},
            ],
            "totalPrice": 9.4,
        })

        assert response.status_code == 201
        data = response.get_json()
        assert data["customerId"] == "test-customer"
        assert data["status"] == "CREATED"
        assert len(data["productQuantities"]) == 2
        assert "id" in data

    def test_create_order_with_unavailable_pastry(self, client):
        """POST /api/orders with unavailable pastry returns 422.

        "Eclair Chocolat" has status "unknown" in the Pastry API spec,
        so our service should reject the order.
        """
        response = client.post("/api/orders", json={
            "customerId": "test-customer",
            "productQuantities": [
                {"productName": "Millefeuille", "quantity": 1},
                {"productName": "Eclair Chocolat", "quantity": 1},
            ],
            "totalPrice": 4.8,
        })

        assert response.status_code == 422
        data = response.get_json()
        assert data["productName"] == "Eclair Chocolat"
        assert "not available" in data["details"]
