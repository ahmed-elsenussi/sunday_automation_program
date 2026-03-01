import tkinter as tk
from tkinter import messagebox
import os, threading, json, time, pythoncom
from concurrent.futures import ThreadPoolExecutor
from ui import *
from processor import PropertyProcessor

# --- PATHS & GLOBALS ---
STORAGE = "./storage"
DB_PATH = os.path.join(STORAGE, "database.json")
API_KEY = "AIzaSyALEKhP3GgnN1GxusDC57ZG0NJaEAORk9E"

os.makedirs(STORAGE, exist_ok=True)
proc = PropertyProcessor(API_KEY)

# State Tracking
cards = {}
active_tasks = 0
db_lock = threading.Lock()
task_lock = threading.Lock()
btn_process = None  # Reference for the START button

def io_db(data=None):
    """Safe Database IO: Only saves successful results."""
    with db_lock:
        db = {}
        if os.path.exists(DB_PATH):
            try:
                with open(DB_PATH, 'r', encoding='utf-8') as f:
                    db = json.load(f)
            except:
                db = {}
        
        if data is None: 
            return db
        
        db.update(data)
        with open(DB_PATH, 'w', encoding='utf-8') as f:
            json.dump(db, f, indent=4, ensure_ascii=False)

def find_files(folder):
    """Deep scan for required files."""
    mapping = {}
    for root_dir, _, files in os.walk(os.path.join(STORAGE, folder)):
        for f in files:
            path = os.path.join(root_dir, f)
            ext = f.lower()
            if ext.endswith(('.jpg', '.png', '.jpeg')): mapping['image'] = path
            elif ext.endswith(('.xlsx', '.xls')): mapping['excel'] = path
            elif ext.endswith('.zip'): mapping['zip'] = path
            elif ext.endswith('.dwg'): mapping['dwg'] = path
    return mapping

def toggle_ui_state(state):
    """Enables or Disables the process button."""
    if btn_process:
        if state == "disabled":
            btn_process.configure(state="disabled", bg=THEME["text"]["muted"])
        else:
            btn_process.configure(state="normal", bg=THEME["primary"][0])

def finalize_card(name, widgets, state, error_msg=None):
    """Updates UI card appearance and click functionality."""
    path = os.path.abspath(os.path.join(STORAGE, name))
    card_frame = widgets["card"]
    
    if state == "success":
        widgets["icon"].configure(text="✅", fg=THEME["success"])
        card_frame.configure(highlightbackground=THEME["success"], highlightthickness=2)
        card_frame.multi_bind(lambda e: os.startfile(path))
    else:
        widgets["icon"].configure(text="❌", fg="#e74c3c")
        card_frame.configure(highlightbackground="#e74c3c", highlightthickness=2)
        card_frame.multi_bind(lambda e, m=error_msg: messagebox.showerror("Request Failed", f"Project: {name}\n\nError: {m}"))

def worker(name):
    """Threaded worker for processing a single project folder."""
    global active_tasks
    pythoncom.CoInitialize()
    try:
        # Update UI to processing state
        root.after(0, lambda: cards[name]['icon'].configure(text="⏳", fg=THEME["refresh"][0]))
        
        files = find_files(name)
        if not files.get('image'): 
            raise Exception("Missing image in folder structure.")
        
        results = proc.run(files)
        
        # Success: Update DB and UI
        io_db({name: {"status": "success", "data": results, "time": time.ctime()}})
        root.after(0, lambda: finalize_card(name, cards[name], "success"))
        
    except Exception as e:
        # Error: Update UI only (Don't save failures to DB)
        err_msg = str(e)
        root.after(0, lambda: finalize_card(name, cards[name], "error", err_msg))
    finally:
        pythoncom.CoUninitialize()
        # Thread Safety: Decrement task counter and check if finished
        with task_lock:
            active_tasks -= 1
            if active_tasks <= 0:
                root.after(0, lambda: toggle_ui_state("normal"))

def start_processing():
    """Triggered by the START button."""
    global active_tasks
    db = io_db()
    
    # Only process folders that aren't already successful
    todo = [n for n in cards if db.get(n, {}).get('status') != 'success']
    
    if not todo:
        return messagebox.showinfo("Done", "All projects are already processed!")
    
    # Lock UI
    toggle_ui_state("disabled")
    active_tasks = len(todo)
    
    # Process with 2 workers to keep AutoCAD stable
    executor = ThreadPoolExecutor(max_workers=2)
    for name in todo:
        executor.submit(worker, name)

def refresh_view():
    """Re-scans the storage folder and resets UI cards."""
    # Safety: Don't refresh if processing is happening
    if active_tasks > 0: return

    for w in content.winfo_children(): 
        w.destroy()
    cards.clear()
    
    db = io_db()
    folders = [f for f in os.listdir(STORAGE) if os.path.isdir(os.path.join(STORAGE, f))]
    
    for i, name in enumerate(folders):
        c_ui, i_ui = create_request_card(content, name, i)
        cards[name] = {"card": c_ui, "icon": i_ui}
        
        if name in db:
            finalize_card(name, cards[name], db[name]['status'], db[name].get('error'))

# --- MAIN UI ---
root = tk.Tk()
root.title("Nitro V2 - AI Property Processor")
root.geometry("1000x750")
root.configure(bg=THEME["bg"])

# Initialize UI components
btn_process = control_frame(root, on_process=start_processing, on_refresh=refresh_view)
_, content = container_frame(root)

# Initial Load
refresh_view()

root.mainloop()