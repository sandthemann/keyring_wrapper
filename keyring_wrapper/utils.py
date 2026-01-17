import hashlib
import json
import logging
import os
import time
from pathlib import Path

logger = logging.getLogger(__name__)

def generate_hash(namespace, name):
    """
    Generates a SHA256 hash to use as the unique identifier.
    
    Args:
        namespace (str): The namespace identifier.
        name (str): The credential name.
        
    Returns:
        str: Heavily hashed string identifier.
    """
    # Create a unique string combining namespace and name to prevent collision
    raw = f"{namespace}:{name}"
    return hashlib.sha256(raw.encode()).hexdigest()

class MetadataManager:
    """
    Manages metadata (timestamps) for credentials stored in a JSON file.
    Handles storage in ~/.keyring_wrapper/metadata.json.
    """
    def __init__(self, namespace):
        """
        Initialize the MetadataManager.

        Args:
            namespace (str): The namespace to manage metadata for.
        """
        self.namespace = namespace
        # Store metadata in user's home directory under a dedicated folder
        self.dir_path = Path.home() / ".keyring_wrapper"
        self.file_path = self.dir_path / "metadata.json"
        
        # Flag to disable metadata operations if filesystem is inaccessible
        self.disabled = False
        
        # Ensure directory exists
        if not self.dir_path.exists():
            try:
                self.dir_path.mkdir(parents=True, exist_ok=True)
                logger.info(f"Created metadata directory at {self.dir_path}")
            except OSError:
                # Fallback: Disable metadata features if we can't write to home dir
                logger.warning(f"Could not create metadata directory at {self.dir_path}.")
                logger.warning("Credential expiration (reset_days) and timestamp tracking will be unavailable.")
                self.disabled = True

    def _load_data(self):
        """Loads metadata from the JSON file."""
        # Return empty if disabled or file doesn't exist yet
        if self.disabled or not self.file_path.exists():
            return {}
        try:
            with open(self.file_path, 'r') as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError) as e:
            # Corrupted file or read error -> treat as empty
            logger.debug(f"Failed to load metadata: {e}")
            return {}

    def _save_data(self, data):
        """Saves metadata to the JSON file."""
        if self.disabled:
             return
        try:
            with open(self.file_path, 'w') as f:
                json.dump(data, f)
        except OSError as e:
            # If we fail to save, we might want to warn once, but for now silent failure to avoid spam
            logger.debug(f"Failed to save metadata: {e}")
            pass

    def is_valid(self, identifier, reset_days):
        """
        Checks if a credential's metadata is valid (exists and not expired).
        
        Args:
            identifier (str): The hashed credential identifier.
            reset_days (int): Number of days before expiration.
            
        Returns:
            bool: True if valid, False if missing or expired.
        """
        # If metadata tracking is disabled, we assume it's valid (fail open) 
        # to avoid blocking usage, relying on actual keyring existence check in core.py
        if self.disabled:
            return True
            
        data = self._load_data()
        ns_data = data.get(self.namespace, {})
        
        # If identifier not found in metadata for this namespace
        if identifier not in ns_data:
            return False
            
        # If no expiration policy is set, it's valid as long as it exists
        if reset_days is None:
            return True
            
        # Check expiration
        last_updated = ns_data[identifier]
        days_since = (time.time() - last_updated) / (24 * 3600)
        
        return days_since < reset_days

    def update_timestamp(self, identifier):
        """Updates the timestamp for a given credential to now."""
        if self.disabled:
            return
        data = self._load_data()
        
        # Ensure namespace dict exists
        if self.namespace not in data:
            data[self.namespace] = {}
            
        # Set current unix timestamp
        data[self.namespace][identifier] = time.time()
        self._save_data(data)

    def remove_entry(self, identifier):
        """Removes a credential's metadata entry."""
        if self.disabled:
            return
        data = self._load_data()
        if self.namespace in data and identifier in data[self.namespace]:
            del data[self.namespace][identifier]
            self._save_data(data)

    def get_all_identifiers(self):
        """Returns all credential identifiers for this namespace."""
        if self.disabled:
            return []
        data = self._load_data()
        return list(data.get(self.namespace, {}).keys())
