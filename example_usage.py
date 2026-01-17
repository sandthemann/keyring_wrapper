from keyring_wrapper import UserCredentials
import sys

def example_cli():
    print("--- CLI Example ---")
    # Initialize for a specific namespace
    creds = UserCredentials(namespace="my_cli_app")
    
    # Define fields
    fields = [
        {'name': 'api_user', 'prompt': 'Enter API User: '},
        {'name': 'api_key', 'mask': True} # mask=True hides input
    ]
    
    # This will prompt if they don't exist
    print("Checking credentials...")
    creds.set_credentials(fields)
    
    # Retrieve
    user = creds.get_credential('api_user')
    key = creds.get_credential('api_key')
    
    print(f"Got user: {user}")
    print(f"Got key: {key[:2]}*** (masked for display)")

def example_gui():
    print("\n--- GUI Example ---")
    # Force GUI usage with gui=True
    creds = UserCredentials(namespace="my_gui_app", gui=True)
    
    fields = [
        {'name': 'db_host', 'prompt': 'Database Host: '},
        {'name': 'db_password', 'mask': True}
    ]
    
    print("Checking credentials (GUI should pop up if missing)...")
    creds.set_credentials(fields)
    
    host = creds.get_credential('db_host')
    print(f"Got host: {host}")

def example_expiration():
    print("\n--- Expiration Example (reset_days) ---")
    # This will force a re-prompt if the credential is older than 30 days
    # (Or 0 for immediate validty check if we wanted to test logic, but normally >0)
    creds = UserCredentials(namespace="monthly_token", reset_days=30)
    
    fields = [{'name': 'token', 'prompt': 'Enter Monthly Token: '}]
    creds.set_credentials(fields)
    print("Token valid (updated within last 30 days).")

def example_removal():
    print("\n--- Removal Example (clear_credentials) ---")
    creds = UserCredentials(namespace="temp_project")
    
    # Set something first
    creds.set_credentials([{'name': 'temp_val', 'prompt': 'Enter value to delete: '}])
    print(f"Stored: {creds.get_credential('temp_val')}")
    
    # Remove it
    print("Removing 'temp_val' from 'temp_project'...")
    creds.clear_credentials(['temp_val'])
    
    # Verify
    val = creds.get_credential('temp_val')
    print(f"Value after removal: {val} (Should be None)")

def cleanup():
    print("\n--- Cleanup ---")
    choice = input("Do you want to clear all example credentials created by this script? (y/n): ")
    if choice.lower() == 'y':
        namespaces = ["my_cli_app", "my_gui_app", "monthly_token", "temp_project"]
        for ns in namespaces:
            # reset_all demonstrates clearing everything for a namespace
            print(f"Clearing namespace: {ns}")
            UserCredentials(namespace=ns).reset_all()
        print("Cleanup complete.")
    else:
        print("Credentials preserved.")

if __name__ == "__main__":
    print("Running examples...")
    print("Tip: Run with --update-credentials to force re-entry.\n")
    
    example_cli()
    example_expiration()
    example_removal()
    
    # Uncomment to test GUI (requires functional display)
    example_gui()  
    
    # cleanup()
    print("\nDone.")
