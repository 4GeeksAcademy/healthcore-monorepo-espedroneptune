"""Compatibility entry point for running the API tests manually."""

import pytest


if __name__ == "__main__":
    raise SystemExit(pytest.main(["-q", "services/healthcore_api/tests/test_suppliers.py"]))