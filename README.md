# Keyring Wrapper

A user-friendly Python wrapper around `keyring` to simplify credential management for scripts and applications.

## Features

- **Easy Input**: Prompts users for missing credentials via CLI or GUI.
- **Secure Storage**: Stores secrets in system keyring; metadata (timestamps) in a local file.
- **Rotations**: Enforce credential updates after `reset_days`.
- **Masking**: Automatically masks password inputs.
- **Updates**: Force update via `--update-credentials` flag or constructor options.

## Installation

```bash
pip install keyring-wrapper
# or with uv
uv add keyring-wrapper
```

## Usage

### Basic Example

```python
from keyring_wrapper import UserCredentials

# Initialize with a namespace (project name)
creds = UserCredentials(namespace="my_project")

# Define required fields
fields = [
    {'name': 'username', 'prompt': 'Enter Username: '},
    {'name': 'password', 'mask': True}
]

# Ensure credentials exist (prompts if missing)
creds.set_credentials(fields)

# Retrieve values
username = creds.get_credential('username')
password = creds.get_credential('password')

print(f"Logged in as {username}")
```

### Advanced Options

```python
# Force GUI prompts and expire after 30 days
creds = UserCredentials(namespace="prod_db", reset_days=30, gui=True)

# Clears specific credentials
creds.clear_credentials(['password'])

# Resets everything for this namespace
creds.reset_all()
```

### CLI Flags

Run your script with `--update-credentials` to force a re-prompt for all fields:

```bash
uv run my_script.py --update-credentials
```

Run with `--no-gui` to force CLI prompts even if `gui=True` is set in code:

```bash
uv run my_script.py --no-gui
```
