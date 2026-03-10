"""Pytest configuration and fixtures."""

import pytest


@pytest.fixture
def test_user():
    """Fixture for test user."""
    return {
        "username": "testuser",
        "email": "test@example.com",
        "password": "testpass123"
    }


@pytest.fixture
def test_query():
    """Fixture for test query."""
    return "What is artificial intelligence?"
