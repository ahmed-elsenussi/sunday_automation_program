import tkinter as tk
from tkinter import ttk

THEME = {
    "bg": "#f4f7f6", "card": "#ffffff", "border": "#e1e4e8",
    "primary": ("#2ecc71", "#27ae60"), "refresh": ("#3498db", "#2980b9"),
    "success": "#2ecc71",
    "text": {"dark": "#2c3e50", "muted": "#bdc3c7"},
    "fonts": {
        "btn": ("Segoe UI Bold", 10), 
        "icon": ("Segoe UI", 16, "bold"), 
        "title": ("Segoe UI Semibold", 9), 
        "req": ("Segoe UI", 36)
    }
}

def create_btn(parent, text, colors, font, cmd=None, **kw):
    return tk.Button(parent, text=text, bg=colors[0], activebackground=colors[1], fg="white", 
                     font=font, bd=0, cursor="hand2", command=cmd, **kw)

def control_frame(root, on_process, on_refresh):
    f = tk.Frame(root, bg=THEME["bg"])
    f.pack(fill="x", pady=25)
    g = tk.Frame(f, bg=THEME["bg"])
    g.pack()
    
    # Store the button in a variable
    btn = create_btn(g, "START PROCESSING", THEME["primary"], THEME["fonts"]["btn"], cmd=on_process, padx=20, pady=10)
    btn.pack(side="left", padx=10)
    
    create_btn(g, "↻", THEME["refresh"], THEME["fonts"]["icon"], cmd=on_refresh, width=3).pack(side="left")
    
    return btn 

def create_request_card(parent, name, i):
    card = tk.Frame(parent, bg=THEME["card"], highlightthickness=1, highlightbackground=THEME["border"], padx=10, pady=15, cursor="hand2")
    card.grid(row=i // 5, column=i % 5, padx=12, pady=12, sticky="nsew")
    card.grid_propagate(False)
    card.configure(width=135, height=160)

    icon_lbl = tk.Label(card, text="📄", font=THEME["fonts"]["req"], bg=THEME["card"], fg=THEME["text"]["muted"])
    icon_lbl.pack(expand=True)
    
    name_lbl = tk.Label(card, text=name, font=THEME["fonts"]["title"], fg=THEME["text"]["dark"], bg=THEME["card"], wraplength=110)
    name_lbl.pack(fill="x")

    # --- NEW HELPER FOR CLICKING ---
    def multi_bind_click(command):
        for w in (card, icon_lbl, name_lbl):
            w.bind("<Button-1>", command)
    
    # Attach this helper to the card object so app.py can find it
    card.multi_bind = multi_bind_click

    def toggle(active):
        current_border = card.cget("highlightbackground")
        current_icon = icon_lbl.cget("text")
        if current_border not in (THEME["success"], "#e74c3c") and current_icon != "⏳":
            card.configure(highlightbackground=THEME["refresh"][0] if active else THEME["border"], 
                           highlightthickness=2 if active else 1)
            icon_lbl.configure(fg=THEME["refresh"][0] if active else THEME["text"]["muted"])

    for w in (card, icon_lbl, name_lbl):
        w.bind("<Enter>", lambda _: toggle(True))
        w.bind("<Leave>", lambda _: toggle(False))

    return card, icon_lbl

def container_frame(root):
    c = tk.Frame(root, bg=THEME["bg"])
    c.pack(expand=True, fill="both", padx=40, pady=(0, 40))
    
    canv = tk.Canvas(c, bg=THEME["card"], highlightthickness=0)
    bar = ttk.Scrollbar(c, orient="vertical", command=canv.yview)
    content = tk.Frame(canv, bg=THEME["card"])
    
    def sync(_=None):
        canv.configure(scrollregion=canv.bbox("all"))
        if content.winfo_reqheight() > canv.winfo_height():
            bar.pack(side="right", fill="y")
        else:
            bar.pack_forget()

    win_id = canv.create_window((0, 0), window=content, anchor="nw")
    canv.configure(yscrollcommand=bar.set)
    content.bind("<Configure>", sync)
    canv.bind("<Configure>", lambda e: (canv.itemconfig(win_id, width=e.width), sync()))
    
    canv.pack(side="left", fill="both", expand=True)
    return c, content