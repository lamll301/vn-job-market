import sys
from pathlib import Path

def resource_path(relative: str) -> str:
    if getattr(sys, "frozen", False):
        base = Path(sys._MEIPASS)   # nơi PyInstaller đặt file đi kèm
    else:
        base = Path(__file__).resolve().parents[2]   # thư mục gốc dự án
    return str(base / relative)