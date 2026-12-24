import uvicorn
import webbrowser
import threading
import time
import os
import sys

# --- FIX FOR WINDOWED MODE (NO CONSOLE) ---
# If sys.stdout or sys.stderr are None, redirect them to os.devnull
if sys.stdout is None:
    sys.stdout = open(os.devnull, 'w')
if sys.stderr is None:
    sys.stderr = open(os.devnull, 'w')
# ------------------------------------------

def open_browser():
    """Wait for the server to start, then open the browser."""
    time.sleep(1.5)
    webbrowser.open("http://127.0.0.1:8000")

if __name__ == "__main__":
    # If running as a compiled .exe, get the temp folder path
    base_path = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
    
    # Change directory so it finds the 'app' folder and '.env' file
    os.chdir(base_path)
    
    print("Starting Research Atlas... Please wait.")
    
    # Open the browser in the background
    threading.Thread(target=open_browser, daemon=True).start()

    # Run the FastAPI app on port 8000
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, log_level="warning")