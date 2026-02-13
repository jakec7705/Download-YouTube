import threading
import tkinter as tk
from tkinter import messagebox
import subprocess
from tkinter import scrolledtext  # This is the module that runs commands
import shutil
import os
import sys

# --- ADD THIS FIX FOR PYINSTALLER ---
# Standalone apps don't inherit the user's terminal PATH.
# We must explicitly tell the app where Homebrew tools live.
current_path = os.environ.get("PATH", "")
extra_paths = "/opt/homebrew/bin:/usr/local/bin"

if extra_paths not in current_path:
    # Append the homebrew paths to the system path
    os.environ["PATH"] += os.pathsep + extra_paths
# ------------------------------------

def is_brew_installed():
    """Checks if 'brew' is in the PATH or common locations."""
    # Check if 'brew' is in the system path
    if shutil.which("brew"):
        return True
    
    # Check common manual paths (Apple Silicon vs Intel)
    common_paths = ["/opt/homebrew/bin/brew", "/usr/local/bin/brew"]
    for path in common_paths:
        if shutil.which(path):
            return True
            
    return False

def install_homebrew():
    """Opens a Terminal window to run the official Homebrew installer."""
    # The official install command
    install_cmd = '/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"'
    
    # AppleScript to open Terminal and run the command
    # We use "activate" to bring Terminal to the front
    script = f'''
    tell application "Terminal"
        do script "{install_cmd}"
        activate
    end tell
    '''
    
    try:
        subprocess.run(["osascript", "-e", script], check=True)
        messagebox.showinfo("Installer Started", 
            "A Terminal window has opened.\n\nPlease follow the instructions there to install Homebrew.\n\nRestart this app when finished.")
        root.destroy() # Close app so they can restart after install
    except subprocess.CalledProcessError:
        messagebox.showerror("Error", "Could not open Terminal.")

def show_install_interface():
    """Shows the 'Install Homebrew' button."""
    tk.Label(root, text="Homebrew is missing!", font=("Arial", 16, "bold"), fg="red").pack(pady=20)
    
    info_lbl = tk.Label(root, text="This app requires Homebrew to download videos.\nPlease install it to continue.", wraplength=300)
    info_lbl.pack(pady=10)
    
    btn = tk.Button(root, text="Install Homebrew (Opens Terminal)", 
                    command=install_homebrew, 
                    bg="black", fg="white", 
                    padx=20, pady=10)
    btn.pack(pady=20)
    
    tk.Label(root, text="Note: You will need to enter your password in the Terminal.", font=("Arial", 10, "italic")).pack(pady=10)

def install_ytdlp():
    # Update label to let user know something is happening
    status_label.config(text="Installing or updating yt-dlp... please wait (App may freeze)", fg="blue")
    root.update()  # Force the UI to update immediately

    try:
        # Run the command
        # check=True raises an error if the command fails
        # capture_output=True lets us read the text it prints (optional)
        subprocess.run(["brew", "install", "yt-dlp"], check=True, capture_output=True, text=True)
        
        status_label.config(text="Success! yt-dlp is installed.", fg="green")
        messagebox.showinfo("Success", "yt-dlp was installed or updated successfully!")
        
    except subprocess.CalledProcessError as e:
        # This block runs if the command fails (e.g., brew not found, network error)
        status_label.config(text="Installation Failed.", fg="red")
        messagebox.showerror("Error", f"Failed to install.\nError: {e.stderr}")

    except FileNotFoundError:
        # This runs if 'brew' itself isn't found on the computer
        status_label.config(text="Error: Homebrew not found.", fg="red")

def _update_log(widget, text):
    """Helper to insert text and scroll to bottom"""
    widget.insert(tk.END, text)
    widget.see(tk.END) # Auto-scroll

def download_video():
    url = url_entry.get()
    if not url:
        return

    # 1. Create the Popup Window
    log_window = tk.Toplevel(root)
    log_window.title("Download Progress")
    log_window.geometry("600x400")
    
    # 2. Add a ScrolledText widget (Auto-scrolls)
    log_text = scrolledtext.ScrolledText(log_window, height=20, width=70)
    log_text.pack(padx=10, pady=10, fill="both", expand=True)

    # 3. Define the function that runs in the background
    def task():
        # 1. Dynamically find the user's Desktop folder
        # os.path.expanduser("~") gets the home directory (e.g., /Users/yourname)
        downloads_path = os.path.join(os.path.expanduser("~"), "Desktop")
        
        # 2. Tell yt-dlp to save there, using the video's title as the filename
        output_template = os.path.join(downloads_path, "%(title)s.%(ext)s")

        command = [
            "yt-dlp",
            "-vU",
            "-f", "bv*[vcodec^=avc]+ba/b",
            "--merge-output-format", "mp4",
            "-o", output_template, # <--- THIS FIXES THE READ-ONLY ERROR
            url
        ]

        # Start the process
        process = subprocess.Popen(
            command, 
            stdout=subprocess.PIPE, 
            stderr=subprocess.STDOUT,
            text=True
        )

        # Read line by line as it comes in
        for line in process.stdout:
            # We must use 'root.after' to safely update GUI from a thread
            # This lambda function inserts text and scrolls to the bottom
            log_text.after(0, lambda l=line: _update_log(log_text, l))
        
        process.wait() # Wait for finish
        
        # Check if successful
        if process.returncode == 0:
            log_text.after(0, lambda: messagebox.showinfo("Done", "Download Complete!"))
        else:
            log_text.after(0, lambda: messagebox.showerror("Error", "Something went wrong."))

    # 4. Start the background thread
    threading.Thread(target=task, daemon=True).start()

# Create the main window
root = tk.Tk()
root.title("Visual yt-dlp")
root.geometry("800x200")

if not is_brew_installed():
    show_install_interface()

else:
    # Label (The prompt)
    tk.Label(root, text="YouTube URL:").pack(pady=5, anchor=tk.W, padx=10)

    # Entry (The input box)
    url_entry = tk.Entry(root, fg="black", bg="lightgray", width=85)
    url_entry.pack(pady=5)

    # Add a button
    btn = tk.Button(root, text="Download Video", command=download_video)
    btn.pack()

    # Status Label
    status_label = tk.Label(root, text="")
    status_label.pack(pady=10)

    # 1. Create a frame to hold the buttons
    button_frame = tk.Frame(root)
    button_frame.pack(pady=20)  # Pack the frame into the window

    # Add a button
    btn = tk.Button(button_frame, text="Fix yt-dlp", command=install_ytdlp)
    btn.pack(side=tk.LEFT, padx=10)

    # Label (To show the result)
    result_label = tk.Label(root, text="")
    result_label.pack(pady=10)

    # Set focus to the url entry box
    url_entry.focus()

# Run the app
root.mainloop()

