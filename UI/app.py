# main.py
import tkinter as tk
from tkinter import messagebox
import threading

# Import our new modules
from tools.session_handler import SessionHandler
from tools.form_filler import FormAutomation
from tools import config

class NitroApp:

    # constructor: tkinter window - session 
    def __init__(self, root):
        self.root = root
        self.session_handler = SessionHandler()
        self.automation = FormAutomation()
        self.auth_data = None  # Will store the sid and full_json
        
        self.setup_ui()
        
        # Background: Prep engine
        threading.Thread(target=self.initialize_engine, daemon=True).start()


    def setup_ui(self):
        self.root.title("Nitro Hybrid v3.5")
        self.root.geometry("450x300")
        
        tk.Label(self.root, text="Nitro Hybrid Automator", font=("Segoe UI", 14, "bold")).pack(pady=15)
        
        self.entry = tk.Entry(self.root, font=("Consolas", 12), width=35, justify='center')
        self.entry.pack(pady=10)
        self.entry.insert(0, "B-X24-2413-02-00000000060")
        
        self.btn = tk.Button(self.root, text="⚡ LAUNCH", bg="#17784D", fg="white", 
                             command=self.handle_launch, state="disabled")
        self.btn.pack(pady=20)
        
        self.status = tk.Label(self.root, text="Warming up...", fg="orange")
        self.status.pack(side="bottom", pady=5)



if __name__ == "__main__":
    root = tk.Tk()
    app = NitroApp(root)
    root.mainloop()