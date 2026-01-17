"""
Keyring Wrapper Package
======================

A user-friendly wrapper around the `keyring` library to simplify credential management.
Provides automatic prompting (CLI/GUI) for missing credentials, expiration policies,
and secure storage.
"""

from .core import UserCredentials

__all__ = ['UserCredentials']
__version__ = "0.1.0"
