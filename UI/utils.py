def initialize_engine(self):
    # 1. Get Session
    self.auth_data = self.session_handler.get_valid_session()
    
    if self.auth_data:
        # 2. Driver is already prepared in FormAutomation.__init__
        self.root.after(0, lambda: self.status.config(text="Ready", fg="green"))
        self.root.after(0, lambda: self.btn.config(state="normal"))
    else:
        self.root.after(0, lambda: self.status.config(text="Auth Failed", fg="red"))
        messagebox.showerror("Error", "Authentication Failed. Check config or internet.")



    def handle_launch(self):
        req_number = self.entry.get().strip()
        if not req_number: return

        # Disable button during run to prevent double-clicks
        self.btn.config(state="disabled")
        self.status.config(text="Running...", fg="blue")

        # Start automation thread passing the 4 required arguments
        threading.Thread(target=self._run_automation_task, args=(req_number,), daemon=True).start()

    def _run_automation_task(self, req_number):
        try:
            self.automation.run(
                auth_data=self.auth_data,
                request_number=req_number,
                text_data=config.AUTOFILL_DATA,
                file_paths=config.FILE_PATHS_CONFIG
            )
            self.root.after(0, lambda: self.status.config(text="Finished", fg="green"))
        except Exception as e:
            self.root.after(0, lambda: self.status.config(text="Error", fg="red"))
            print(f"Automation Error: {e}")
        finally:
            self.root.after(0, lambda: self.btn.config(state="normal"))

