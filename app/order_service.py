"""Business logic for creating and validating orders."""

from __future__ import annotations

from .models import Order, OrderStatus, ProductQuantity, UnavailableProduct
from .pastry_client import PastryAPIClient


class OrderService:
    """Handles order creation with pastry availability checks.

    Before creating an order, it calls the Pastry API to verify that
    every requested product is available. If any product has status != "available",
    the order is rejected.
    """

    def __init__(self, pastry_client: PastryAPIClient) -> None:
        self.pastry_client = pastry_client
        self.orders: dict[str, Order] = {}

    def place_order(self, customer_id: str, product_quantities: list[ProductQuantity], total_price: float) -> Order | UnavailableProduct:
        """Place a new order after checking product availability.

        Returns:
            Order if all products are available.
            UnavailableProduct if any product is not available.
        """
        for pq in product_quantities:
            try:
                pastry = self.pastry_client.get_pastry(pq.product_name)
                if pastry.status != "available":
                    return UnavailableProduct(
                        product_name=pq.product_name,
                        details=f"{pq.product_name} are not available at the moment",
                    )
            except Exception:
                return UnavailableProduct(
                    product_name=pq.product_name,
                    details=f"Cannot check availability for {pq.product_name}",
                )

        order = Order(
            customer_id=customer_id,
            product_quantities=product_quantities,
            total_price=total_price,
        )
        self.orders[order.id] = order
        return order
