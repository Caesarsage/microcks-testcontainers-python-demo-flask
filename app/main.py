"""Flask application — Order Service API."""

from __future__ import annotations

import os

from flask import Flask, jsonify, request

from .models import ProductQuantity, UnavailableProduct
from .order_service import OrderService
from .pastry_client import PastryAPIClient


def create_app(pastries_base_url: str | None = None) -> Flask:
    """Application factory.

    Args:
        pastries_base_url: Base URL for the Pastry API.
            In tests, this is set to the Microcks mock endpoint.
            Defaults to the PASTRIES_BASE_URL environment variable.
    """
    app = Flask(__name__)

    base_url = pastries_base_url or os.environ.get("PASTRIES_BASE_URL", "http://localhost:9090/rest/API Pastries/0.0.1")
    pastry_client = PastryAPIClient(base_url)
    order_service = OrderService(pastry_client)

    # Store on app for test access
    app.order_service = order_service  # type: ignore[attr-defined]

    @app.route("/api/orders", methods=["POST"])
    def place_order():
        data = request.get_json()
        if not data:
            return jsonify({"error": "Request body is required"}), 400

        product_quantities = [
            ProductQuantity.from_dict(pq) for pq in data.get("productQuantities", [])
        ]

        result = order_service.place_order(
            customer_id=data["customerId"],
            product_quantities=product_quantities,
            total_price=data["totalPrice"],
        )

        if isinstance(result, UnavailableProduct):
            return jsonify(result.to_dict()), 422

        return jsonify(result.to_dict()), 201

    @app.route("/health")
    def health():
        return jsonify({"status": "UP"})

    return app


if __name__ == "__main__":
    application = create_app()
    application.run(host="0.0.0.0", port=8080)
