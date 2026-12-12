from .models import GROUPS
from .services import ScholarshipService, BusinessError

def line():
    print("-" * 85)

def ask_float(prompt):
    return float(input(prompt).strip().replace(",", "."))

def ask_int(prompt):
    return int(input(prompt).strip())

def show_scholarships(items):
    line()
    if not items:
        print("Chưa có học bổng.")
    for s in items:
        print(f"{s.code} | {s.name} | {s.group} | {s.fund:,.0f}đ | GPA >= {s.min_gpa:.2f} | ĐRL >= {s.min_training_score} "
              f"| Suất: {s.awarded_slots}/{s.total_slots} (còn {s.available_slots}) "
              f"| Hạn: {s.deadline} | {'Mở' if s.is_open else 'Đóng'}")
    line()

def show_applications(items):
    line()
    if not items:
        print("Không có hồ sơ phù hợp.")
    for a in items:
        print(f"{a.application_id} | {a.student_id} | {a.student_name} | "
              f"GPA {a.gpa:.2f} | ĐRL {a.training_score} | HB {a.scholarship_code} | {a.status} | {a.submitted_at}")
    line()

def choose_group(optional=False):
    groups = list(GROUPS)
    for i, group in enumerate(groups, 1):
        print(f"{i}. {group}")
    raw = input("Chọn nhóm học bổng (1-4): ").strip()
    if not raw and optional:
        return None
    if raw not in ("1", "2", "3", "4"):
        raise ValueError("Nhóm học bổng không hợp lệ.")
    return groups[int(raw)-1]


def admin_menu(svc):
    while True:
        print("\n--- QUẢN TRỊ HỌC BỔNG ---")
        print("1. Thêm học bổng\n2. Xem danh sách\n3. Cập nhật học bổng\n4. Đóng/Mở học bổng\n0. Quay lại")
        choice = input("Chọn: ").strip()
        try:
            if choice == "1":
                code = input("Mã học bổng: ").strip()
                name = input("Tên học bổng: ").strip()
                fund = ask_float("Giá trị (VNĐ): ")
                gpa = ask_float("GPA tối thiểu (0-4): ")
                drl = ask_int("Điểm rèn luyện tối thiểu (0-100): ")
                slots = ask_int("Tổng số suất: ")
                deadline = input("Hạn nộp (YYYY-MM-DD): ").strip()
                group = choose_group()
                svc.add_scholarship(code, name, fund, gpa, slots, deadline, min_training_score=drl, group=group)
                print("Đã thêm học bổng.")
            elif choice == "2":
                show_scholarships(svc.list_scholarships())
            elif choice == "3":
                code = input("Mã học bổng cần sửa: ").strip()
                print("Nhấn Enter để giữ nguyên từng thông tin.")
                name = input("Tên mới: ").strip() or None
                raw = input("Giá trị mới: ").strip()
                fund = float(raw.replace(",", ".")) if raw else None
                raw = input("GPA tối thiểu mới: ").strip()
                gpa = float(raw.replace(",", ".")) if raw else None
                raw = input("Điểm rèn luyện tối thiểu mới: ").strip()
                drl = int(raw) if raw else None
                raw = input("Tổng số suất mới: ").strip()
                slots = int(raw) if raw else None
                deadline = input("Hạn nộp mới (YYYY-MM-DD): ").strip() or None
                group = choose_group(optional=True)
                svc.update_scholarship(code, name, fund, gpa, slots, deadline, min_training_score=drl, group=group)
                print("Đã cập nhật.")
            elif choice == "4":
                s = svc.toggle_scholarship(input("Mã học bổng: ").strip())
                print("Trạng thái hiện tại:", "Đang mở" if s.is_open else "Đang đóng")
            elif choice == "0":
                return
            else:
                print("Lựa chọn không hợp lệ.")
        except (BusinessError, ValueError) as e:
            print("Lỗi:", e)

def student_menu(svc):
    student_id = input("Nhập MSSV: ").strip()
    if not student_id:
        print("MSSV không được để trống.")
        return
    while True:
        print(f"\n--- SINH VIÊN ({student_id}) ---")
        print("1. Xem học bổng đủ điều kiện\n2. Nộp hồ sơ\n3. Tra cứu hồ sơ\n4. Hủy hồ sơ chờ duyệt\n0. Quay lại")
        choice = input("Chọn: ").strip()
        try:
            if choice == "1":
                gpa = ask_float("Nhập GPA hiện tại (0-4): ")
                drl = ask_int("Nhập điểm rèn luyện (0-100): ")
                show_scholarships(svc.eligible_scholarships(gpa, drl))
            elif choice == "2":
                name = input("Họ tên: ").strip()
                gpa = ask_float("GPA: ")
                drl = ask_int("Điểm rèn luyện: ")
                show_scholarships(svc.eligible_scholarships(gpa, drl))
                code = input("Nhập mã học bổng muốn nộp: ").strip()
                evidence = input("Đường dẫn tệp minh chứng (bắt buộc): ").strip().strip('"')
                app = svc.submit_application(student_id, name, gpa, code, drl, evidence_path=evidence)
                print("Nộp hồ sơ thành công. Mã hồ sơ:", app.application_id)
            elif choice == "3":
                show_applications(svc.student_applications(student_id))
            elif choice == "4":
                app_id = input("Nhập mã hồ sơ cần hủy: ").strip()
                svc.cancel_application(app_id, student_id)
                print("Đã hủy hồ sơ.")
            elif choice == "0":
                return
            else:
                print("Lựa chọn không hợp lệ.")
        except (BusinessError, ValueError) as e:
            print("Lỗi:", e)
