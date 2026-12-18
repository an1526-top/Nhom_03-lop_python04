"""Chạy một lần trên máy quản trị viên để cấu hình gửi OTP."""
from getpass import getpass
from src.email_sender import save_credentials


def main():
    print("CAU HINH GMAIL GUI OTP")
    print("Dung Gmail gui thu rieng va mat khau ung dung Google; khong nhap mat khau Gmail thuong.")
    sender = input("Email Gmail gui OTP: ").strip()
    password = getpass("Mat khau ung dung (16 ky tu, an khi nhap): ")
    try:
        save_credentials(sender, password)
    except Exception as exc:
        print("Khong the cau hinh:", str(exc))
        return 1
    print("Da luu cau hinh. Mo main.py va thu chuc nang Quen mat khau.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
