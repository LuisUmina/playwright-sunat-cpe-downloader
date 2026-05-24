import io
import os
import sys
import threading
import traceback
from datetime import date
from pathlib import Path
from tkinter import filedialog

import customtkinter as ctk
from dotenv import load_dotenv

from src.config import BASE_URL, LOGIN_URL, MAX_HILOS
from src.auth import capture_sunat_auth
from src.downloader import download_all


# ============================================================
# DESIGN / UI THEME (Slate & Indigo Dark Theme)
# ============================================================

PRIMARY_ACCENT = "#6366F1"    # Indigo-500
MEDIUM_ACCENT  = "#4F46E5"    # Indigo-600
LIGHT_ACCENT   = "#818CF8"    # Indigo-400
DEEP_NAVY      = "#0F172A"    # Slate-900 (Main Window BG)
SOFT_NAVY      = "#1E293B"    # Slate-800 (Section BG / Card)
BG_MAIN        = "#0F172A"    # Slate-900
BG_SECTION     = "#1E293B"    # Slate-800
WHITE          = "#F8FAFC"    # Slate-50
TEXT_PRIMARY   = "#F8FAFC"    # Slate-50
TEXT_SECONDARY = "#CBD5E1"    # Slate-300
TEXT_MUTED     = "#64748B"    # Slate-500
SUCCESS        = "#10B981"    # Emerald-500
WARNING        = "#F59E0B"    # Amber-500
ERROR          = "#F43F5E"    # Rose-500
BORDER         = "#334155"    # Slate-700

STATUS_OPTIONS = [
    "01 - Pending",
    "02 - Discrepancy",
    "03 - Corrected",
    "04 - Compliant",
    "05 - Not Validated",
    "06 - Pending Restart",
]

