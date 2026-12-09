"""
TinyDB database integration for supplier storage.

This module handles:
- Persistent JSON database setup
- Document ID exposure (TinyDB generates these)
- Simple CRUD operations
- Filtering support

Key concepts:
- TinyDB: A lightweight JSON-based database (not SQL)
- Persistent storage: Data survives application restart
- Document IDs: TinyDB generates unique IDs automatically
- Query builders: TinyDB's where() syntax for filtering
"""

from pathlib import Path
from datetime import datetime
from typing import Any
from tinydb import TinyDB, Query


# Database file location (in the same directory as this module)
DB_PATH = Path(__file__).parents[1] / "db.json"


class SupplierDatabase:
    """
    Simple wrapper around TinyDB for supplier operations.
    
    This keeps database logic separated from the FastAPI routes.
    When the app starts, TinyDB automatically creates db.json if it doesn't exist.
    """
    
    def __init__(self, db_path: Path = DB_PATH):
        """Initialize database connection."""
        self.db = TinyDB(str(db_path))
    
    def insert_supplier(self, supplier_data: dict[str, Any]) -> int:
        """
        Insert a new supplier and return its TinyDB document ID.
        
        Args:
            supplier_data: Dictionary with supplier fields
            
        Returns:
            int: The TinyDB-generated document ID
        """
        # TinyDB's insert() returns the document ID
        doc_id = self.db.insert(supplier_data)
        return doc_id
    
    def get_supplier_by_id(self, doc_id: int) -> dict[str, Any] | None:
        """
        Retrieve a supplier by its TinyDB document ID.
        
        Args:
            doc_id: The document ID
            
        Returns:
            Supplier dict with 'id' field, or None if not found
        """
        doc = self.db.get(doc_id=doc_id)
        if doc is None:
            return None
        
        # Add the document ID to the response so the API exposes it
        doc["id"] = doc.doc_id
        return doc
    
    def get_all_suppliers(
        self, 
        country: str | None = None,
        category: str | None = None,
    ) -> list[dict[str, Any]]:
        """
        Retrieve all suppliers with optional filtering.
        
        Args:
            country: Optional country filter (e.g., "USA")
            category: Optional category filter (e.g., "medical_supplies")
            
        Returns:
            List of supplier dicts with 'id' fields
        """
        Supplier = Query()
        
        # Build query filters
        query = Supplier.name.exists()  # Always true; just starts the query
        
        if country:
            query = query & (Supplier.country == country)
        
        if category:
            # Categories is a list; check if category is in that list
            query = query & (Supplier.categories.test(lambda cats: category in cats))
        
        # Execute query and add doc_id to each result
        results = self.db.search(query)
        for doc in results:
            doc["id"] = doc.doc_id
        
        return results
    
    def update_supplier_rate(self, doc_id: int, new_rate: float) -> bool:
        """
        Update a supplier's monthly rate and record the update timestamp.
        
        Args:
            doc_id: The document ID
            new_rate: New monthly rate value
            
        Returns:
            True if updated, False if supplier not found
        """
        doc = self.db.get(doc_id=doc_id)
        if doc is None:
            return False
        
        # Update rate and timestamp
        self.db.update(
            {"monthly_rate": new_rate, "updated_at": datetime.now().isoformat()},
            doc_ids=[doc_id]
        )
        return True
    
    def update_supplier_status(self, doc_id: int, new_status: str) -> bool:
        """
        Update a supplier's status (active or suspended).
        
        Args:
            doc_id: The document ID
            new_status: New status value
            
        Returns:
            True if updated, False if supplier not found
        """
        doc = self.db.get(doc_id=doc_id)
        if doc is None:
            return False
        
        self.db.update(
            {"status": new_status, "updated_at": datetime.now().isoformat()},
            doc_ids=[doc_id]
        )
        return True
    
    def delete_supplier(self, doc_id: int) -> bool:
        """
        Delete a supplier by ID.
        
        Note: In a real system, we'd use soft-delete (set status=suspended).
        This hard-delete is here for API completeness per the briefing.
        
        Args:
            doc_id: The document ID
            
        Returns:
            True if deleted, False if supplier not found
        """
        doc = self.db.get(doc_id=doc_id)
        if doc is None:
            return False
        
        self.db.remove(doc_ids=[doc_id])
        return True
    
    def supplier_exists_by_name_and_country(self, name: str, country: str) -> bool:
        """
        Check if a supplier already exists (used for seeding idempotency).
        
        Args:
            name: Supplier name
            country: Country code
            
        Returns:
            True if exists, False otherwise
        """
        Supplier = Query()
        result = self.db.search(
            (Supplier.name == name) & (Supplier.country == country)
        )
        return len(result) > 0
    
    def get_all_supplier_names(self) -> list[tuple[str, str]]:
        """
        Get all existing supplier names and countries.
        Used for seeding to prevent duplicates.
        
        Returns:
            List of (name, country) tuples
        """
        docs = self.db.all()
        return [(doc["name"], doc["country"]) for doc in docs]
    
    def close(self):
        """Close the database connection."""
        self.db.close()


# Global lazy database instance for the current TinyDB implementation.
db: SupplierDatabase | None = None


def get_database() -> SupplierDatabase:
    """
    Get the global database instance.
    Creates it if it doesn't exist.
    """
    global db
    if db is None:
        db = SupplierDatabase()
    return db


def close_database() -> None:
    """Close and clear the database instance during application shutdown."""
    global db
    if db is not None:
        db.close()
        db = None
