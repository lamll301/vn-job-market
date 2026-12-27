import sys
from pathlib import Path

import customtkinter as ctk
from dotenv import load_dotenv

def env_path() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent / ".env"
    return Path(__file__).resolve().parent.parent / ".env"

load_dotenv(env_path())

# import sau khi đã nạp .env
from ui.main_window import MainWindow
from database.repository import JobRepository

def set_app_id() -> None:
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("lam.jobcrawler")

def run_ui() -> None:
    set_app_id()
    ctk.set_appearance_mode("light")
    ctk.set_default_color_theme("blue")

    root = ctk.CTk()
    MainWindow(root, repository=JobRepository())
    root.mainloop()

if __name__ == "__main__":
    run_ui()