load_dotenv()
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class SunatDownloaderApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("SUNAT CPE Document Downloader")
        self.geometry("1180x780")
        self.minsize(1060, 720)
        self.configure(fg_color=BG_MAIN)

        self.is_running       = False
        self.worker_thread    = None
        self.current_password = ""
        self._total_pages     = 0

        self._build_layout()
        self._load_defaults()
        self._redirect_stdout()

    # ============================================================
    # VISUAL LAYOUT & DESIGN BUILDER
    # ============================================================

    def _build_layout(self):
        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self._build_header()
        self._build_left_panel()
        self._build_main_panel()

    def _build_header(self):
        header = ctk.CTkFrame(self, fg_color=SOFT_NAVY, corner_radius=0)
        header.grid(row=0, column=0, columnspan=2, sticky="ew")
        header.grid_columnconfigure(0, weight=1)

        title_block = ctk.CTkFrame(header, fg_color="transparent")
        title_block.grid(row=0, column=0, sticky="w", padx=26, pady=18)

        ctk.CTkLabel(
            title_block,
            text="SUNAT CPE Document Downloader",
            font=("Segoe UI", 24, "bold"),
            text_color=WHITE,
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(
            title_block,
            text="Automated tool to download XML ZIPs from the Peruvian SUNAT portal",
            font=("Segoe UI", 13),
            text_color=TEXT_SECONDARY,
        ).grid(row=1, column=0, sticky="w", pady=(4, 0))

        badge = ctk.CTkFrame(header, fg_color="#1E1B4B", corner_radius=14)
        badge.grid(row=0, column=1, sticky="e", padx=26, pady=18)

        ctk.CTkLabel(
            badge,
            text="Release",
            font=("Segoe UI", 11, "bold"),
            text_color=LIGHT_ACCENT,
        ).grid(row=0, column=0, padx=12, pady=5)

    def _build_left_panel(self):
        shell = ctk.CTkFrame(self, fg_color=SOFT_NAVY, corner_radius=14)
        shell.grid(row=1, column=0, sticky="nsw", padx=(18, 10), pady=18)
        shell.grid_rowconfigure(0, weight=1)
        shell.grid_columnconfigure(0, weight=1)

        self.inputs_panel = ctk.CTkScrollableFrame(
            shell,
            width=370,
            fg_color=SOFT_NAVY,
            scrollbar_button_color=LIGHT_ACCENT,
            scrollbar_button_hover_color=PRIMARY_ACCENT,
        )
        self.inputs_panel.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)
        self.inputs_panel.grid_columnconfigure(0, weight=1)

        self._build_inputs(self.inputs_panel)

    def _build_main_panel(self):
        main_panel = ctk.CTkFrame(self, fg_color="transparent", corner_radius=0)
        main_panel.grid(row=1, column=1, sticky="nsew", padx=(10, 18), pady=18)
        main_panel.grid_columnconfigure(0, weight=1)
        main_panel.grid_rowconfigure(2, weight=1)

        self._build_status(main_panel)
        self._build_log_console(main_panel)

    def _build_inputs(self, parent):
        ctk.CTkLabel(
            parent,
            text="Execution Parameters",
            font=("Segoe UI", 18, "bold"),
            text_color=TEXT_PRIMARY,
        ).grid(row=0, column=0, sticky="w", padx=14, pady=(12, 2))

        ctk.CTkLabel(
            parent,
            text="Provide credentials and search parameters to run the automation.",
            font=("Segoe UI", 12),
            text_color=TEXT_MUTED,
            wraplength=320,
            justify="left",
        ).grid(row=1, column=0, sticky="w", padx=14, pady=(0, 14))

        self.login_url_entry  = self._add_entry(parent, 2, "SUNAT Login URL")
        self.request_url_entry = self._add_entry(parent, 3, "SUNAT Request URL")
        self.ruc_entry        = self._add_entry(parent, 4, "RUC")
        self.user_entry       = self._add_entry(parent, 5, "SOL User")
        self.password_entry   = self._add_entry(parent, 6, "SOL Password", show="*")
        self.start_date_entry = self._add_entry(parent, 7, "Start Date (YYYY-MM-DD)")
        self.end_date_entry   = self._add_entry(parent, 8, "End Date (YYYY-MM-DD)")
        self.start_page_entry = self._add_entry(parent, 9, "Start Page")
        self.max_threads_entry = self._add_entry(parent, 10, "Max Threads")

        # Document status
        ctk.CTkLabel(
            parent,
            text="Document Status",
            font=("Segoe UI", 12, "bold"),
            text_color=TEXT_SECONDARY,
        ).grid(row=23, column=0, sticky="w", padx=14, pady=(8, 4))

        self.status_combo = ctk.CTkComboBox(
            parent,
            values=STATUS_OPTIONS,
            height=34,
            font=("Segoe UI", 12),
            dropdown_font=("Segoe UI", 12),
            fg_color=BG_MAIN,
            border_color=BORDER,
            button_color=PRIMARY_ACCENT,
            button_hover_color=MEDIUM_ACCENT,
            text_color=TEXT_PRIMARY,
            state="readonly",
        )
        self.status_combo.grid(row=24, column=0, sticky="ew", padx=14, pady=(0, 6))

        # Output Folder
        ctk.CTkLabel(
            parent,
            text="Output Folder",
            font=("Segoe UI", 12, "bold"),
            text_color=TEXT_SECONDARY,
        ).grid(row=25, column=0, sticky="w", padx=14, pady=(8, 4))

        output_row = ctk.CTkFrame(parent, fg_color="transparent")
        output_row.grid(row=26, column=0, sticky="ew", padx=14, pady=(0, 10))
        output_row.grid_columnconfigure(0, weight=1)

        self.output_dir_entry = ctk.CTkEntry(
            output_row,
            font=("Segoe UI", 12),
            fg_color=BG_MAIN,
            border_color=BORDER,
            text_color=TEXT_PRIMARY,
        )
        self.output_dir_entry.grid(row=0, column=0, sticky="ew", padx=(0, 8))

        ctk.CTkButton(
            output_row,
            text="Browse",
            width=82,
            fg_color=BG_MAIN,
            hover_color=BORDER,
            font=("Segoe UI", 12, "bold"),
            command=self._select_output_dir,
        ).grid(row=0, column=1, sticky="e")

        self.run_button = ctk.CTkButton(
            parent,
            text="RUN AUTOMATION",
            height=44,
            fg_color=PRIMARY_ACCENT,
            hover_color=MEDIUM_ACCENT,
            font=("Segoe UI", 13, "bold"),
            command=self._start_process,
        )
        self.run_button.grid(row=27, column=0, sticky="ew", padx=14, pady=(12, 8))

        self._build_about_card(parent, 28)

    def _build_about_card(self, parent, row):
        about = ctk.CTkFrame(parent, fg_color="#1E1B4B", corner_radius=12)
        about.grid(row=row, column=0, sticky="ew", padx=14, pady=(4, 18))
        about.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            about,
            text="Open Source Tool",
            font=("Segoe UI", 13, "bold"),
            text_color=PRIMARY_ACCENT,
        ).grid(row=0, column=0, sticky="w", padx=14, pady=(12, 2))

        ctk.CTkLabel(
            about,
            text="Developed by Luis Umiña\nGitHub: github.com/luisumina",
            font=("Segoe UI", 12),
            text_color=TEXT_SECONDARY,
            justify="left",
        ).grid(row=1, column=0, sticky="w", padx=14, pady=(0, 12))

    def _build_status(self, parent):
        status_card = ctk.CTkFrame(parent, fg_color=SOFT_NAVY, corner_radius=14)
        status_card.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        status_card.grid_columnconfigure(0, weight=1)

        accent = ctk.CTkFrame(status_card, fg_color=PRIMARY_ACCENT, width=8, corner_radius=6)
        accent.grid(row=0, column=0, rowspan=5, sticky="nsw", padx=(16, 0), pady=18)

        ctk.CTkLabel(
            status_card,
            text="Execution Status",
            font=("Segoe UI", 18, "bold"),
            text_color=TEXT_PRIMARY,
        ).grid(row=0, column=0, sticky="w", padx=(36, 22), pady=(20, 4))

        self.status_label = ctk.CTkLabel(
            status_card,
            text="Ready to start",
            font=("Segoe UI", 14),
            text_color=TEXT_SECONDARY,
        )
        self.status_label.grid(row=1, column=0, sticky="w", padx=(36, 22), pady=(0, 12))

        self.progress_bar = ctk.CTkProgressBar(status_card, progress_color=PRIMARY_ACCENT)
        self.progress_bar.grid(row=2, column=0, sticky="ew", padx=(36, 22), pady=(0, 16))
        self.progress_bar.set(0)

        metrics = ctk.CTkFrame(status_card, fg_color=BG_MAIN, corner_radius=12)
        metrics.grid(row=3, column=0, sticky="ew", padx=(36, 22), pady=(0, 18))
        metrics.grid_columnconfigure((0, 1, 2, 3), weight=1)

        self.total_value     = self._metric(metrics, 0, "Total Pages", "0")
        self.processed_value = self._metric(metrics, 1, "Processed",  "0")
        self.success_value   = self._metric(metrics, 2, "Success",   "0", SUCCESS)
        self.error_value     = self._metric(metrics, 3, "Errors",     "0", ERROR)

        instruction_card = ctk.CTkFrame(parent, fg_color="#1E1B4B", corner_radius=14)
        instruction_card.grid(row=1, column=0, sticky="ew", pady=(0, 14))
        instruction_card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            instruction_card,
            text="How to Use",
            font=("Segoe UI", 15, "bold"),
            text_color=PRIMARY_ACCENT,
        ).grid(row=0, column=0, sticky="w", padx=18, pady=(14, 4))

        ctk.CTkLabel(
            instruction_card,
            text=(
                "1. Input your SUNAT RUC, SOL User, and SOL Password.\n"
                "2. Select the date range, status, and output folder.\n"
                "3. Click 'RUN AUTOMATION' to start the process.\n"
                "4. The browser runs briefly to capture the session."
            ),
            justify="left",
            font=("Segoe UI", 13),
            text_color=TEXT_SECONDARY,
        ).grid(row=1, column=0, sticky="nw", padx=18, pady=(0, 14))

    def _build_log_console(self, parent):
        log_frame = ctk.CTkFrame(parent, fg_color=SOFT_NAVY, corner_radius=14)
        log_frame.grid(row=2, column=0, sticky="nsew")
        log_frame.grid_columnconfigure(0, weight=1)
        log_frame.grid_columnconfigure(1, weight=0)
        log_frame.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(
            log_frame,
            text="Execution Console",
            font=("Segoe UI", 16, "bold"),
            text_color=WHITE,
        ).grid(row=0, column=0, sticky="w", padx=18, pady=(16, 8))

        ctk.CTkButton(
            log_frame,
            text="Clear",
            width=76,
            height=26,
            fg_color="#334155",
            hover_color=PRIMARY_ACCENT,
            text_color=WHITE,
            font=("Segoe UI", 11, "bold"),
            corner_radius=8,
            command=self._clear_logs,
        ).grid(row=0, column=1, sticky="e", padx=18, pady=(16, 8))

        self.log_box = ctk.CTkTextbox(
            log_frame,
            font=("Consolas", 11),
            fg_color=BG_MAIN,
            text_color="#F8FAFC",
            corner_radius=10,
        )
        self.log_box.grid(row=1, column=0, columnspan=2, sticky="nsew", padx=18, pady=(0, 18))
        self.log_box.configure(state="disabled")

    # ============================================================
    # VISUAL HELPERS
    # ============================================================

    def _add_entry(self, parent, row, label, show=None):
        ctk.CTkLabel(
            parent,
            text=label,
            font=("Segoe UI", 12, "bold"),
            text_color=TEXT_SECONDARY,
        ).grid(row=row * 2 - 1, column=0, sticky="w", padx=14, pady=(6, 4))

        entry = ctk.CTkEntry(
            parent,
            height=34,
            show=show,
            font=("Segoe UI", 12),
            fg_color=BG_MAIN,
            border_color=BORDER,
            text_color=TEXT_PRIMARY,
        )
        entry.grid(row=row * 2, column=0, sticky="ew", padx=14, pady=(0, 4))
        return entry

    def _metric(self, parent, column, label, value, color=TEXT_PRIMARY):
        ctk.CTkLabel(
            parent,
            text=label,
            font=("Segoe UI", 12),
            text_color=TEXT_MUTED,
        ).grid(row=0, column=column, pady=(12, 0))

        value_label = ctk.CTkLabel(
            parent,
            text=value,
            font=("Segoe UI", 22, "bold"),
            text_color=color,
        )
        value_label.grid(row=1, column=column, pady=(0, 12))
        return value_label

    def _load_defaults(self):
        """Pre-loads non-sensitive fields from the .env file."""
        today = date.today().strftime("%Y-%m-%d")
        defaults = {
            self.login_url_entry:  os.getenv("SUNAT_LOGIN_URL", LOGIN_URL),
            self.request_url_entry: os.getenv("SUNAT_BASE_URL", BASE_URL),
            self.start_date_entry: os.getenv("SUNAT_START_DATE", today),
            self.end_date_entry:   os.getenv("SUNAT_END_DATE", today),
            self.output_dir_entry: os.getenv("SUNAT_OUTPUT_DIR", "downloads_sunat"),
            self.start_page_entry: os.getenv("SUNAT_START_PAGE", "1"),
            self.max_threads_entry: os.getenv("SUNAT_MAX_HILOS", str(MAX_HILOS)),
        }
        for entry, value in defaults.items():
            entry.insert(0, value)

        # Pre-select status from .env
        env_status = os.getenv("SUNAT_STATUS", "04")
        matching = next(
            (opt for opt in STATUS_OPTIONS if opt.startswith(f"{env_status} ")),
            STATUS_OPTIONS[3],  # Default: Compliant
        )
        self.status_combo.set(matching)

    def _redirect_stdout(self):
        """
        Redirects sys.stdout so all print() calls (including backend threads)
        automatically appear in the UI log console. Terminal output is preserved.
        """
        original_stdout = sys.__stdout__
        app_ref = self

        class _Redirector(io.TextIOBase):
            def write(self, text):
                if text and text.strip():
                    # Always write to the original terminal as well
                    if original_stdout:
                        original_stdout.write(text)
                    # Schedule UI update safely from any thread
                    app_ref.after(0, lambda t=text.rstrip(): app_ref._append_to_console(t))
                return len(text)

            def flush(self):
                if original_stdout:
                    original_stdout.flush()

        sys.stdout = _Redirector()

    def _append_to_console(self, text: str):
        """Appends a line of text to the log console (must run on main thread)."""
        self.log_box.configure(state="normal")
        self.log_box.insert("end", f"{text}\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    def _select_output_dir(self):
        selected = filedialog.askdirectory(title="Select Output Folder")
        if selected:
            self.output_dir_entry.delete(0, "end")
            self.output_dir_entry.insert(0, selected)

    def _reset_metrics(self):
        for lbl in (self.total_value, self.processed_value, self.success_value, self.error_value):
            lbl.configure(text="0")

    def _set_metric(self, label, value):
        self.after(0, lambda: label.configure(text=str(value)))

    def _set_progress(self, value: float):
        self.after(0, lambda: self.progress_bar.set(value))

    def _ui_status(self, message: str, color: str):
        self.after(0, lambda: self.status_label.configure(text=message, text_color=color))

    def _clear_logs(self):
        self.log_box.configure(state="normal")
        self.log_box.delete("1.0", "end")
        self.log_box.configure(state="disabled")

    # ============================================================
    # BOT ORCHESTRATION & LOGIC
    # ============================================================

    def _start_process(self):
        if self.is_running:
            return

        config = self._get_config()
        error = self._validate_config(config)
        if error:
            self._append_to_console(f"[ERROR] {error}")
            self._ui_status("Validation Error", ERROR)
            return

        self.is_running = True
        self.current_password = config["password"]
        self.run_button.configure(state="disabled", text="PROCESSING...")
        self.progress_bar.set(0)
        self._reset_metrics()
        self._append_to_console("[INFO] Initializing SUNAT download process...")

        self.worker_thread = threading.Thread(
            target=self._run_process, args=(config,), daemon=True
        )
        self.worker_thread.start()

    def _get_config(self) -> dict:
        return {
            "ruc":        self.ruc_entry.get().strip(),
            "user":       self.user_entry.get().strip(),
            "password":   self.password_entry.get(),
            "login_url":  self.login_url_entry.get().strip() or LOGIN_URL,
            "request_url": self.request_url_entry.get().strip() or BASE_URL,
            "start_date": self.start_date_entry.get().strip(),
            "end_date":   self.end_date_entry.get().strip(),
            "status":     self._get_status_code(),
            "output_dir": self.output_dir_entry.get().strip() or "downloads_sunat",
            "start_page": self.start_page_entry.get().strip() or "1",
            "max_threads": self.max_threads_entry.get().strip() or str(MAX_HILOS),
        }

    def _get_status_code(self) -> str:
        """Extracts the numeric code from the combo selection (e.g. '04 - Compliant' → '04')."""
        selected = self.status_combo.get().strip()
        return selected.split(" - ", 1)[0].strip()

    def _validate_config(self, config: dict) -> str:
        required = {
            "ruc":        "RUC",
            "user":       "SOL User",
            "password":   "SOL Password",
            "start_date": "Start Date",
            "end_date":   "End Date",
            "output_dir": "Output Folder",
        }
        missing = [label for key, label in required.items() if not config[key]]
        if missing:
            return "Required fields incomplete: " + ", ".join(missing)
        try:
            if int(config["start_page"]) < 1:
                return "Start page must be an integer greater than or equal to 1"
        except ValueError:
            return "Start page must be an integer greater than or equal to 1"
        try:
            if int(config["max_threads"]) < 1:
                return "Max threads must be an integer greater than or equal to 1"
        except ValueError:
            return "Max threads must be an integer greater than or equal to 1"
        return ""

    def _run_process(self, config: dict):
        """Runs inside a background daemon thread to avoid blocking the UI."""
        try:
            # Step 1: Authentication
            self._ui_status("Authenticating with SUNAT...", TEXT_SECONDARY)
            auth_data = capture_sunat_auth(
                config["ruc"],
                config["user"],
                config["password"],
                login_url=config["login_url"],
            )
            self._append_to_console("[OK] SUNAT authentication completed successfully")

            # Step 2: Orchestrate downloads
            self._ui_status("Downloading CPE receipts...", TEXT_SECONDARY)

            Path(config["output_dir"]).mkdir(parents=True, exist_ok=True)

            def on_page_complete(done: int, total: int):
                self._set_metric(self.total_value, total)
                self._set_metric(self.processed_value, done)
                self._set_progress(done / total if total else 1)
                self._ui_status(
                    f"Page {done} of {total} processed...", TEXT_SECONDARY
                )

            download_all(
                auth_data=auth_data,
                start_date=config["start_date"],
                end_date=config["end_date"],
                status_code=config["status"],
                download_dir=config["output_dir"],
                start_page=int(config["start_page"]),
                on_page_complete=on_page_complete,
                base_url=config["request_url"],
                max_threads=int(config["max_threads"]),
            )

            self._ui_status("Process completed successfully", SUCCESS)
            self._append_to_console("[OK] Download process completed. Check the output directory.")

        except Exception as error:
            self._append_to_console(f"[ERROR] {error}")
            self._append_to_console(traceback.format_exc(limit=2).strip())
            self._ui_status("Process failed", ERROR)

        finally:
            self.after(0, self._finish_process)

    def _finish_process(self):
        self.is_running = False
        self.run_button.configure(state="normal", text="RUN AUTOMATION")


if __name__ == "__main__":
    app = SunatDownloaderApp()
    app.mainloop()
