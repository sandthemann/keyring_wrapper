import sys
import keyring
import logging
from .utils import generate_hash, MetadataManager
from .gui import get_inputs_gui
from getpass import getpass

logger = logging.getLogger(__name__)

class UserCredentials:
    """
    Manages user credentials for a specific namespace.
    Handles storage, retrieval, masking, and expiration policies.
    """
    
    # Class variable to track identifiers seen in this session per namespace.
    # Format: {namespace: set(identifiers)}
    # This allows reset_all to clean up session-known credentials even if metadata is missing.
    _session_identifiers = {}

    def __init__(self, namespace, reset_days=None, gui=False):
        """
        Initialize the UserCredentials manager.

        Args:
            namespace (str): valid namespace identifier (e.g., project name).
            reset_days (int, optional): Number of days before credentials expire.
            gui (bool, optional): If True, use a GUI popup for input. Defaults to False.
        """
        self.namespace = namespace
        self.reset_days = reset_days
        self.gui = gui
        self.metadata = MetadataManager(namespace)

    def set_credentials(self, fields):
        """
        Ensures that credentials for the given fields exist and are valid.
        Prompts user if missing or expired.

        Args:
            fields (list[dict]): A list of dictionaries defining the required credentials.
                                 Each dict should have 'name', and optionally 'prompt' and 'mask'.
        """
        logger.info(f"Checking credentials for namespace: {self.namespace}")
        missing_fields = []
        
        # Check for command-line override to force update
        force_update = '--update-credentials' in sys.argv
        
        # Ensure namespace exists in session tracker
        if self.namespace not in UserCredentials._session_identifiers:
            UserCredentials._session_identifiers[self.namespace] = set()

        if force_update:
            logger.info("Force update requested via '--update-credentials' flag.")

        for field in fields:
            name = field['name']
            identifier = generate_hash(self.namespace, name)
            
            # Track this identifier for this session so we can clean it up later if needed
            UserCredentials._session_identifiers[self.namespace].add(identifier)
            
            logger.debug(f"Verifying credential: {name} (Hash: {identifier[:8]}...)")
            
            # Check if we need to update based on CLI flag
            if force_update:
                missing_fields.append(field)
                continue
                
            # Check existence in metadata and expiration (if reset_days is set)
            if not self.metadata.is_valid(identifier, self.reset_days):
                logger.debug(f"Credential '{name}' is missing or expired in metadata.")
                missing_fields.append(field)
                continue
                
            # Double check if it is actually in keyring (metadata might be stale)
            if keyring.get_password("keyring_wrapper_storage", identifier) is None:
                logger.warning(f"Credential '{name}' found in metadata but missing from keyring. Re-prompting.")
                missing_fields.append(field)

        if not missing_fields:
            logger.debug("All credentials are valid.")
            return

        # Get inputs
        results = {}
        # improved logic: check if GUI is requested AND not explicitly disabled via CLI flag
        use_gui = self.gui and '--no-gui' not in sys.argv
        
        if use_gui:
            logger.info("Prompting user via GUI.")
            results = get_inputs_gui(missing_fields)
        else:
            if '--no-gui' in sys.argv:
                logger.info("GUI disabled via '--no-gui' flag.")
            
            # Fallback to CLI input using getpass for sensitive fields
            logger.info("Prompting user via CLI.")
            print(f"\nMissing credentials for {self.namespace}. Please enter them below:")
            for field in missing_fields:
                prompt_text = field.get('prompt', f"{field['name']} for {self.namespace}: ")
                
                # Check for explicit mask flag OR standard sensitive names like 'password'
                is_sensitive = field.get('mask', False) or field['name'].lower() in ['password', 'pwd']
                
                if is_sensitive:
                    val = getpass(prompt_text)
                else:
                    val = input(prompt_text)
                results[field['name']] = val

        # Save results to keyring (secure) and update metadata timestamp (local file)
        for name, value in results.items():
            identifier = generate_hash(self.namespace, name)
            keyring.set_password("keyring_wrapper_storage", identifier, value)
            self.metadata.update_timestamp(identifier)
        logger.info(f"Successfully updated {len(results)} credentials.")

    def get_credential(self, name):
        """
        Retrieves a single credential value.

        Args:
            name (str): The name of the credential to retrieve.

        Returns:
            str: The credential value, or None if not found.
        """
        logger.debug(f"Retrieving credential: {name}")
        identifier = generate_hash(self.namespace, name)
        # Fetch the raw secret from the system keyring
        return keyring.get_password("keyring_wrapper_storage", identifier)

    def clear_credentials(self, names):
        """
        Removes specific stored credentials.

        Args:
            names (list[str]): List of credential names to remove.
        """
        for name in names:
            logger.info(f"Clearing credential: {name}")
            identifier = generate_hash(self.namespace, name)
            try:
                keyring.delete_password("keyring_wrapper_storage", identifier)
            except keyring.errors.PasswordDeleteError:
                # Key might already be deleted or never existed
                logger.warning(f"Could not delete '{name}' from keyring (might not exist).")
            
            # Ensure metadata is also removed to prevent inconsistency
            self.metadata.remove_entry(identifier)

    def reset_all(self):
        """
        Clears all values associated with this namespace.
        Removes credentials found in metadata AND any tracked in the current session.
        """
        logger.warning(f"Resetting ALL credentials for namespace: {self.namespace}")
        
        # Start with all known identifiers from metadata storage
        identifiers = set(self.metadata.get_all_identifiers())
        
        # Add identifiers seen in this session (handles case where metadata might be missing/disabled)
        session_ids = UserCredentials._session_identifiers.get(self.namespace, set())
        identifiers.update(session_ids)
        
        for identifier in identifiers:
            try:
                keyring.delete_password("keyring_wrapper_storage", identifier)
            except keyring.errors.PasswordDeleteError:
                 # It's possible we have metadata but no keyring entry
                 pass 
            self.metadata.remove_entry(identifier)
        
        # Clear session cache for this namespace since we wiped everything
        if self.namespace in UserCredentials._session_identifiers:
            UserCredentials._session_identifiers[self.namespace].clear()
