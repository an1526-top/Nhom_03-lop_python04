"""Đường dẫn dữ liệu bền vững cho bản chạy từ source và bản đóng gói EXE."""
import os
import shutil
import sys
from pathlib import Path


def get_data_dir():
    # EXE one-file giải nén vào thư mục tạm; dữ liệu phải nằm ngoài thư mục đó.
    if getattr(sys, "frozen", False):
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home())
        target = base / "QuanLyHocBong" / "data"
        bundled = Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent)) / "data"

        # Chỉ sao chép dữ liệu mẫu ở lần chạy đầu, không ghi đè dữ liệu đã phát sinh.
        if not target.exists() and bundled.is_dir():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(bundled, target)

        target.mkdir(parents=True, exist_ok=True)
        return target

    # Khi chạy source code, giữ nguyên thư mục data hiện tại của dự án.
    return Path(__file__).resolve().parent.parent / "data"
