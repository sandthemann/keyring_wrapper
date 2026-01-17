import pytest
import sys
import keyring
from unittest.mock import patch, MagicMock
from keyring_wrapper.core import UserCredentials
from keyring_wrapper.utils import generate_hash

def test_set_and_get_credential(mock_keyring, mock_inputs, mock_home_dir):
    """Test basic setting and retrieving of credentials."""
    uc = UserCredentials("test_app")
    fields = [{'name': 'api_key'}]
    
    # Mock input to return "secret_value"
    mock_inputs(["secret_value"])
    
    uc.set_credentials(fields)
    
    # Verify retrieval via class
    val = uc.get_credential('api_key')
    assert val == "secret_value"
    
    # Verify retrieval via raw keyring
    h = generate_hash("test_app", "api_key")
    assert keyring.get_password("keyring_wrapper_storage", h) == "secret_value"

def test_missing_and_masked_input(mock_keyring, mock_home_dir):
    """Test mixed inputs with masking."""
    uc = UserCredentials("test_app")
    fields = [
        {'name': 'user'},
        {'name': 'password', 'mask': True}
    ]
    
    with patch('builtins.input', return_value="my_user"), \
         patch('keyring_wrapper.core.getpass', return_value="my_pass"):
        uc.set_credentials(fields)
        
    assert uc.get_credential('user') == "my_user"
    assert uc.get_credential('password') == "my_pass"

def test_persistence_check(mock_keyring, mock_home_dir):
    """Test that existing credentials are not re-prompted."""
    uc = UserCredentials("test_app")
    fields = [{'name': 'api_key'}]
    
    # First set
    with patch('builtins.input', return_value="val1"):
        uc.set_credentials(fields)
        
    # Second set - should NOT prompt
    with patch('builtins.input', side_effect=Exception("Should not be called")):
        uc.set_credentials(fields)
        
    assert uc.get_credential('api_key') == "val1"

def test_force_update_flag(mock_keyring, mock_home_dir):
    """Test --update-credentials flag."""
    uc = UserCredentials("test_app")
    fields = [{'name': 'api_key'}]
    
    # First set
    with patch('builtins.input', return_value="val1"):
        uc.set_credentials(fields)
        
    # Force update
    with patch.object(sys, 'argv', ['script.py', '--update-credentials']):
        with patch('builtins.input', return_value="val2"):
            uc.set_credentials(fields)
            
    assert uc.get_credential('api_key') == "val2"

def test_no_gui_flag(mock_keyring, mock_home_dir):
    """Test --no-gui flag overrides gui=True."""
    # Initialize with gui=True
    uc = UserCredentials("test_app", gui=True)
    fields = [{'name': 'api_key'}]
    
    # Set --no-gui flag
    with patch.object(sys, 'argv', ['script.py', '--no-gui']):
        # Patch gui function to fail if called
        with patch('keyring_wrapper.core.get_inputs_gui', side_effect=Exception("GUI called!")):
            with patch('builtins.input', return_value="val_cli"):
                uc.set_credentials(fields)
                
    assert uc.get_credential('api_key') == "val_cli"

def test_reset_all_robustness(mock_keyring, mock_home_dir):
    """Test reset_all cleans up session tracked items."""
    uc = UserCredentials("test_app")
    fields = [{'name': 'temp_key'}]
    
    with patch('builtins.input', return_value="temp"):
        uc.set_credentials(fields)
    
    # Verify it exists
    assert uc.get_credential('temp_key') == "temp"
    
    # Call reset_all
    uc.reset_all()
    
    # Verify it is gone
    assert uc.get_credential('temp_key') is None
    # Verify metadata is gone (if we checked impl, but functionally satisfied)
