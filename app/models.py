"""Domain models for the Order Service."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from enum import Enum


class OrderStatus(str, Enum):
    CREATED = "CREATED"
    VALIDATED = "VALIDATED"
    CANCELED = "CANCELED"
    FAILED = "FAILED"


@dataclass
class ProductQuantity:
    product_name: str
    quantity: int

    def to_dict(self) -> dict:
        return {"productName": self.product_name, "quantity": self.quantity}

    @classmethod
    def from_dict(cls, data: dict) -> ProductQuantity:
        return cls(product_name=data["productName"], quantity=data["quantity"])


@dataclass
class Order:
    customer_id: str
    product_quantities: list[ProductQuantity]
    total_price: float
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    status: OrderStatus = OrderStatus.CREATED

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "status": self.status.value,
            "customerId": self.customer_id,
            "productQuantities": [pq.to_dict() for pq in self.product_quantities],
            "totalPrice": self.total_price,
        }


@dataclass
class Pastry:
    name: str
    description: str
    size: str
    price: float
    status: str

    @classmethod
    def from_dict(cls, data: dict) -> Pastry:
        return cls(
            name=data["name"],
            description=data.get("description", ""),
            size=data.get("size", ""),
            price=data.get("price", 0),
            status=data.get("status", "unknown"),
        )


@dataclass
class UnavailableProduct:
    product_name: str
    details: str

    def to_dict(self) -> dict:
        return {"productName": self.product_name, "details": self.details}
