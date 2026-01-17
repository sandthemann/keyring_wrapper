import tkinter as tk
import logging

logger = logging.getLogger(__name__)

def get_inputs_gui(fields):
    """
    Pops up a window to get all missing fields.
    Uses the main Tk root window to ensure proper focus and topmost behavior.
    
    Args:
        fields (list[dict]): List of field definitions (name, prompt, mask).
        
    Returns:
        dict: A dictionary of {field_name: user_input}.
    """
    logger.debug(f"Opening GUI dialog for inputs: {[f['name'] for f in fields]}")
    # Use Tk root window instead of simpledialog to allow full control over window behavior
    root = tk.Tk()
    root.title("Enter Credentials")
    
    # Configure the window to be on top and take focus
    # 'topmost' forces it above other windows
    # 'lift' raises it in the stacking order
    # 'focus_force' grabs input focus (use sparingly, but necessary for modal prompts)
    root.attributes('-topmost', True)
    root.lift()
    root.focus_force()
    
    # Add a header
    tk.Label(root, text="Please enter the following credentials:", font=("Arial", 10, "bold")).grid(row=0, column=0, columnspan=2, pady=(15, 10), padx=20)

    entries = {}
    
    # Layout fields dynamically
    for i, field in enumerate(fields):
        row_idx = i + 1
        prompt = field.get('prompt', f"{field['name']}: ")
        tk.Label(root, text=prompt, anchor="w").grid(row=row_idx, column=0, sticky="w", padx=(20, 10), pady=5)

        # Determine if input should be masked (e.g., passwords)
        show_char = None
        if field.get('mask', False) or field['name'].lower() in ['password', 'pwd']:
            show_char = "*"
        
        entry = tk.Entry(root, show=show_char, width=30)
        entry.grid(row=row_idx, column=1, padx=(10, 20), pady=5)
        entries[field['name']] = entry
    
    # Result container
    result = {}

    def on_submit(event=None):
        logger.info("GUI input submitted.")
        for name, entry in entries.items():
            result[name] = entry.get()
        root.quit() # Stops mainloop
        root.destroy() # Closes window
        logger.debug("GUI window closed.")

    # Add Submit Button
    submit_btn = tk.Button(root, text="Submit", command=on_submit, width=15, bg="#dddddd")
    submit_btn.grid(row=len(fields)+1, column=0, columnspan=2, pady=(15, 15))
    
    # Handle Return key to submit for better UX
    root.bind('<Return>', on_submit)

    # Force geometry calculation and centering (optional but nice)
    root.update_idletasks()
    
    # Center on screen
    width = root.winfo_width()
    height = root.winfo_height()
    x = (root.winfo_screenwidth() // 2) - (width // 2)
    y = (root.winfo_screenheight() // 2) - (height // 2)
    root.geometry(f'{width}x{height}+{x}+{y}')

    # Start the loop
    root.mainloop()

    return result
