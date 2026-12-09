"""Shared FastAPI dependencies for domain routers."""

from collections.abc import Iterator

from .database.suppliers import SupplierDatabase, get_database


def get_supplier_database() -> Iterator[SupplierDatabase]:
    """Yield the supplier persistence adapter for dependency overrides in tests."""
    yield get_database()