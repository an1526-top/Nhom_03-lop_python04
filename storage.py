import json
from pathlib import Path
from .app_paths import get_data_dir

DATA_DIR = get_data_dir()
SCHOLARSHIPS_FILE = DATA_DIR / "scholarships.json"
APPLICATIONS_FILE = DATA_DIR / "applications.json"

def _read(path):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_text("[]", encoding="utf-8")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        raise RuntimeError(f"File dữ liệu {path.name} không hợp lệ. Hãy kiểm tra hoặc khôi phục file.")

def _write(path, data):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=4), encoding="utf-8")
    temp.replace(path)

def load_scholarships():
    return _read(SCHOLARSHIPS_FILE)

def save_scholarships(data):
    _write(SCHOLARSHIPS_FILE, data)

def load_applications():
    return _read(APPLICATIONS_FILE)

def save_applications(data):
    _write(APPLICATIONS_FILE, data)
