import pytest
import keyring
import tempfile
import shutil
import sys
import os
from pathlib import Path
from unittest.mock import patch
from keyring.backend import KeyringBackend

# Ensure package is importable
sys.path.append(str(Path(__file__).parent.parent))

class MockBackend(KeyringBackend):
    """A simple in-memory keyring backend for testing."""
    priority = 1

    def __init__(self):
        self._storage = {}

    def get_password(self, service, username):
        return self._storage.get((service, username))

    def set_password(self, service, username, password):
        self._storage[(service, username)] = password

    def delete_password(self, service, username):
        try:
            del self._storage[(service, username)]
        except KeyError:
            raise keyring.errors.PasswordDeleteError("Password not found")

@pytest.fixture(autouse=True)
def mock_keyring():
    """
    Automatically mock the keyring backend for all tests.
    Uses custom MockBackend to store credentials in memory.
    """
    backend = MockBackend()
    keyring.set_keyring(backend)
    return backend

@pytest.fixture
def mock_home_dir(monkeypatch):
    """
    Mocks Path.home() to point to a temporary directory.
    This ensures that metadata.json is written to a temp location.
    """
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)
        monkeypatch.setattr(Path, "home", lambda: temp_path)
        yield temp_path

@pytest.fixture
def mock_inputs(monkeypatch):
    """
    Helper to mock standard input and getpass.
    """
    def _mock_input(responses):
        """
        responses: dict mapping prompt (substring) to return value, 
                   or a list to pop from,
                   or a simple iterator.
        """
        iterator = iter(responses) if isinstance(responses, list) else None
        
        def mock_func(prompt=""):
            if iterator:
                return next(iterator)
            return ""
            
        monkeypatch.setattr('builtins.input', mock_func)
        monkeypatch.setattr('getpass.getpass', mock_func)
    
    return _mock_input
