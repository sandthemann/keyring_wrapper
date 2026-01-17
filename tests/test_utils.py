import pytest
import time
from unittest.mock import patch
from pathlib import Path
from keyring_wrapper.utils import generate_hash, MetadataManager

def test_generate_hash():
    """Test that hashing is consistent."""
    h1 = generate_hash("my-app", "api_key")
    h2 = generate_hash("my-app", "api_key")
    h3 = generate_hash("other-app", "api_key")
    
    assert h1 == h2
    assert h1 != h3
    assert isinstance(h1, str)
    assert len(h1) == 64  # SHA256 length

def test_metadata_manager_creation(mock_home_dir):
    """Test metadata directory creation."""
    mm = MetadataManager("test_ns")
    assert mm.dir_path.exists()
    assert (mock_home_dir / ".keyring_wrapper").exists()
    assert not mm.disabled

def test_metadata_manager_persistence(mock_home_dir):
    """Test saving and loading metadata."""
    mm = MetadataManager("test_ns")
    identifier = generate_hash("test_ns", "key1")
    
    # Update timestamp
    mm.update_timestamp(identifier)
    
    # Reload from file manually to verify consistency
    mm2 = MetadataManager("test_ns")
    data = mm2._load_data()
    assert identifier in data["test_ns"]
    assert isinstance(data["test_ns"][identifier], float)

def test_metadata_validity(mock_home_dir):
    """Test expiration logic."""
    mm = MetadataManager("test_ns")
    identifier = generate_hash("test_ns", "key1")
    
    # Not set yet
    assert not mm.is_valid(identifier, reset_days=30)
    
    # Set it
    mm.update_timestamp(identifier)
    assert mm.is_valid(identifier, reset_days=30)
    
    # Test expiration logic manually
    # Manipulate logic or mock time, but here we can just verify immediate validiy
    # If reset_days is None, it should be always valid if exists
    assert mm.is_valid(identifier, reset_days=None)

def test_metadata_expiration(mock_home_dir, monkeypatch):
    """Test actual expiration."""
    mm = MetadataManager("test_ns")
    identifier = generate_hash("test_ns", "key1")
    mm.update_timestamp(identifier)
    
    # Mock time to be 31 days in future
    future_time = time.time() + (31 * 24 * 3600)
    monkeypatch.setattr(time, 'time', lambda: future_time)
    
    assert not mm.is_valid(identifier, reset_days=30)
    assert mm.is_valid(identifier, reset_days=32)

def test_metadata_disabled_fallback(monkeypatch, caplog):
    """Test graceful degradation if filesystem is unwritable."""
    # Mock Path.mkdir to raise OSError
    def mock_mkdir(*args, **kwargs):
        raise OSError("Permission denied")
    
    with patch('pathlib.Path.mkdir', side_effect=mock_mkdir):
        with patch('pathlib.Path.exists', return_value=False):
            mm = MetadataManager("test_ns")
            assert mm.disabled
            assert "Could not create metadata directory" in caplog.text
            
            # Should fail open (return True for is_valid) to ensure keyring check happens
            assert mm.is_valid("some_id", 30) is True
