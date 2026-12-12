"""Xac thuc tai khoan sinh vien va tai khoan Admin mac dinh."""
import json, hashlib, secrets, re, hmac, time
from pathlib import Path
from datetime import datetime

DATA_DIR = Path(__file__).resolve().parent.parent / 'data'
USERS_FILE = DATA_DIR / 'users.json'
NOTIFICATIONS_FILE = DATA_DIR / 'notifications.json'
ADMIN_USERNAME = 'Admin'
ADMIN_EMAIL = 'admin@huit.edu.vn'
ADMIN_PASSWORD = 'Admin123'


def _read(path):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_text('[]', encoding='utf-8')
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except json.JSONDecodeError:
        raise RuntimeError(f'File {path.name} không đúng định dạng JSON.')


def _write(path, rows):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding='utf-8')
    tmp.replace(path)


def _hash(password, salt):
    return hashlib.pbkdf2_hmac('sha256', password.encode(), bytes.fromhex(salt), 200_000).hex()


def validate_email(email):
    e = (email or '').strip().lower()
    if not re.match(r"^[\w\.-]+@[\w\.-]+\.\w+$", e):
        raise ValueError('Email không đúng định dạng (ví dụ: sinhvien@huit.edu.vn).')
    return e


def register(username, password, full_name, student_id, email=''):
    """Chi cho phep tao tai khoan sinh vien; Admin dung tai khoan co dinh."""
    username = username.strip().lower()
    if not username or len(username) < 4:
        raise ValueError('Tên đăng nhập phải có ít nhất 4 ký tự.')
    if username == ADMIN_USERNAME.lower():
        raise ValueError('Tên đăng nhập này dành riêng cho tài khoản Admin.')
    if len(password) < 6:
        raise ValueError('Mật khẩu phải có ít nhất 6 ký tự.')
    if not full_name.strip():
        raise ValueError('Vui lòng nhập họ và tên.')
    if not student_id.strip():
        raise ValueError('Vui lòng nhập mã số sinh viên (MSSV).')
    clean_email = validate_email(email)

    users = _read(USERS_FILE)
    if any(u['username'].lower() == username for u in users):
        raise ValueError('Tên đăng nhập đã tồn tại.')
    if any(u.get('student_id', '').lower() == student_id.strip().lower() for u in users):
        raise ValueError('MSSV đã được đăng ký.')
    if any(u.get('email', '').lower() == clean_email for u in users) or clean_email == ADMIN_EMAIL.lower():
        raise ValueError('Email đã được đăng ký.')

    salt = secrets.token_hex(16)
    users.append({
        'username': username,
        'email': clean_email,
        'salt': salt,
        'password_hash': _hash(password, salt),
        'role': 'student',
        'full_name': full_name.strip(),
        'student_id': student_id.strip(),
    })
    _write(USERS_FILE, users)


def login(identifier, password):
    ident = (identifier or '').strip()
    ident_lower = ident.lower()
    if (ident_lower == ADMIN_USERNAME.lower() or ident_lower == ADMIN_EMAIL.lower()) and secrets.compare_digest(password, ADMIN_PASSWORD):
        return {
            'username': ADMIN_USERNAME,
            'email': ADMIN_EMAIL,
            'role': 'admin',
            'full_name': 'Quản trị viên hệ thống',
            'student_id': '',
        }

    for user in _read(USERS_FILE):
        u_name = user.get('username', '').lower()
        u_email = user.get('email', '').lower()
        if (ident_lower == u_name or (ident_lower and ident_lower == u_email)) and secrets.compare_digest(
            user['password_hash'], _hash(password, user['salt'])
        ):
            return user
    return None



def change_password(username, old_password, new_password):
    """Đổi mật khẩu tài khoản sinh viên sau khi xác thực mật khẩu cũ."""
    if len(new_password or "") < 6:
        raise ValueError("Mật khẩu mới phải có ít nhất 6 ký tự.")
    users = _read(USERS_FILE)
    user = next((u for u in users if u.get("username", "").lower() == username.strip().lower()), None)
    if user is None:
        raise ValueError("Không tìm thấy tài khoản.")
    if not secrets.compare_digest(user["password_hash"], _hash(old_password, user["salt"])):
        raise ValueError("Mật khẩu hiện tại không chính xác.")
    new_salt = secrets.token_hex(16)
    user["salt"] = new_salt
    user["password_hash"] = _hash(new_password, new_salt)
    _write(USERS_FILE, users)



