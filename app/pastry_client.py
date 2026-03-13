"""Client for the external Pastry API (third-party service)."""

from __future__ import annotations

import requests

from .models import Pastry


class PastryAPIClient:
    """Calls the external Pastry registry API to check product availability.

    In production, this points to the real Pastry API.
    In tests, Microcks provides a mock version automatically.
    """

    def __init__(self, base_url: str) -> None:
        self.base_url = base_url

    def get_pastry(self, name: str) -> Pastry:
        """Fetch a single pastry by name."""
        response = requests.get(f"{self.base_url}/pastries/{name}", timeout=5)
        response.raise_for_status()
        return Pastry.from_dict(response.json())

    def list_pastries(self, size: str) -> list[Pastry]:
        """List pastries filtered by size (S, M, L)."""
        response = requests.get(f"{self.base_url}/pastries", params={"size": size}, timeout=5)
        response.raise_for_status()
        return [Pastry.from_dict(p) for p in response.json()]