# OTP reset password: OTP chỉ tồn tại trong bộ nhớ và tự hết hạn sau 5 phút.
_OTP_SESSIONS = {}
OTP_TTL_SECONDS = 300
OTP_MAX_ATTEMPTS = 5


def send_password_reset_otp(email):
    """Tạo OTP 6 số để demo khôi phục mật khẩu, không cần gửi email."""
    clean_email = validate_email(email)
    users = _read(USERS_FILE)
    user = next((u for u in users if u.get("email", "").lower() == clean_email), None)
    if user is None:
        raise ValueError("Email này chưa được đăng ký tài khoản sinh viên.")
    if user.get("role") == "admin":
        raise ValueError("Tài khoản quản trị cần được cấp lại mật khẩu bởi người quản trị hệ thống.")

    otp = f"{secrets.randbelow(1_000_000):06d}"
    _OTP_SESSIONS[clean_email] = {
        "digest": hashlib.sha256(otp.encode()).hexdigest(),
        "expires_at": time.time() + OTP_TTL_SECONDS,
        "attempts": 0,
        "username": user["username"],
    }
    # Trả OTP cho giao diện để hiển thị trong bản demo.
    return otp


def reset_password_with_otp(email, otp, new_password):
    """Xác minh OTP rồi cập nhật salt/password_hash cho tài khoản."""
    clean_email = validate_email(email)
    if len(new_password or "") < 6:
        raise ValueError("Mật khẩu mới phải có ít nhất 6 ký tự.")
    session = _OTP_SESSIONS.get(clean_email)
    if not session:
        raise ValueError("Bạn chưa yêu cầu mã OTP hoặc mã đã được sử dụng. Hãy gửi mã mới.")
    if time.time() > session["expires_at"]:
        _OTP_SESSIONS.pop(clean_email, None)
        raise ValueError("Mã OTP đã hết hạn. Vui lòng yêu cầu mã mới.")
    session["attempts"] += 1
    supplied_digest = hashlib.sha256((otp or "").strip().encode()).hexdigest()
    if not hmac.compare_digest(session["digest"], supplied_digest):
        if session["attempts"] >= OTP_MAX_ATTEMPTS:
            _OTP_SESSIONS.pop(clean_email, None)
            raise ValueError("Bạn đã nhập sai OTP quá 5 lần. Vui lòng yêu cầu mã mới.")
        raise ValueError(f"Mã OTP không chính xác. Bạn còn {OTP_MAX_ATTEMPTS - session['attempts']} lần thử.")
    users = _read(USERS_FILE)
    user = next((u for u in users if u.get("email", "").lower() == clean_email), None)
    if user is None:
        _OTP_SESSIONS.pop(clean_email, None)
        raise ValueError("Không tìm thấy tài khoản.")
    salt = secrets.token_hex(16)
    user["salt"] = salt
    user["password_hash"] = _hash(new_password, salt)
    _write(USERS_FILE, users)
    _OTP_SESSIONS.pop(clean_email, None)


def add_notification(username, message):
    rows = _read(NOTIFICATIONS_FILE)
    rows.append({
        'username': username.strip().lower(),
        'message': message,
        'created_at': datetime.now().strftime('%d/%m/%Y %H:%M'),
        'read': False,
    })
    _write(NOTIFICATIONS_FILE, rows)


def get_notifications(username):
    return [n for n in _read(NOTIFICATIONS_FILE) if n['username'] == username.strip().lower()]


def mark_notifications_read(username):
    rows = _read(NOTIFICATIONS_FILE)
    changed = False
    for row in rows:
        if row.get("username") == username.strip().lower() and not row.get("read", False):
            row["read"] = True
            changed = True
    if changed:
        _write(NOTIFICATIONS_FILE, rows)
