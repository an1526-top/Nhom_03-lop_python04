import tkinter as tk
import base64
import os
import re
import sys
import subprocess
import threading
import queue
from pathlib import Path
from datetime import date
from .models import GROUPS
from . import storage
from tkinter import ttk, messagebox, filedialog
from datetime import datetime
from .services import ScholarshipService, BusinessError
from . import auth
from . import certificates

BG = "#f1f5f9"
SURFACE = "#ffffff"
SURFACE_ALT = "#f8fafc"
NAVY = "#0f294a"
BLUE = "#1d63b8"
BLUE_HOVER = "#154a8a"
BLUE_SOFT = "#e0ecfa"
BORDER = "#cbd5e1"
BORDER_LIGHT = "#e2e8f0"
TEXT_MAIN = "#0f172a"
TEXT_BODY = "#334155"
TEXT_MUTED = "#64748b"
SUCCESS_BG = "#dcfce7"
SUCCESS_FG = "#15803d"
WARN_BG = "#fef3c7"
WARN_FG = "#b45309"
DANGER_BG = "#fee2e2"
DANGER_FG = "#b91c1c"

def fmt_date_vn(iso_str):
    try:
        return datetime.strptime(iso_str, "%Y-%m-%d").strftime("%d/%m/%Y")
    except ValueError:
        return iso_str


def fmt_vnd(amount):
    try:
        return f"{float(amount):,.0f} VNĐ".replace(",", ".")
    except (TypeError, ValueError):
        return f"{amount} VNĐ"


class ScholarshipApp:
    def __init__(self, root):
        self.root = root
        self.root.title("HỆ THỐNG QUẢN LÝ HỌC BỔNG")
        self.root.geometry("1320x820")
        self.root.minsize(1000, 580)
        for event in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.root.bind(event, self.scroll_page_wheel, add="+")
        self.root.configure(bg=BG)

        self.svc = ScholarshipService()
        self.user = None
        self._wheel_bound = False

        self.setup_styles()
        self.show_welcome()

    def setup_styles(self):
        s = ttk.Style()
        try:
            s.theme_use("clam")
        except tk.TclError:
            pass

        s.configure("TFrame", background=BG)
        s.configure("TLabel", background=BG, foreground=TEXT_BODY, font=("Segoe UI", 10))
        s.configure("Title.TLabel", background=BG, foreground=NAVY, font=("Segoe UI", 20, "bold"))
        s.configure("Sub.TLabel", background=BG, foreground=TEXT_MUTED, font=("Segoe UI", 10))

        s.configure(
            "TButton",
            font=("Segoe UI", 10),
            padding=(12, 7),
            background=SURFACE,
            foreground=TEXT_MAIN,
            borderwidth=1,
        )
        s.map(
            "TButton",
            background=[("active", "#e2e8f0"), ("pressed", "#cbd5e1")],
            foreground=[("active", NAVY)],
        )

        s.configure(
            "Primary.TButton",
            background=BLUE,
            foreground="#ffffff",
            font=("Segoe UI", 10, "bold"),
            padding=(14, 8),
            borderwidth=0,
        )
        s.map(
            "Primary.TButton",
            background=[("active", BLUE_HOVER), ("pressed", NAVY)],
            foreground=[("active", "#ffffff")],
        )

        s.configure(
            "Success.TButton",
            background="#15803d",
            foreground="#ffffff",
            font=("Segoe UI", 10, "bold"),
            padding=(12, 7),
            borderwidth=0,
        )
        s.map(
            "Success.TButton",
            background=[("active", "#166534"), ("pressed", "#14532d")],
            foreground=[("active", "#ffffff")],
        )

        s.configure(
            "Danger.TButton",
            background="#dc2626",
            foreground="#ffffff",
            font=("Segoe UI", 10, "bold"),
            padding=(12, 7),
            borderwidth=0,
        )
        s.map(
            "Danger.TButton",
            background=[("active", "#b91c1c"), ("pressed", "#991b1b")],
            foreground=[("active", "#ffffff")],
        )

        s.configure("TEntry", padding=(8, 6), font=("Segoe UI", 10), fieldbackground=SURFACE)

        s.configure(
            "Treeview",
            rowheight=34,
            font=("Segoe UI", 9),
            background=SURFACE,
            fieldbackground=SURFACE,
            foreground=TEXT_MAIN,
            borderwidth=0,
        )
        s.configure(
            "Treeview.Heading",
            font=("Segoe UI", 9, "bold"),
            background="#e2e8f0",
            foreground=NAVY,
            padding=(6, 8),
            relief="flat",
        )
        s.map(
            "Treeview",
            background=[("selected", BLUE_SOFT)],
            foreground=[("selected", NAVY)],
        )
        s.map(
            "Treeview.Heading",
            background=[("active", "#cbd5e1")],
        )

        s.configure("TNotebook", background=BG, borderwidth=0, tabmargins=[6, 8, 6, 0])
        s.configure(
            "TNotebook.Tab",
            padding=(16, 9),
            font=("Segoe UI", 10, "bold"),
            background="#dbe4ef",
            foreground=TEXT_BODY,
        )
        s.map(
            "TNotebook.Tab",
            padding=[("selected", (20, 12))],
            font=[("selected", ("Segoe UI", 10, "bold"))],
            background=[("selected", SURFACE), ("active", "#edf2f7")],
            foreground=[("selected", NAVY)],
            expand=[("selected", [2, 4, 2, 0])],
        )

    def _unbind_wheel(self):
        if self._wheel_bound:
            try:
                self.root.unbind_all("<MouseWheel>")
            except tk.TclError:
                pass
            self._wheel_bound = False

    def scroll_page(self, parent):
        wrap = tk.Frame(parent, bg=BG)
        wrap.pack(fill="both", expand=True)
        canvas = tk.Canvas(wrap, bg=BG, highlightthickness=0, width=1, height=1)
        bar = ttk.Scrollbar(wrap, orient="vertical", command=canvas.yview)
        bar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        canvas.configure(yscrollcommand=bar.set)
        body = tk.Frame(canvas, bg=BG)
        body._page_canvas = canvas
        canvas._page_canvas = canvas
        window = canvas.create_window(0, 0, window=body, anchor="nw")
        body.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure(window, width=e.width))
        return body

    def scroll_page_wheel(self, event):
        widget = event.widget
        while widget is not None:
            canvas = getattr(widget, "_page_canvas", None)
            if canvas is not None:
                delta = getattr(event, "delta", 0)
                direction = -1 if getattr(event, "num", None) == 4 or delta > 0 else 1
                canvas.yview_scroll(direction * max(1, abs(delta)//120), "units")
                return "break"
            widget = getattr(widget, "master", None)

    def clear(self):
        self._unbind_wheel()
        for w in self.root.winfo_children():
            w.destroy()

    def banner(self, subtitle=""):
        h = tk.Frame(self.root, bg=NAVY, height=84)
        h.pack(fill="x")
        h.pack_propagate(False)

        accent = tk.Frame(h, bg="#38bdf8", width=6)
        accent.pack(side="left", fill="y")

        text_wrap = tk.Frame(h, bg=NAVY)
        text_wrap.pack(side="left", fill="both", expand=True, padx=22, pady=12)

        tk.Label(
            text_wrap,
            text="HỆ THỐNG QUẢN LÝ HỌC BỔNG",
            bg=NAVY,
            fg="#ffffff",
            font=("Segoe UI", 18, "bold"),
        ).pack(anchor="w")

        tk.Label(
            text_wrap,
            text=subtitle,
            bg=NAVY,
            fg="#cbd5e1",
            font=("Segoe UI", 10),
        ).pack(anchor="w", pady=(2, 0))

    def _make_kpi_card(self, parent, title, value_text, sub_text, accent_color=BLUE):
        outer = tk.Frame(parent, bg=BORDER_LIGHT, padx=1, pady=1)
        card = tk.Frame(outer, bg=SURFACE, padx=16, pady=14)
        card.pack(fill="both", expand=True)

        top_bar = tk.Frame(card, bg=SURFACE)
        top_bar.pack(fill="x")

        tk.Label(
            top_bar,
            text=title.upper(),
            bg=SURFACE,
            fg=TEXT_MUTED,
            font=("Segoe UI", 8, "bold"),
        ).pack(side="left")

        tk.Label(top_bar, text=next((icon for key, icon in [("Tổng học bổng", "★"), ("Tổng hồ sơ", "▤"), ("Trạng thái xét duyệt", "✓"), ("Kinh phí đã cấp", "₫")] if title == key), "●"), bg=SURFACE, fg=accent_color, font=("Segoe UI", 9)).pack(side="right")

        val_lbl = tk.Label(
            card,
            text=value_text,
            bg=SURFACE,
            fg=NAVY,
            font=("Segoe UI", 17, "bold"),
            justify="left",
        )
        val_lbl.pack(anchor="w", pady=(6, 3))

        sub_lbl = tk.Label(
            card,
            text=sub_text,
            bg=SURFACE,
            fg=TEXT_MUTED,
            font=("Segoe UI", 9),
            justify="left",
            wraplength=260,
        )
        sub_lbl.pack(anchor="w")

        return outer, val_lbl, sub_lbl

    def show_welcome(self):
        self.clear()
        self.banner("CỔNG THÔNG TIN HỌC BỔNG  •  STUDENT & ADMIN PORTAL")

        outer = tk.Frame(self.root, bg=BG)
        outer.pack(expand=True, fill="both", padx=30, pady=24)

        border_box = tk.Frame(outer, bg=BORDER, padx=1, pady=1)
        border_box.place(relx=0.5, rely=0.48, anchor="center", width=580, height=350)

        card = tk.Frame(border_box, bg=SURFACE, padx=36, pady=26)
        card.pack(fill="both", expand=True)

        tk.Label(
            card,
            text="🎓",
            bg=BLUE_SOFT,
            fg=BLUE,
            font=("Segoe UI Emoji", 28),
            padx=14,
            pady=6,
        ).pack(pady=(2, 10))

        tk.Label(
            card,
            text="Chào mừng đến với hệ thống",
            bg=SURFACE,
            fg=NAVY,
            font=("Segoe UI", 20, "bold"),
        ).pack()

        tk.Label(
            card,
            text="Quản lý học bổng minh bạch, thuận tiện và tập trung",
            bg=SURFACE,
            fg=TEXT_MUTED,
            font=("Segoe UI", 10),
        ).pack(pady=(4, 20))

        ttk.Button(
            card,
            text="ĐĂNG NHẬP HỆ THỐNG",
            style="Primary.TButton",
            command=self.show_login,
        ).pack(fill="x", padx=28, ipady=4, pady=(0, 10))

        ttk.Button(
            card,
            text="ĐĂNG KÝ TÀI KHOẢN SINH VIÊN",
            command=self.show_register,
        ).pack(fill="x", padx=28, ipady=3)


    def auth_form(self, title, fields, submit):
        self.clear()
        self.banner("ĐĂNG NHẬP AN TOÀN VÀO HỆ THỐNG")

        outer = tk.Frame(self.root, bg=BG)
        outer.pack(expand=True, fill="both", padx=25, pady=24)

        border_box = tk.Frame(outer, bg=BORDER, padx=1, pady=1)
        border_box.place(relx=0.5, rely=0.47, anchor="center", width=520, height=440)

        box = tk.Frame(border_box, bg=SURFACE, padx=36, pady=24)
        box.pack(fill="both", expand=True)

        tk.Label(box, text=title, bg=SURFACE, fg=NAVY, font=("Segoe UI", 20, "bold")).pack()
        tk.Label(
            box,
            text="Nhập thông tin tài khoản để tiếp tục",
            bg=SURFACE,
            fg=TEXT_MUTED,
            font=("Segoe UI", 10),
        ).pack(pady=(4, 16))

        vars_map = {}
        form = tk.Frame(box, bg=SURFACE)
        form.pack(fill="x")

        for idx, (key, label, secret) in enumerate(fields):
            tk.Label(form, text=label, bg=SURFACE, fg=TEXT_MAIN, font=("Segoe UI", 9, "bold")).pack(
                anchor="w", pady=(6 if idx else 0, 3)
            )
            v = tk.StringVar()
            entry = ttk.Entry(form, textvariable=v, show="•" if secret else "")
            entry.pack(fill="x")
            if idx == len(fields) - 1:
                entry.bind("<Return>", lambda _e, vm=vars_map: submit(vm))
            vars_map[key] = v

        ttk.Button(
            box,
            text="ĐĂNG NHẬP",
            style="Primary.TButton",
            command=lambda: submit(vars_map),
        ).pack(fill="x", pady=(20, 8), ipady=3)

        if title == "ĐĂNG NHẬP":
            ttk.Button(
                box, text="Quên mật khẩu?", command=self.show_forgot_password
            ).pack(pady=(0, 6))

        ttk.Button(box, text="Quay lại", command=self.show_welcome).pack()

    def show_forgot_password(self):
        self.clear()
        self.banner("KHÔI PHỤC MẬT KHẨU BẰNG MÃ OTP")
        outer = tk.Frame(self.root, bg=BG)
        outer.pack(expand=True, fill="both", padx=25, pady=24)
        border_box = tk.Frame(outer, bg=BORDER, padx=1, pady=1)
        border_box.place(relx=0.5, rely=0.46, anchor="center", width=560, height=540)
        box = tk.Frame(border_box, bg=SURFACE, padx=36, pady=26)
        box.pack(fill="both", expand=True)
        # Dat nut quay lai o dau man hinh de nguoi dung de nhin thay.
        ttk.Button(box, text="← Quay lại đăng nhập",
                   command=self.show_login).pack(anchor="w", pady=(0, 10))
        tk.Label(box, text="QUÊN MẬT KHẨU", bg=SURFACE, fg=NAVY,
                 font=("Segoe UI", 20, "bold")).pack()
        tk.Label(box, text="Nhập email đã đăng ký để nhận mã OTP 6 chữ số qua email. Mã có hiệu lực trong 5 phút.",
                 bg=SURFACE, fg=TEXT_MUTED, font=("Segoe UI", 10),
                 wraplength=430).pack(pady=(6, 18))
        form = tk.Frame(box, bg=SURFACE)
        form.pack(fill="x")
        self.reset_email_var = tk.StringVar()
        self.reset_otp_var = tk.StringVar()
        self.reset_new_password_var = tk.StringVar()
        self.reset_confirm_var = tk.StringVar()

        def add_field(label, variable, secret=False):
            tk.Label(form, text=label, bg=SURFACE, fg=TEXT_MAIN,
                     font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(8, 3))
            ttk.Entry(form, textvariable=variable, show="•" if secret else "").pack(fill="x")

        add_field("Email đã đăng ký", self.reset_email_var)
        tk.Label(form, text="Mã OTP 6 chữ số", bg=SURFACE, fg=TEXT_MAIN, font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(8, 3))
        otp_row = tk.Frame(form, bg=SURFACE)
        otp_row.pack(fill="x")
        ttk.Entry(otp_row, textvariable=self.reset_otp_var).pack(side="left", fill="x", expand=True)
        self.send_otp_button = ttk.Button(otp_row, text="Gửi mã OTP", command=self.do_send_reset_otp)
        self.send_otp_button.pack(side="right", padx=(8, 0))
        add_field("Mật khẩu mới (ít nhất 6 ký tự)", self.reset_new_password_var, True)
        add_field("Nhập lại mật khẩu mới", self.reset_confirm_var, True)
        ttk.Button(box, text="TẠO MẬT KHẨU",
                   style="Primary.TButton", command=self.do_reset_password).pack(
                       fill="x", pady=(16, 8), ipady=3)

    def do_send_reset_otp(self):
        email = self.reset_email_var.get()
        button = self.send_otp_button
        button.configure(state="disabled", text="Đang gửi...")
        result = queue.Queue()

        def send():
            try:
                auth.send_password_reset_otp(email)
                result.put(None)
            except Exception as exc:
                result.put(str(exc))

        def poll():
            if not button.winfo_exists():
                return
            try:
                error = result.get_nowait()
            except queue.Empty:
                self.root.after(100, poll)
                return
            button.configure(state="normal", text="Gửi mã OTP")
            if error:
                messagebox.showerror("Không thể gửi OTP", error)
            else:
                self.reset_otp_var.set("")
                messagebox.showinfo("Đã gửi OTP",
                    f"Mã OTP đã được gửi tới {email.strip()}.\n"
                    "Hãy kiểm tra hộp thư đến và thư rác (Spam). Mã có hiệu lực trong 5 phút.")

        threading.Thread(target=send, daemon=True).start()
        self.root.after(100, poll)

    def do_reset_password(self):
        if self.reset_new_password_var.get() != self.reset_confirm_var.get():
            messagebox.showerror("Thông tin không khớp", "Hai lần nhập mật khẩu mới không giống nhau.")
            return
        try:
            auth.reset_password_with_otp(
                self.reset_email_var.get(),
                self.reset_otp_var.get(),
                self.reset_new_password_var.get(),
            )
            messagebox.showinfo("Thành công", "Mật khẩu đã được đặt lại. Vui lòng đăng nhập bằng mật khẩu mới.")
            self.show_login()
        except (ValueError, RuntimeError) as e:
            messagebox.showerror("Không thể đặt lại mật khẩu", str(e))

    def show_login(self):
        self.auth_form(
            "ĐĂNG NHẬP",
            [("username", "Email hoặc Tên đăng nhập", False), ("password", "Mật khẩu", True)],
            self.do_login,
        )

    def do_login(self, v):
        user = auth.login(v["username"].get(), v["password"].get())
        if not user:
            messagebox.showerror("Đăng nhập thất bại", "Email/Tên đăng nhập hoặc mật khẩu không đúng.")
            return
        self.user = user
        self.show_dashboard()

    def show_register(self):
        self.clear()
        self.banner("TẠO TÀI KHOẢN SINH VIÊN MỚI")

        outer = tk.Frame(self.root, bg=BG)
        outer.pack(expand=True, fill="both", padx=25, pady=18)

        border_box = tk.Frame(outer, bg=BORDER, padx=1, pady=1)
        border_box.place(relx=0.5, rely=0.49, anchor="center", width=600, height=595)

        box = tk.Frame(border_box, bg=SURFACE, padx=40, pady=22)
        box.pack(fill="both", expand=True)

        tk.Label(box, text="ĐĂNG KÝ SINH VIÊN", bg=SURFACE, fg=NAVY, font=("Segoe UI", 20, "bold")).pack()
        tk.Label(
            box,
            text="Tạo tài khoản để tìm kiếm và đăng ký học bổng",
            bg=SURFACE,
            fg=TEXT_MUTED,
            font=("Segoe UI", 10),
        ).pack(pady=(3, 12))

        form = tk.Frame(box, bg=SURFACE)
        form.pack(fill="x")

        fields = [
            ("full_name", "Họ và tên", False),
            ("student_id", "Mã số sinh viên (MSSV - ví dụ SV001)", False),
            ("email", "Email", False),
            ("username", "Tên đăng nhập", False),
            ("password", "Mật khẩu (tối thiểu 6 ký tự)", True),
        ]
        self.reg = {}
        for key, label, secret in fields:
            tk.Label(form, text=label, bg=SURFACE, fg=TEXT_MAIN, font=("Segoe UI", 9, "bold")).pack(
                anchor="w", pady=(6, 2)
            )
            var = tk.StringVar()
            ttk.Entry(form, textvariable=var, show="•" if secret else "").pack(fill="x")
            self.reg[key] = var

        ttk.Button(
            box,
            text="TẠO TÀI KHOẢN",
            style="Primary.TButton",
            command=self.do_register,
        ).pack(fill="x", pady=(16, 8), ipady=3)

        ttk.Button(box, text="Quay lại trang chủ", command=self.show_welcome).pack()

    def do_register(self):
        try:
            auth.register(
                self.reg["username"].get(),
                self.reg["password"].get(),
                self.reg["full_name"].get(),
                self.reg["student_id"].get(),
                self.reg["email"].get(),
            )
            messagebox.showinfo("Đăng ký thành công", "Tài khoản sinh viên đã được tạo. Vui lòng đăng nhập.")
            self.show_login()
        except ValueError as e:
            messagebox.showerror("Không thể đăng ký", str(e))

    def show_dashboard(self):
        self.clear()
        for name in ("cat_tree", "apply_gpa", "apply_drl"):
            if hasattr(self,name): delattr(self,name)
        role = "ADMIN" if self.user["role"] == "admin" else "SINH VIÊN"
        self.banner(f"TRANG QUẢN TRỊ / SINH VIÊN  •  {role}")

        top_outer = tk.Frame(self.root, bg=BORDER_LIGHT, height=58)
        top_outer.pack(fill="x", padx=16, pady=(10, 0))
        top_outer.pack_propagate(False)

        top = tk.Frame(top_outer, bg=SURFACE, padx=16)
        top.pack(fill="both", expand=True)

        tk.Label(
            top,
            text=role,
            bg=BLUE_SOFT if self.user["role"] == "admin" else SUCCESS_BG,
            fg=BLUE if self.user["role"] == "admin" else SUCCESS_FG,
            font=("Segoe UI", 8, "bold"),
            padx=8,
            pady=3,
        ).pack(side="left", pady=14)

        tk.Label(
            top,
            text=f"Xin chào, {self.user['full_name']}   •   Tài khoản: {self.user['username']}",
            bg=SURFACE,
            fg=TEXT_MAIN,
            font=("Segoe UI", 10, "bold"),
        ).pack(side="left", padx=12)

        ttk.Button(top, text="ĐĂNG XUẤT", command=self.logout).pack(side="right", pady=10)

        nb = ttk.Notebook(self.root)
        self.nb = nb
        nb.pack(fill="both", expand=True, padx=16, pady=(6, 14))

        if self.user["role"] == "admin":
            self.admin_tabs(nb)
        else:
            self.student_tabs(nb)

    def logout(self):
        self.user = None
        self.show_welcome()

    def tree(self, parent, cols, heads, widths=None):
        wrap = tk.Frame(parent, bg=BORDER_LIGHT, padx=1, pady=1)
        wrap.pack(fill="both", expand=True, pady=(8, 6))

        inner = tk.Frame(wrap, bg=SURFACE)
        inner.pack(fill="both", expand=True)

        t = ttk.Treeview(inner, columns=cols, show="headings")
        for i, (c, h) in enumerate(zip(cols, heads)):
            t.heading(c, text=h)
            t.column(c, width=widths[i] if widths else 120, anchor="center", minwidth=65)

        t.tag_configure("odd", background=SURFACE)
        t.tag_configure("even", background=SURFACE_ALT)
        t.tag_configure("approved", background=SUCCESS_BG, foreground=SUCCESS_FG)
        t.tag_configure("rejected", background=DANGER_BG, foreground=DANGER_FG)
        t.tag_configure("pending", background=WARN_BG, foreground=WARN_FG)
        t.tag_configure("closed", background="#f1f5f9", foreground=TEXT_MUTED)

        sy = ttk.Scrollbar(inner, orient="vertical", command=t.yview)
        sx = ttk.Scrollbar(inner, orient="horizontal", command=t.xview)
        t.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)

        sy.pack(side="right", fill="y")
        sx.pack(side="bottom", fill="x")
        t.pack(side="left", fill="both", expand=True)
        return t

    def clear_tree(self, t):
        for x in t.get_children():
            t.delete(x)

    def admin_tabs(self, nb):
        p = ttk.Frame(nb, padding=14)
        nb.add(p, text="Tổng quan")
        p = self.scroll_page(p)

        hdr = tk.Frame(p, bg=BG)
        hdr.pack(fill="x", pady=(0, 12))
        tk.Label(hdr, text="Bảng điều khiển quản trị", bg=BG, fg=NAVY, font=("Segoe UI", 16, "bold")).pack(side="left")
        ttk.Button(hdr, text="Cập nhật", command=self.update_summary).pack(side="right")

        kpi_row = tk.Frame(p, bg=BG)
        kpi_row.pack(fill="x", pady=(0, 14))
        for col_i in range(4):
            kpi_row.columnconfigure(col_i, weight=1, uniform="kpi")

        k1, self.kpi_sch_val, self.kpi_sch_sub = self._make_kpi_card(
            kpi_row, "Tổng học bổng", "0", "Đang mở / Tổng số", BLUE
        )
        k1.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        k2, self.kpi_app_val, self.kpi_app_sub = self._make_kpi_card(
            kpi_row, "Tổng hồ sơ", "0", "Hồ sơ sinh viên đã gửi", "#0284c7"
        )
        k2.grid(row=0, column=1, sticky="nsew", padx=8)

        k3, self.kpi_status_val, self.kpi_status_sub = self._make_kpi_card(
            kpi_row, "Trạng thái xét duyệt", "0 / 0 / 0", "Chờ duyệt • Đã duyệt • Từ chối", "#d97706"
        )
        k3.grid(row=0, column=2, sticky="nsew", padx=8)

        k4, self.kpi_fund_val, self.kpi_fund_sub = self._make_kpi_card(
            kpi_row, "Kinh phí đã cấp", "0 VNĐ", "Tổng giá trị hồ sơ đã duyệt", SUCCESS_FG
        )
        k4.grid(row=0, column=3, sticky="nsew", padx=(8, 0))

        self.admin_detail = tk.Frame(p, bg=BG)
        self.admin_detail.pack(fill="both", expand=True)
        self.update_summary()

        p = ttk.Frame(nb, padding=14)
        nb.add(p, text="Quản lý học bổng")

        bar = tk.Frame(p, bg=SURFACE, padx=12, pady=10, highlightthickness=1, highlightbackground=BORDER_LIGHT)
        bar.pack(fill="x")
        ttk.Button(bar, text="Thêm học bổng", style="Primary.TButton", command=self.add_sch).pack(side="left", padx=(0, 6))
        ttk.Button(bar, text="Sửa", command=self.edit_sch).pack(side="left", padx=4)
        ttk.Button(bar, text="Đóng/Mở", command=self.toggle_sch).pack(side="left", padx=4)
        ttk.Button(bar, text="Xóa", style="Danger.TButton", command=self.delete_sch).pack(side="left", padx=4)

        self.sch_tree = self.tree(
            p,
            ("code", "name", "cat", "fund", "gpa", "drl", "slots", "deadline", "state"),
            ("Mã", "Tên học bổng", "Nhóm học bổng", "Giá trị", "GPA min", "ĐRL min", "Suất đã cấp/tổng", "Hạn nộp", "Trạng thái"),
            (75, 210, 240, 115, 75, 75, 125, 100, 90),
        )
        self.sch_tree.column("name", anchor="w")
        self.sch_tree.column("cat", anchor="w")
        self.refresh_sch()

        p = ttk.Frame(nb, padding=14)
        nb.add(p, text="Xét duyệt hồ sơ")

        bar = tk.Frame(p, bg=SURFACE, padx=12, pady=10, highlightthickness=1, highlightbackground=BORDER_LIGHT)
        bar.pack(fill="x")
        tk.Label(bar, text="Mã HB:", bg=SURFACE, fg=TEXT_MAIN, font=("Segoe UI", 9, "bold")).pack(side="left")
        self.fcode = tk.StringVar()
        ttk.Entry(bar, textvariable=self.fcode, width=16).pack(side="left", padx=(6, 8))
        ttk.Button(bar, text="Lọc", command=self.refresh_apps).pack(side="left", padx=(0, 6))
        ttk.Button(bar, text="Xóa lọc", command=self._clear_app_filter).pack(side="left")
        tk.Label(bar, text="Trạng thái:", bg=SURFACE, fg=TEXT_MAIN).pack(side="left", padx=(12, 4))
        self.fstatus = tk.StringVar(value="Tất cả")
        ttk.Combobox(bar, textvariable=self.fstatus, width=16, state="readonly", values=("Tất cả", "Chờ duyệt", "Đã duyệt", "Từ chối")).pack(side="left")
        tk.Label(bar, text="Điều kiện:", bg=SURFACE, fg=TEXT_MAIN).pack(side="left", padx=(10, 4))
        self.feligibility = tk.StringVar(value="Tất cả")
        ttk.Combobox(bar, textvariable=self.feligibility, width=18, state="readonly", values=("Tất cả", "Đủ điều kiện", "Không đủ điều kiện")).pack(side="left")
        ttk.Button(bar, text="Áp dụng", command=self.refresh_apps).pack(side="left", padx=5)
        ttk.Button(bar, text="Duyệt tự động theo điểm xét", style="Primary.TButton", command=self.auto_approve).pack(side="right")

        actions = tk.Frame(p, bg=SURFACE, padx=12, pady=8, highlightthickness=1, highlightbackground=BORDER_LIGHT)
        actions.pack(side="bottom", fill="x")
        ttk.Button(actions, text="Duyệt", style="Success.TButton", command=lambda: self.review(True)).pack(side="left", padx=(0, 8))
        ttk.Button(actions, text="Từ chối", style="Danger.TButton", command=lambda: self.review(False)).pack(side="left")
        ttk.Button(actions, text="Xem minh chứng", style="Primary.TButton", command=self.view_evidence).pack(side="left", padx=8)
        score_box = tk.Frame(p, bg=SURFACE, padx=12, pady=7)
        score_box.pack(side="bottom", fill="x", pady=(4, 0))
        tk.Label(score_box, text="ScoreMeter – Điểm xét hồ sơ đang chọn:", bg=SURFACE, fg=TEXT_MAIN).pack(side="left")
        self.score_value_label = tk.Label(score_box, text="Chưa chọn hồ sơ", bg=SURFACE, fg=TEXT_MUTED, width=18)
        self.score_value_label.pack(side="left", padx=8)
        self.score_progress = ttk.Progressbar(score_box, maximum=100, length=260, mode="determinate")
        self.score_progress.pack(side="left", fill="x", expand=True)

        self.app_tree = self.tree(
            p,
            ("id", "sid", "name", "email", "class_name", "major", "gpa", "drl", "score", "code", "status", "evidence"),
            ("Mã hồ sơ", "MSSV", "Họ tên", "Email", "Lớp", "Ngành học", "GPA", "ĐRL", "Điểm xét", "Mã HB", "Trạng thái", "Minh chứng"),
            (90, 90, 155, 155, 90, 135, 65, 65, 75, 80, 100, 150),
        )

        self.app_tree.bind("<<TreeviewSelect>>", self.show_selected_score)
        self.app_tree.bind("<Double-1>", self.evidence_double_click)
        self.refresh_apps()

        p = ttk.Frame(nb, padding=14)
        nb.add(p, text="Phân loại học bổng")

        cat_hdr = tk.Frame(p, bg=SURFACE, padx=14, pady=10, highlightthickness=1, highlightbackground=BORDER_LIGHT)
        cat_hdr.pack(fill="x")
        tk.Label(
            cat_hdr,
            text="Danh sách phân loại học bổng, số suất đã cấp, tiêu chí xét duyệt và ngân sách:",
            bg=SURFACE,
            fg=TEXT_MAIN,
            font=("Segoe UI", 10, "bold"),
        ).pack(anchor="w")

        self.cat_tree = self.tree(
            p,
            ("group", "cat", "count", "gpa_range", "drl_range", "total_budget", "budget"),
            ("Nhóm học bổng", "Tên học bổng", "Suất đã cấp/Tổng", "GPA tối thiểu", "ĐRL tối thiểu", "Tổng ngân sách", "Ngân sách khả dụng"),
            (200, 215, 120, 95, 95, 145, 155),
        )
        self.cat_tree.column("group", anchor="center")
        self.cat_tree.column("cat", anchor="center")
        self.cat_tree.column("total_budget", anchor="center")
        self.cat_tree.column("budget", anchor="center")
        self.refresh_categories()

        p = ttk.Frame(nb, padding=14)
        nb.add(p, text="Báo cáo")

        btn_bar = tk.Frame(p, bg=SURFACE, padx=12, pady=8)
        btn_bar.pack(side="bottom", fill="x")
        ttk.Button(btn_bar, text="Cập nhật thống kê", command=self.refresh_report).pack(side="left", padx=(0, 10))
        ttk.Button(btn_bar, text="Xuất danh sách trúng tuyển CSV", style="Primary.TButton", command=self.export_csv).pack(
            side="left"
        )
        p = self.scroll_page(p)
        rep_wrap = tk.Frame(p, bg=BORDER_LIGHT, padx=1, pady=1)
        rep_wrap.pack(fill="both", expand=True)
        rep_card = tk.Frame(rep_wrap, bg=SURFACE, padx=24, pady=20)
        rep_card.pack(fill="both", expand=True)

        tk.Label(rep_card, text="Báo cáo tổng hợp & Xuất dữ liệu", bg=SURFACE, fg=NAVY, font=("Segoe UI", 15, "bold")).pack(
            anchor="w"
        )
        tk.Label(
            rep_card,
            text="Theo dõi số lượng hồ sơ theo từng trạng thái, tổng kinh phí đã cấp và xuất danh sách trúng tuyển định dạng CSV.",
            bg=SURFACE,
            fg=TEXT_MUTED,
            font=("Segoe UI", 10),
        ).pack(anchor="w", pady=(2, 14))

        self.report_label = tk.Label(
            rep_card,
            text="",
            bg=SURFACE_ALT,
            fg=TEXT_MAIN,
            font=("Segoe UI", 12, "bold"),
            justify="left",
            anchor="nw",
            padx=18,
            pady=16,
            highlightthickness=1,
            highlightbackground=BORDER_LIGHT,
        )
        self.report_label.pack(fill="x", pady=(0, 14))
        tk.Label(rep_card, text="Biểu đồ trạng thái hồ sơ", bg=SURFACE, fg=NAVY, font=("Segoe UI", 11, "bold")).pack(anchor="w")
        self.report_chart = tk.Canvas(rep_card, height=190, bg=SURFACE, highlightthickness=1, highlightbackground=BORDER_LIGHT)
        self.report_chart.pack(fill="x", pady=(6, 14))
        self.report_chart.bind("<Configure>", lambda e: self.refresh_report())

        self.refresh_report()

    def _clear_app_filter(self):
        self.fcode.set("")
        self.fstatus.set("Tất cả")
        self.feligibility.set("Tất cả")
        self.refresh_apps()

    def update_summary(self):
        counts, total = self.svc.statistics()
        open_cnt = sum(1 for s in self.svc.scholarships if s.is_open)
        self.render_admin_detail(counts, open_cnt)
        if hasattr(self, "kpi_sch_val"):
            self.kpi_sch_val.config(text=str(len(self.svc.scholarships)))
            self.kpi_sch_sub.config(text=f"{open_cnt} đang mở / {len(self.svc.scholarships) - open_cnt} đang đóng")
            self.kpi_app_val.config(text=str(len(self.svc.applications)))
            self.kpi_status_val.config(text=f"{counts['Chờ duyệt']} / {counts['Đã duyệt']} / {counts['Từ chối']}")
            self.kpi_fund_val.config(text=fmt_vnd(total))
            self.kpi_fund_sub.config(text=f"Từ {counts['Đã duyệt']} hồ sơ đã duyệt")

    def refresh_sch(self):
        self.clear_tree(self.sch_tree)
        for idx, s in enumerate(self.svc.scholarships):
            tag = ("even" if idx % 2 else "odd") if s.is_open else "closed"
            self.sch_tree.insert(
                "",
                "end",
                values=(
                    s.code,
                    s.name,
                    s.group,
                    f"{s.fund:,.0f}",
                    s.min_gpa,
                    s.min_training_score,
                    f"{s.awarded_slots}/{s.total_slots}",
                    s.deadline,
                    "Mở" if s.is_open else "Đóng",
                ),
                tags=(tag,),
            )
        self.refresh_categories()
        self.update_summary()

    def selected(self, t):
        sel = t.selection()
        if not sel:
            messagebox.showwarning("Chưa chọn", "Vui lòng chọn một dòng.")
            return None
        return t.item(sel[0], "values")

    def sch_dialog(self, old=None):
        w = tk.Toplevel(self.root)
        w.title("Thông tin học bổng")
        w.geometry("610x580")
        w.configure(bg=SURFACE)
        w.transient(self.root)
        w.grab_set()

        hdr = tk.Frame(w, bg=NAVY, padx=18, pady=12)
        hdr.pack(fill="x")
        tk.Label(
            hdr,
            text="CẬP NHẬT HỌC BỔNG" if old else "THÊM HỌC BỔNG MỚI",
            bg=NAVY,
            fg="#ffffff",
            font=("Segoe UI", 13, "bold"),
        ).pack(anchor="w")

        body = tk.Frame(w, bg=SURFACE, padx=18, pady=14)
        body.pack(fill="both", expand=True)

        labels = [
            "Mã học bổng",
            "Tên học bổng",
            "Giá trị (VNĐ)",
            "GPA tối thiểu (0-10)",
            "Điểm rèn luyện tối thiểu (0-100)",
            "Tổng số suất",
            "Hạn nộp (YYYY-MM-DD)",
        ]
        vals = (
            [
                old.code,
                old.name,
                str(old.fund),
                str(old.min_gpa),
                str(old.min_training_score),
                str(old.total_slots),
                old.deadline,
            ]
            if old
            else ["", "", "", "", "80", "", ""]
        )
        es = []
        for i, (lab, val) in enumerate(zip(labels, vals)):
            tk.Label(body, text=lab, bg=SURFACE, fg=TEXT_MAIN, font=("Segoe UI", 9, "bold")).grid(
                row=i, column=0, sticky="w", padx=(0, 10), pady=6
            )
            e = ttk.Entry(body, width=28)
            e.grid(row=i, column=1, sticky="ew", pady=6)
            e.insert(0, val)
            es.append(e)
            if old and i == 0:
                e.configure(state="disabled")

        group_var = tk.StringVar(value=old.group if old else next(iter(GROUPS)))
        tk.Label(body, text="Nhóm học bổng", bg=SURFACE).grid(row=7, column=0, sticky="w", pady=6)
        group_box = ttk.Combobox(body, textvariable=group_var, values=list(GROUPS), state="readonly")
        group_box.grid(row=7, column=1, sticky="ew")

        body.columnconfigure(1, weight=1)

        def save():
            try:
                a = [e.get().strip() for e in es]
                if old:
                    self.svc.update_scholarship(
                        old.code, a[1], float(a[2]), float(a[3]), int(a[5]), a[6], min_training_score=int(a[4]), group=group_var.get()
                    )
                else:
                    self.svc.add_scholarship(
                        a[0], a[1], float(a[2]), float(a[3]), int(a[5]), a[6], min_training_score=int(a[4]), group=group_var.get()
                    )
                w.destroy()
                self.refresh_sch()
                messagebox.showinfo("Thành công", "Đã lưu học bổng.")
            except (ValueError, BusinessError) as e:
                messagebox.showerror("Lỗi", str(e))

        btn_row = tk.Frame(body, bg=SURFACE)
        btn_row.grid(row=8, column=0, columnspan=2, pady=(14, 0))
        ttk.Button(btn_row, text="Lưu", style="Primary.TButton", command=save).pack(side="left", padx=6)
        ttk.Button(btn_row, text="Hủy", command=w.destroy).pack(side="left", padx=6)

    def add_sch(self):
        self.sch_dialog()

    def edit_sch(self):
        v = self.selected(self.sch_tree)
        if v:
            try:
                self.sch_dialog(self.svc.get_scholarship(v[0]))
            except BusinessError as e:
                messagebox.showerror("Lỗi", str(e))

    def toggle_sch(self):
        v = self.selected(self.sch_tree)
        if v:
            try:
                self.svc.toggle_scholarship(v[0])
                self.refresh_sch()
            except BusinessError as e:
                messagebox.showerror("Lỗi", str(e))

    def delete_sch(self):
        v = self.selected(self.sch_tree)
        if not v:
            return
        if not messagebox.askyesno("Xác nhận xóa", f"Bạn có chắc muốn xóa học bổng {v[0]}?"):
            return
        try:
            self.svc.delete_scholarship(v[0])
            self.refresh_sch()
            messagebox.showinfo("Thành công", "Đã xóa học bổng.")
        except BusinessError as e:
            messagebox.showerror("Không thể xóa", str(e))

    def refresh_categories(self):
        if not hasattr(self, "cat_tree"):
            return
        self.clear_tree(self.cat_tree)
        for idx, row in enumerate(self.svc.classification_rows()):
            self.cat_tree.insert("", "end", values=row, tags=("even" if idx % 2 else "odd",))

    def refresh_apps(self):
        self.clear_tree(self.app_tree)
        code = self.fcode.get().strip() or None
        status = self.fstatus.get() if hasattr(self, "fstatus") and self.fstatus.get() != "Tất cả" else None
        eligibility = self.feligibility.get() if hasattr(self, "feligibility") else "Tất cả"
        for idx, a in enumerate(self.svc.filter_applications(code, status, eligibility)):
            if a.status == "Đã duyệt":
                tag = "approved"
            elif a.status == "Từ chối":
                tag = "rejected"
            elif a.status == "Chờ duyệt":
                tag = "pending"
            else:
                tag = "even" if idx % 2 else "odd"
            self.app_tree.insert(
                "",
                "end",
                values=(
                    a.application_id,
                    a.student_id,
                    a.student_name,
                    a.email,
                    a.class_name,
                    a.major,
                    f"{a.gpa:.2f}",
                    a.training_score,
                    f"{self.svc.application_score(a):.2f}",
                    a.scholarship_code,
                    a.status,
                    f"{len(a.evidence_paths)} tệp" if a.evidence_paths else "Chưa đính kèm",
                ),
                tags=(tag,),
            )

    def evidence_double_click(self, event):
        if self.app_tree.identify_region(event.x, event.y) == "cell" and self.app_tree.identify_column(event.x) == "#12":
            self.view_evidence()

    def view_evidence(self):
        values = self.selected(self.app_tree)
        if not values:
            return
        app = next((a for a in self.svc.applications if a.application_id == values[0]), None)
        if not app or not app.evidence_paths:
            messagebox.showinfo("Minh chứng", "Hồ sơ này chưa có minh chứng.")
            return
        if len(app.evidence_paths) == 1:
            self.open_evidence_file(app.evidence_paths[0])
            return
        w = tk.Toplevel(self.root)
        w.title("Danh sách minh chứng")
        w.geometry("680x350")
        ttk.Label(w, text=f"Hồ sơ có {len(app.evidence_paths)} tệp minh chứng").pack(padx=12, pady=10)
        frame = ttk.Frame(w)
        frame.pack(fill="both", expand=True, padx=12)
        sy = ttk.Scrollbar(frame, orient="vertical")
        sx = ttk.Scrollbar(frame, orient="horizontal")
        files = tk.Listbox(frame, yscrollcommand=sy.set, xscrollcommand=sx.set)
        sy.config(command=files.yview)
        sx.config(command=files.xview)
        sy.pack(side="right", fill="y")
        sx.pack(side="bottom", fill="x")
        files.pack(fill="both", expand=True)
        for i, path in enumerate(app.evidence_paths, 1):
            name = Path(path).name
            name = re.sub(r"^[0-9a-f]{32}_", "", name)
            files.insert("end", f"{i}. {name}")
        def open_selected(event=None):
            selected = files.curselection()
            if selected:
                self.open_evidence_file(app.evidence_paths[selected[0]])
        files.bind("<Double-1>", open_selected)
        ttk.Button(w, text="Mở minh chứng", command=open_selected).pack(pady=10)
        files.selection_set(0)

    def open_evidence_file(self, value):
        path = Path(value)
        if not path.is_absolute():
            path = storage.DATA_DIR.parent / path
        if not path.is_file():
            messagebox.showerror("Minh chứng", "Không tìm thấy tệp minh chứng cũ. Vui lòng kiểm tra tệp gốc.")
            return
        try:
            if path.suffix.lower() not in (".png", ".jpg", ".jpeg", ".pdf"):
                raise ValueError("Định dạng minh chứng không hỗ trợ.")
            if path.suffix.lower() in (".png", ".jpg", ".jpeg") and self.preview_evidence_image(path):
                return
            if sys.platform == "win32":
                os.startfile(str(path))
            else:
                subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(path)])
        except (OSError, ValueError, tk.TclError) as exc:
            messagebox.showerror("Minh chứng", str(exc))

    def preview_evidence_image(self, path):
        # Pillow is optional; without it the OS image viewer opens JPEG files.
        try:
            from PIL import Image, ImageTk
        except ImportError:
            return False
        with Image.open(path) as source:
            image = source.copy()
        w = tk.Toplevel(self.root)
        w.title("Xem minh chứng – " + path.name)
        w.geometry("900x650")
        controls = ttk.Frame(w); controls.pack(fill="x")
        frame = ttk.Frame(w); frame.pack(fill="both", expand=True)
        canvas = tk.Canvas(frame, bg=SURFACE_ALT)
        sx = ttk.Scrollbar(frame, orient="horizontal", command=canvas.xview)
        sy = ttk.Scrollbar(frame, orient="vertical", command=canvas.yview)
        canvas.configure(xscrollcommand=sx.set, yscrollcommand=sy.set)
        sx.pack(side="bottom", fill="x"); sy.pack(side="right", fill="y"); canvas.pack(fill="both", expand=True)
        scale = min(1, 820/image.width, 530/image.height)
        def render(factor=1):
            nonlocal scale
            scale = max(0.05, min(4, scale*factor, 5000/max(image.size)))
            photo = ImageTk.PhotoImage(image.resize((max(1,int(image.width*scale)),max(1,int(image.height*scale)))))
            canvas.delete("all"); canvas.create_image(0,0,anchor="nw",image=photo)
            canvas.image = photo; canvas.configure(scrollregion=canvas.bbox("all"))
        ttk.Button(controls,text="Phóng to +",command=lambda:render(1.25)).pack(side="left",padx=5,pady=5)
        ttk.Button(controls,text="Thu nhỏ −",command=lambda:render(0.8)).pack(side="left",padx=5)
        render()
        return True

    def show_selected_score(self, _event=None):
        if not self.app_tree.selection():
            self.score_progress["value"] = 0
            self.score_value_label.config(text="Chưa chọn hồ sơ")
            return
        selected = self.app_tree.item(self.app_tree.selection()[0], "values")
        app = next((a for a in self.svc.applications if a.application_id == selected[0]), None)
        if app:
            score = self.svc.application_score(app)
            self.score_progress["value"] = max(0, min(100, score))
            self.score_value_label.config(text=f"{score:.2f}/100")

    def review(self, approve):
        v = self.selected(self.app_tree)
        if not v:
            return
        try:
            if approve:
                scholarship = self.svc.get_scholarship(v[9])
                if scholarship.has_special_evidence and not messagebox.askyesno(
                        "Xác nhận minh chứng",
                        scholarship.evidence_details[1] + "\n\nBạn đã kiểm tra nội dung minh chứng và xác nhận hồ sơ đáp ứng yêu cầu chưa?"):
                    return
            app = self.svc.review_application(v[0], approve)
            users = json_users()
            target = next(
                (u for u in users if u.get("role") == "student" and u.get("student_id", "").lower() == app.student_id.lower()),
                None,
            )
            if target:
                auth.add_notification(
                    target["username"],
                    f"Hồ sơ {app.application_id} của học bổng {app.scholarship_code}: {app.status}.",
                )
            self.refresh_apps()
            self.refresh_sch()
            self.refresh_report()
            messagebox.showinfo("Đã xử lý", f"Hồ sơ chuyển sang trạng thái: {app.status}")
        except BusinessError as e:
            messagebox.showerror("Không thể xử lý", str(e))

    def auto_approve(self):
        code = self.fcode.get().strip()
        if not code:
            messagebox.showwarning("Thiếu mã", "Nhập mã học bổng để duyệt tự động.")
            return
        try:
            scholarship = self.svc.get_scholarship(code)
            if scholarship.has_special_evidence and not messagebox.askyesno(
                    "Xác nhận minh chứng trước khi duyệt tự động",
                    scholarship.evidence_details[1] + "\n\nChức năng tự động chỉ xét điểm. Bạn đã kiểm tra nội dung minh chứng của tất cả hồ sơ chờ duyệt chưa? Nếu chưa, hãy xét từng hồ sơ."):
                return
            done = self.svc.approve_by_ranking(code)
            users = json_users()
            for app in done:
                target = next(
                    (u for u in users if u.get("role") == "student" and u.get("student_id", "").lower() == app.student_id.lower()),
                    None,
                )
                if target:
                    auth.add_notification(
                        target["username"],
                        f"Chúc mừng! Hồ sơ {app.application_id} học bổng {app.scholarship_code} đã được duyệt.",
                    )
            self.refresh_apps()
            self.refresh_sch()
            self.refresh_report()
            messagebox.showinfo(
                "Hoàn tất",
                f"Đã duyệt {len(done)} hồ sơ theo điểm xét trọng số (ngắt khi đủ số lượng).",
            )
        except BusinessError as e:
            messagebox.showerror("Lỗi", str(e))

    def refresh_report(self):
        counts, total = self.svc.statistics()
        self.report_label.config(
            text=(
                f"Chờ duyệt: {counts['Chờ duyệt']}\n"
                f"Đã duyệt: {counts['Đã duyệt']}\n"
                f"Từ chối: {counts['Từ chối']}\n\n"
                f"TỔNG KINH PHÍ ĐÃ CẤP: {total:,.0f} VNĐ"
            )
        )
        if hasattr(self, "report_chart"):
            self.report_chart.delete("all")
            colors = {"Chờ duyệt": "#d97706", "Đã duyệt": "#16a34a", "Từ chối": "#dc2626"}
            max_count = max(1, max(counts.values()))
            width = max(240, self.report_chart.winfo_width())
            bar_w = min(130, (width - 60) // 5)
            for i, label in enumerate(("Chờ duyệt", "Đã duyệt", "Từ chối")):
                x = (i + 0.5) * width / 3 - bar_w / 2
                h = 110 * counts[label] / max_count
                self.report_chart.create_rectangle(x, 135-h, x+bar_w, 135, fill=colors[label], outline="")
                self.report_chart.create_text(x+bar_w/2, 135-h-12, text=str(counts[label]), fill=TEXT_MAIN, font=("Segoe UI", 10, "bold"))
                self.report_chart.create_text(x+bar_w/2, 158, text=label, fill=TEXT_BODY, font=("Segoe UI", 9))

    def export_csv(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV", "*.csv")],
            initialfile="danh_sach_trung_tuyen.csv",
        )
        if path:
            try:
                messagebox.showinfo("Đã xuất", f"Đã lưu: {self.svc.export_approved_csv(path)}")
            except OSError as e:
                messagebox.showerror("Lỗi", str(e))

    def student_tabs(self, nb):
        p = ttk.Frame(nb, padding=14)
        nb.add(p, text="Trang chủ")
        p = self.scroll_page(p)

        welcome_wrap = tk.Frame(p, bg=BORDER_LIGHT, padx=1, pady=1)
        welcome_wrap.pack(fill="both", expand=True, pady=(0, 4))
        welcome_card = tk.Frame(welcome_wrap, bg=SURFACE, padx=22, pady=18)
        welcome_card.pack(fill="both", expand=True)

        tk.Label(
            welcome_card,
            text=f"Xin chào {self.user['full_name']}!",
            bg=SURFACE,
            fg=NAVY,
            font=("Segoe UI", 20, "bold"),
        ).pack(anchor="w")

        tk.Label(
            welcome_card,
            text="Tại đây bạn có thể tìm học bổng phù hợp, gửi hồ sơ và theo dõi kết quả xét duyệt.",
            bg=SURFACE,
            fg=TEXT_MUTED,
            font=("Segoe UI", 10),
        ).pack(anchor="w", pady=(3, 0))

        self.stu_home = tk.Frame(welcome_card, bg=SURFACE)
        self.stu_home.pack(fill="both", expand=True, pady=(12, 0))
        self.update_student_home()

        p = ttk.Frame(nb, padding=14)
        nb.add(p, text="Danh sách học bổng")

        list_hdr = tk.Frame(p, bg=SURFACE, padx=14, pady=10, highlightthickness=1, highlightbackground=BORDER_LIGHT)
        list_hdr.pack(fill="x")
        tk.Label(list_hdr, text="Các học bổng đang mở và còn hạn nộp.", bg=SURFACE, fg=TEXT_MAIN, font=("Segoe UI", 10, "bold")).pack(
            anchor="w"
        )

        requirement_box = tk.Frame(p, bg=SURFACE, padx=14, pady=10,
                                   highlightthickness=1, highlightbackground=BORDER_LIGHT)
        requirement_box.pack(side="bottom", fill="x", pady=(8, 0))
        tk.Label(requirement_box, text="YÊU CẦU MINH CHỨNG", bg=SURFACE, fg=NAVY,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.student_requirement = tk.Label(requirement_box,
                 text="Chọn một học bổng trong danh sách để xem yêu cầu minh chứng chi tiết.",
                 bg=SURFACE, fg=TEXT_BODY, justify="left", anchor="w", wraplength=850)
        self.student_requirement.pack(fill="x", pady=(4, 0))
        self.student_requirement.bind("<Configure>",
            lambda event: self.student_requirement.configure(wraplength=max(100, event.width-8)))
        self.student_sch_tree = self.tree(
            p,
            ("code", "name", "category", "fund", "gpa", "drl", "slots", "deadline", "requirement"),
            ("Mã", "Tên học bổng", "Nhóm học bổng", "Giá trị", "GPA tối thiểu", "ĐRL tối thiểu", "Số suất còn", "Hạn nộp", "Minh chứng yêu cầu"),
            (70, 190, 150, 90, 80, 80, 80, 90, 235),
        )
        self.student_sch_tree.column("name", anchor="w")
        self.student_sch_tree.column("category", anchor="w")
        self.student_sch_tree.column("requirement", anchor="w")
        self.student_sch_tree.bind("<<TreeviewSelect>>", self.show_student_requirement)
        self.refresh_student_sch()

        p = ttk.Frame(nb, padding=14)
        nb.add(p, text="Đăng ký học bổng")

        top_box = tk.Frame(p, bg=SURFACE, highlightthickness=1, highlightbackground=BORDER, padx=18, pady=14)
        top_box.pack(fill="x", pady=(0, 12))

        self.apply_name = tk.StringVar(value=self.user.get("full_name", ""))
        self.apply_mssv = tk.StringVar(value=self.user.get("student_id", ""))
        self.apply_email = tk.StringVar(value=self.user.get("email", ""))
        self.apply_class = tk.StringVar()
        self.apply_major = tk.StringVar()
        self.apply_gpa = tk.StringVar()
        self.apply_drl = tk.StringVar()

        for col_idx in range(6):
            top_box.columnconfigure(col_idx, weight=1 if col_idx in (1, 3, 5) else 0)

        tk.Label(top_box, text="Họ và tên:", bg=SURFACE, fg=TEXT_MAIN, font=("Segoe UI", 9, "bold")).grid(
            row=0, column=0, padx=(0, 6), pady=5, sticky="w"
        )
        ttk.Entry(top_box, textvariable=self.apply_name, width=20).grid(row=0, column=1, padx=(0, 14), pady=5, sticky="ew")

        tk.Label(top_box, text="MSSV (SV001):", bg=SURFACE, fg=TEXT_MAIN, font=("Segoe UI", 9, "bold")).grid(
            row=0, column=2, padx=(0, 6), pady=5, sticky="w"
        )
        ttk.Entry(top_box, textvariable=self.apply_mssv, width=16).grid(row=0, column=3, padx=(0, 14), pady=5, sticky="ew")

        tk.Label(top_box, text="Email:", bg=SURFACE, fg=TEXT_MAIN, font=("Segoe UI", 9, "bold")).grid(
            row=0, column=4, padx=(0, 6), pady=5, sticky="w"
        )
        ttk.Entry(top_box, textvariable=self.apply_email, width=22).grid(row=0, column=5, padx=(0, 4), pady=5, sticky="ew")

        tk.Label(top_box, text="Lớp:", bg=SURFACE, fg=TEXT_MAIN, font=("Segoe UI", 9, "bold")).grid(
            row=1, column=0, padx=(0, 6), pady=5, sticky="w"
        )
        ttk.Entry(top_box, textvariable=self.apply_class, width=20).grid(row=1, column=1, padx=(0, 14), pady=5, sticky="ew")

        tk.Label(top_box, text="Ngành học:", bg=SURFACE, fg=TEXT_MAIN, font=("Segoe UI", 9, "bold")).grid(
            row=1, column=2, padx=(0, 6), pady=5, sticky="w"
        )
        ttk.Entry(top_box, textvariable=self.apply_major, width=24).grid(
            row=1, column=3, columnspan=3, padx=(0, 4), pady=5, sticky="ew"
        )

        tk.Label(top_box, text="GPA (thang 0-10):", bg=SURFACE, fg=TEXT_MAIN, font=("Segoe UI", 9, "bold")).grid(
            row=2, column=0, padx=(0, 6), pady=5, sticky="w"
        )
        ttk.Entry(top_box, textvariable=self.apply_gpa, width=14).grid(row=2, column=1, padx=(0, 14), pady=5, sticky="ew")

        tk.Label(top_box, text="Điểm rèn luyện (0-100):", bg=SURFACE, fg=TEXT_MAIN, font=("Segoe UI", 9, "bold")).grid(
            row=2, column=2, padx=(0, 6), pady=5, sticky="w"
        )
        ttk.Entry(top_box, textvariable=self.apply_drl, width=14).grid(row=2, column=3, padx=(0, 14), pady=5, sticky="ew")

        ttk.Button(
            top_box,
            text="GỬI HỒ SƠ / XEM HỌC BỔNG ĐỦ ĐIỀU KIỆN",
            style="Primary.TButton",
            command=self.show_eligible_cards,
        ).grid(row=2, column=4, columnspan=2, padx=(4, 0), pady=5, sticky="ew")

        tk.Label(
            top_box,
            text=(
                "Nhập đầy đủ thông tin và GPA (0-10), Điểm rèn luyện (0-100), sau đó nhấn nút bên cạnh "
                "để hiển thị danh sách học bổng phù hợp và đăng ký trực tiếp."
            ),
            bg=SURFACE,
            fg=TEXT_MUTED,
            font=("Segoe UI", 9),
        ).grid(row=3, column=0, columnspan=6, sticky="w", pady=(6, 0))
        self.evidence_paths = []
        self.evidence_path = tk.StringVar(value="Chưa chọn tệp")
        tk.Label(top_box, text="Minh chứng (*):", bg=SURFACE, fg=TEXT_MAIN, font=("Segoe UI", 9, "bold")).grid(row=4, column=0, sticky="w", pady=(8, 0))
        ttk.Entry(top_box, textvariable=self.evidence_path, state="readonly").grid(row=4, column=1, columnspan=4, sticky="ew", padx=(0, 8), pady=(8, 0))
        ttk.Button(top_box, text="Chọn / quản lý tệp", command=self.manage_evidence).grid(row=4, column=5, sticky="ew", pady=(8, 0))

        outer_panel = tk.Frame(p, bg=SURFACE_ALT, highlightthickness=1, highlightbackground=BORDER)
        outer_panel.pack(fill="both", expand=True)

        tk.Label(outer_panel, text="DANH SÁCH HỌC BỔNG", bg=SURFACE_ALT, fg=NAVY, font=("Segoe UI", 13, "bold")).pack(
            anchor="w", padx=18, pady=(12, 8)
        )

        canvas_wrap = tk.Frame(outer_panel, bg=SURFACE_ALT)
        canvas_wrap.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        self.cards_canvas = tk.Canvas(canvas_wrap, bg=SURFACE_ALT, highlightthickness=0)
        cards_scroll = ttk.Scrollbar(canvas_wrap, orient="vertical", command=self.cards_canvas.yview)
        self.cards_container = tk.Frame(self.cards_canvas, bg=SURFACE_ALT)

        self.cards_container.bind(
            "<Configure>",
            lambda _e: self.cards_canvas.configure(scrollregion=self.cards_canvas.bbox("all")),
        )
        self.cards_window = self.cards_canvas.create_window((0, 0), window=self.cards_container, anchor="nw")
        self.cards_canvas.bind(
            "<Configure>",
            lambda e: self.cards_canvas.itemconfig(self.cards_window, width=e.width),
        )
        self.cards_canvas.configure(yscrollcommand=cards_scroll.set)

        self.cards_canvas.pack(side="left", fill="both", expand=True)
        cards_scroll.pack(side="right", fill="y")

        def _on_mousewheel(event):
            if hasattr(self, "cards_canvas") and self.cards_canvas.winfo_exists():
                self.cards_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        self.cards_canvas.bind(
            "<Enter>",
            lambda _e: (
                self.root.bind_all("<MouseWheel>", _on_mousewheel),
                setattr(self, "_wheel_bound", True),
            ),
        )
        self.cards_canvas.bind("<Leave>", lambda _e: self._unbind_wheel())

        tk.Label(
            self.cards_container,
            text=(
                "Vui lòng nhập thông tin, GPA (0-10) và Điểm rèn luyện ở trên rồi nhấn "
                '"GỬI HỒ SƠ / XEM HỌC BỔNG ĐỦ ĐIỀU KIỆN" để xem các học bổng bạn có thể đăng ký.'
            ),
            bg=SURFACE_ALT,
            fg=TEXT_MUTED,
            font=("Segoe UI", 10),
        ).pack(anchor="w", padx=10, pady=12)

        p = ttk.Frame(nb, padding=14)
        nb.add(p, text="Hồ sơ của tôi")

        act_bar = tk.Frame(p, bg=SURFACE, padx=12, pady=10, highlightthickness=1, highlightbackground=BORDER_LIGHT)
        act_bar.pack(fill="x")
        ttk.Button(act_bar, text="Làm mới", command=self.refresh_my_apps).pack(side="left")
        ttk.Button(act_bar, text="Hủy hồ sơ đang chờ", style="Danger.TButton", command=self.cancel_my_application).pack(
            side="left", padx=8
        )

        self.certificate_button = ttk.Button(
            act_bar, text="Cấp giấy chứng nhận", style="Primary.TButton",
            command=self.open_my_certificate, state="disabled",
        )
        self.certificate_button.pack(side="left", padx=8)
        tk.Label(p, text="Chọn hồ sơ Đã duyệt để cấp giấy chứng nhận và xem mã QR.",
                 bg=BG, fg=TEXT_MUTED, anchor="w").pack(fill="x", pady=(8, 2))
        self.my_tree = self.tree(
            p,
            ("id", "code", "gpa", "drl", "status", "date"),
            ("Mã hồ sơ", "Mã học bổng", "GPA", "ĐRL", "Trạng thái", "Ngày nộp"),
            (115, 115, 80, 80, 130, 170),
        )
        self.my_tree.bind("<<TreeviewSelect>>", self.update_certificate_button)
        self.refresh_my_apps()

        p = ttk.Frame(nb, padding=14)
        nb.add(p, text="Thông báo")

        n_bar = tk.Frame(p, bg=SURFACE, padx=12, pady=10, highlightthickness=1, highlightbackground=BORDER_LIGHT)
        n_bar.pack(fill="x")
        ttk.Button(n_bar, text="Làm mới thông báo", command=self.refresh_notifications).pack(side="left")

        self.notice_list = self.scroll_page(p)
        self.refresh_notifications()
        nb.bind("<<NotebookTabChanged>>", self.student_tab_changed)

        p = ttk.Frame(nb, padding=14)
        nb.add(p, text="Tài khoản")

        acc_wrap = tk.Frame(p, bg=BORDER_LIGHT, padx=1, pady=1)
        acc_wrap.pack(fill="x", anchor="n")
        acc_card = tk.Frame(acc_wrap, bg=SURFACE, padx=24, pady=20)
        acc_card.pack(fill="both", expand=True)

        tk.Label(acc_card, text="Thông tin tài khoản sinh viên", bg=SURFACE, fg=NAVY, font=("Segoe UI", 15, "bold")).pack(
            anchor="w", pady=(0, 12)
        )

        info_rows = [
            ("Họ tên", self.user["full_name"]),
            ("MSSV", self.user.get("student_id", "")),
            ("Email", self.user.get("email", "")),
            ("Tên đăng nhập", self.user["username"]),
            ("Vai trò", "Sinh viên"),
        ]
        for idx, (k, val) in enumerate(info_rows):
            row_bg = SURFACE_ALT if idx % 2 == 0 else SURFACE
            row = tk.Frame(acc_card, bg=row_bg, padx=14, pady=8)
            row.pack(fill="x", pady=1)
            tk.Label(row, text=f"{k}:", bg=row_bg, fg=TEXT_MUTED, font=("Segoe UI", 10, "bold"), width=18, anchor="w").pack(
                side="left"
            )
            tk.Label(row, text=str(val), bg=row_bg, fg=TEXT_MAIN, font=("Segoe UI", 10, "bold"), anchor="w").pack(
                side="left"
            )

        ttk.Separator(acc_card).pack(fill="x", pady=14)
        tk.Label(acc_card, text="Đổi mật khẩu", bg=SURFACE, fg=NAVY, font=("Segoe UI", 12, "bold")).pack(anchor="w")
        self.old_password_var = tk.StringVar()
        self.new_password_var = tk.StringVar()
        pw_frame = tk.Frame(acc_card, bg=SURFACE)
        pw_frame.pack(fill="x", pady=6)
        ttk.Entry(pw_frame, textvariable=self.old_password_var, show="•").pack(fill="x", pady=3)
        ttk.Label(pw_frame, text="Mật khẩu hiện tại").pack(anchor="w")
        ttk.Entry(pw_frame, textvariable=self.new_password_var, show="•").pack(fill="x", pady=3)
        ttk.Label(pw_frame, text="Mật khẩu mới (ít nhất 6 ký tự)").pack(anchor="w")
        ttk.Button(acc_card, text="Cập nhật mật khẩu", style="Primary.TButton", command=self.do_change_password).pack(anchor="w", pady=(6, 0))

    def do_change_password(self):
        try:
            auth.change_password(self.user["username"], self.old_password_var.get(), self.new_password_var.get())
            self.old_password_var.set("")
            self.new_password_var.set("")
            messagebox.showinfo("Thành công", "Mật khẩu đã được cập nhật.")
        except ValueError as e:
            messagebox.showerror("Không thể đổi mật khẩu", str(e))

    def dashboard_panel(self, parent, title):
        panel = tk.Frame(parent, bg=SURFACE, padx=12, pady=8, highlightthickness=1, highlightbackground=BORDER_LIGHT)
        tk.Label(panel, text=title, bg=SURFACE, fg=NAVY, font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0, 5))
        return panel

    def dashboard_table(self, parent, columns, widths, rows, callback=None):
        style = ttk.Style()
        style.configure("Dash.Treeview", rowheight=25)
        tree = ttk.Treeview(parent, columns=tuple(str(i) for i in range(len(columns))), show="headings", height=max(1, min(5, len(rows))), style="Dash.Treeview")
        for i, (label, width) in enumerate(zip(columns, widths)):
            tree.heading(str(i), text=label)
            tree.column(str(i), width=width, minwidth=35, anchor="w" if i in (0, 1) else "center")
        for tag, bg, fg in [("Đã duyệt", SUCCESS_BG, SUCCESS_FG), ("Chờ duyệt", WARN_BG, WARN_FG), ("Từ chối", DANGER_BG, DANGER_FG)]:
            tree.tag_configure(tag, background=bg, foreground=fg)
        for key, values, tag in rows:
            tree.insert("", "end", iid=key, values=values, tags=(tag,))
        tree.pack(fill="x")
        if callback:
            tree.bind("<Double-1>", lambda e: callback(tree.selection()[0]) if tree.selection() else None)
        return tree

    def render_admin_detail(self, counts, open_cnt):
        parent = self.admin_detail
        for child in parent.winfo_children():
            child.destroy()
        charts = tk.Frame(parent, bg=BG)
        charts.pack(fill="x", pady=(0, 8))
        left = self.dashboard_panel(charts, "TÌNH TRẠNG XÉT DUYỆT HỒ SƠ")
        right = self.dashboard_panel(charts, "THỐNG KÊ HỌC BỔNG")
        left.pack(side="left", fill="both", expand=True, padx=(0, 5))
        right.pack(side="left", fill="both", expand=True, padx=(5, 0))
        canvas = tk.Canvas(left, height=128, width=350, bg=SURFACE, highlightthickness=0)
        canvas.pack(fill="x")
        total = sum(counts.values())
        colors = ["#e2a33c", "#299568", "#d85b5b"]
        start = 90
        canvas.create_oval(12, 5, 132, 125, fill=BORDER_LIGHT, outline="")
        for i, (status, n) in enumerate(counts.items()):
            extent = 360*n/total if total else 0
            if extent >= 359.99:
                canvas.create_oval(12,5,132,125,fill=colors[i],outline="")
            elif extent:
                canvas.create_arc(12,5,132,125,start=start,extent=extent,fill=colors[i],outline="")
            start += extent
            canvas.create_rectangle(155, 24+i*30, 167, 36+i*30, fill=colors[i], outline="")
            canvas.create_text(175,30+i*30,text=f"{status}: {n}",anchor="w",fill=TEXT_BODY)
        canvas.create_oval(36,29,108,101,fill=SURFACE,outline="")
        canvas.create_text(72,60,text=str(total),font=("Segoe UI",17,"bold"),fill=NAVY)
        canvas.create_text(72,80,text="Hồ sơ",fill=TEXT_MUTED)
        bars = tk.Canvas(right, height=128, width=350,bg=SURFACE,highlightthickness=0)
        bars.pack(fill="x")
        closed = len(self.svc.scholarships)-open_cnt
        for i,(label,n,color) in enumerate([("Đang mở",open_cnt,BLUE),("Đã đóng",closed,TEXT_MUTED)]):
            y=22+i*55
            bars.create_text(5,y,text=f"{label}: {n}",anchor="w",fill=NAVY)
            bars.create_rectangle(5,y+12,330,y+32,fill=BORDER_LIGHT,outline="")
            if n: bars.create_rectangle(5,y+12,5+325*n/max(1,open_cnt,closed),y+32,fill=color,outline="")
        row = tk.Frame(parent,bg=BG); row.pack(fill="both",expand=True)
        recent = self.dashboard_panel(row,"HỒ SƠ ĐĂNG KÝ GẦN ĐÂY")
        recent.pack(side="left",fill="both",expand=True,padx=(0,5))
        latest = sorted(self.svc.applications,key=lambda a:a.submitted_at,reverse=True)[:5]
        self.dashboard_table(recent,["Sinh viên","Mã HB","Ngày nộp","Trạng thái"],[170,65,100,95],[(a.application_id,(a.student_name,a.scholarship_code,fmt_date_vn(a.submitted_at[:10]),a.status),a.status) for a in latest],self.jump_admin_app)
        ttk.Button(recent,text="Xem tất cả hồ sơ",command=lambda:self.nb.select(2)).pack(anchor="w",pady=5)
        deadlines=self.dashboard_panel(row,"HỌC BỔNG GẦN HẾT HẠN")
        deadlines.pack(side="left",fill="both",expand=True,padx=(5,0))
        active=sorted((s for s in self.svc.scholarships if s.is_open and s.deadline>=date.today().isoformat()),key=lambda s:s.deadline)[:4]
        for item in active:
            days=(date.fromisoformat(item.deadline)-date.today()).days
            tk.Label(deadlines,text=f"{item.code} · {item.name}\nHạn: {fmt_date_vn(item.deadline)} — còn {days} ngày",bg=SURFACE,fg=TEXT_BODY,justify="left",anchor="w",font=("Segoe UI",9)).pack(fill="x",pady=3)
        if not active: tk.Label(deadlines,text="Không có học bổng đang mở còn hạn.",bg=SURFACE).pack(anchor="w")
        quick=self.dashboard_panel(parent,f"THAO TÁC NHANH  •  {counts.get('Chờ duyệt',0)} hồ sơ đang chờ xét duyệt")
        quick.pack(fill="x",pady=(8,0))
        bar=tk.Frame(quick,bg=SURFACE);bar.pack(fill="x")
        for label,cmd in [("+ Thêm học bổng",self.add_sch),("Xét duyệt hồ sơ",lambda:self.nb.select(2)),("Xuất báo cáo CSV",self.export_csv)]:
            ttk.Button(bar,text=label,command=cmd).pack(side="left",padx=(0,8))

    def jump_admin_app(self, key):
        self.nb.select(2)
        self._clear_app_filter()
        for iid in self.app_tree.get_children():
            if self.app_tree.item(iid,"values")[0]==key:
                self.app_tree.selection_set(iid); self.app_tree.see(iid); break

    def update_student_home(self):
        parent=self.stu_home
        for child in parent.winfo_children(): child.destroy()
        mine=sorted(self.svc.student_applications(self.user["student_id"]),key=lambda a:a.submitted_at,reverse=True)
        notices=auth.get_notifications(self.user["username"])
        latest=mine[0] if mine else None
        try:
            gpa=float(self.apply_gpa.get()); drl=int(self.apply_drl.get())
            if not (0<=gpa<=10 and 0<=drl<=100): raise ValueError()
        except (AttributeError,ValueError):
            gpa,drl=(latest.gpa,latest.training_score) if latest else (None,None)
        used={a.scholarship_code.lower() for a in mine if a.status!="Từ chối"}
        eligible=[s for s in self.svc.eligible_scholarships(gpa or 0,drl) if s.code.lower() not in used] if gpa is not None else []
        kpis=tk.Frame(parent,bg=SURFACE);kpis.pack(fill="x",pady=(0,10))
        pending=sum(a.status=="Chờ duyệt" for a in mine); approved=sum(a.status=="Đã duyệt" for a in mine)
        for i,(label,value,sub) in enumerate([("▣  Mã số sinh viên",self.user["student_id"],self.user["full_name"]), ("▤  Hồ sơ đã nộp",str(len(mine)),f"{pending} chờ duyệt · {approved} đã duyệt"),("★  Học bổng khả thi",str(len(eligible)) if gpa is not None else "—",f"GPA {gpa:.2f} · ĐRL {drl}" if gpa is not None else "Cần nhập GPA và ĐRL"),("●  Thông báo mới",str(sum(not n.get("read",False) for n in notices)),"Thông báo chưa đọc")]):
            kpis.columnconfigure(i,weight=1,uniform="student_kpi")
            card,_,_=self._make_kpi_card(kpis,label,value,sub)
            card.grid(row=0,column=i,sticky="nsew",padx=3)
        row=tk.Frame(parent,bg=SURFACE);row.pack(fill="x",pady=(0,8))
        row.columnconfigure(0,weight=3);row.columnconfigure(1,weight=2)
        apps=self.dashboard_panel(row,"DANH SÁCH HỌC BỔNG ĐÃ ỨNG TUYỂN");apps.grid(row=0,column=0,sticky="nsew",padx=(0,5))
        rows=[(a.application_id,(str(i+1),self.svc.get_scholarship(a.scholarship_code).name,fmt_date_vn(a.submitted_at[:10]),a.status),a.status) for i,a in enumerate(mine[:3])]
        tree=self.dashboard_table(apps,["STT","Tên học bổng","Ngày nộp","Trạng thái"],[42,225,90,95],rows,self.jump_student_app)
        if not rows: tk.Label(apps,text="Chưa có hồ sơ ứng tuyển.",bg=SURFACE,fg=TEXT_MUTED).pack(anchor="w")
        buttons=tk.Frame(apps,bg=SURFACE);buttons.pack(fill="x",pady=5)
        ttk.Button(buttons,text="Xem chi tiết",command=lambda:self.jump_student_app(tree.selection()[0]) if tree.selection() else messagebox.showinfo("Hồ sơ","Vui lòng chọn hồ sơ.")).pack(side="left")
        ttk.Button(buttons,text="Xem tất cả hồ sơ",command=lambda:self.nb.select(3)).pack(side="left",padx=6)
        rec=self.dashboard_panel(row,"HỌC BỔNG ĐỀ XUẤT PHÙ HỢP");rec.grid(row=0,column=1,sticky="nsew",padx=(5,0))
        if gpa is None:
            tk.Label(rec,text="Nhập GPA và điểm rèn luyện để nhận đề xuất.",bg=SURFACE,fg=TEXT_MUTED,wraplength=280,justify="left").pack(anchor="w")
            ttk.Button(rec,text="Nhập thông tin",command=lambda:self.nb.select(2)).pack(anchor="w",pady=5)
        elif not eligible: tk.Label(rec,text="Chưa có học bổng phù hợp chưa ứng tuyển.",bg=SURFACE,fg=TEXT_MUTED).pack(anchor="w")
        for item in sorted(eligible,key=lambda s:s.deadline)[:3]:
            box=tk.Frame(rec,bg=SURFACE_ALT,padx=6,pady=4);box.pack(fill="x",pady=2)
            ttk.Button(box,text="Ứng tuyển ngay",command=lambda code=item.code:self.jump_apply(code,gpa,drl)).pack(side="right")
            tk.Label(box,text=item.name,bg=SURFACE_ALT,fg=NAVY,font=("Segoe UI",9,"bold"),wraplength=230,justify="left").pack(anchor="w")
            tk.Label(box,text=f"{fmt_vnd(item.fund)} · {fmt_date_vn(item.deadline)}",bg=SURFACE_ALT,fg=TEXT_MUTED,font=("Segoe UI",8)).pack(anchor="w")
        news=self.dashboard_panel(parent,"THÔNG BÁO & TIN TỨC MỚI NHẤT");news.pack(fill="both",expand=True)
        for n in reversed(notices[-3:]):
            tk.Label(news,text=f"[{n['created_at']}] {n['message']}",bg=SURFACE,fg=TEXT_BODY,anchor="w",wraplength=900,justify="left",font=("Segoe UI",9)).pack(fill="x",pady=2)
        if not notices: tk.Label(news,text="Chưa có thông báo.",bg=SURFACE,fg=TEXT_MUTED).pack(anchor="w")
        ttk.Button(news,text="Xem thông báo",command=lambda:self.nb.select(4)).pack(anchor="w",pady=4)

    def jump_student_app(self,key):
        self.nb.select(3)
        for iid in self.my_tree.get_children():
            if self.my_tree.item(iid,"values")[0]==key:
                self.my_tree.selection_set(iid);self.my_tree.see(iid);break
        a=next((a for a in self.svc.student_applications(self.user["student_id"]) if a.application_id==key),None)
        if a:
            messagebox.showinfo("Chi tiết hồ sơ",f"{self.svc.get_scholarship(a.scholarship_code).name}\nMã hồ sơ: {a.application_id}\nNgày nộp: {a.submitted_at}\nGPA: {a.gpa} · ĐRL: {a.training_score}\nTrạng thái: {a.status}")

    def jump_apply(self, code, gpa, drl):
        self.nb.select(2)
        self.apply_gpa.set(str(gpa));self.apply_drl.set(str(drl))
        self.show_eligible_cards()
        self.root.after_idle(lambda:self.focus_eligible_card(code))

    def focus_eligible_card(self, code):
        for child in self.cards_container.winfo_children():
            if getattr(child,"scholarship_code",None)==code:
                self.cards_canvas.update_idletasks()
                self.cards_canvas.yview_moveto(child.winfo_y()/max(1,self.cards_container.winfo_height()))
                break

    def show_student_requirement(self, event=None):
        selection = self.student_sch_tree.selection()
        if not selection:
            self.student_requirement.config(text="Chọn một học bổng trong danh sách để xem yêu cầu minh chứng chi tiết.")
            return
        code = self.student_sch_tree.item(selection[0], "values")[0]
        scholarship = self.svc.get_scholarship(code)
        self.student_requirement.config(text=scholarship.name + ": " + scholarship.evidence_details[1])

    def refresh_student_sch(self):
        self.clear_tree(self.student_sch_tree)
        idx = 0
        for s in self.svc.scholarships:
            if s.is_open:
                self.student_sch_tree.insert(
                    "",
                    "end",
                    values=(
                        s.code,
                        s.name,
                        s.group,
                        f"{s.fund:,.0f}",
                        s.min_gpa,
                        s.min_training_score,
                        s.available_slots,
                        fmt_date_vn(s.deadline),
                        s.evidence_details[0],
                    ),
                    tags=("even" if idx % 2 else "odd",),
                )
                idx += 1

    def show_eligible_cards(self):
        try:
            gpa = float(self.apply_gpa.get().strip().replace(",", "."))
            drl = int(float(self.apply_drl.get().strip()))
        except ValueError:
            messagebox.showerror(
                "Dữ liệu chưa hợp lệ",
                "Vui lòng nhập đúng định dạng GPA (0 - 10) và Điểm rèn luyện (0 - 100).",
            )
            return
        if not (0 <= gpa <= 10):
            messagebox.showerror("Dữ liệu chưa hợp lệ", "GPA phải nằm trong khoảng 0 đến 10.")
            return
        if not (0 <= drl <= 100):
            messagebox.showerror("Dữ liệu chưa hợp lệ", "Điểm rèn luyện phải nằm trong khoảng 0 đến 100.")
            return

        for w in self.cards_container.winfo_children():
            w.destroy()

        items = self.svc.eligible_scholarships(gpa, drl)
        if not items:
            tk.Label(
                self.cards_container,
                text=f"Hiện không có học bổng nào phù hợp với GPA {gpa:.2f} và Điểm rèn luyện {drl}.",
                bg=SURFACE_ALT,
                fg=DANGER_FG,
                font=("Segoe UI", 10, "bold"),
            ).pack(anchor="w", padx=10, pady=15)
            return

        my_apps = self.svc.student_applications(self.user["student_id"])
        applied_codes = {a.scholarship_code.lower() for a in my_apps if a.status != "Từ chối"}

        for s in items:
            card_border = tk.Frame(self.cards_container, bg=BORDER_LIGHT, padx=1, pady=1)
            card_border.pack(fill="x", padx=8, pady=7)
            card_border.scholarship_code = s.code

            card = tk.Frame(card_border, bg=SURFACE, padx=18, pady=14)
            card.pack(fill="both", expand=True)

            head = tk.Frame(card, bg=SURFACE)
            head.pack(fill="x")
            tk.Label(head, text=s.name, bg=SURFACE, fg=TEXT_MAIN, font=("Segoe UI", 12, "bold")).pack(side="left")
            tk.Label(
                head,
                text="Đang mở",
                bg=SUCCESS_BG,
                fg=SUCCESS_FG,
                font=("Segoe UI", 9, "bold"),
                padx=10,
                pady=3,
            ).pack(side="right")

            tk.Label(
                card,
                text=f"Mã: {s.code}   •   Nhóm học bổng: {s.group}",
                bg=SURFACE,
                fg=TEXT_MUTED,
                font=("Segoe UI", 9),
            ).pack(anchor="w", pady=(2, 8))

            bullets = [
                f"•  Giá trị: {s.fund:,.0f} VNĐ".replace(",", "."),
                f"•  GPA tối thiểu: {s.min_gpa:.2f}",
                f"•  Điểm rèn luyện tối thiểu: {s.min_training_score}",
                f"•  Số suất còn: {s.available_slots}",
                f"•  Hạn đăng ký: {fmt_date_vn(s.deadline)}",
            ]
            for line_txt in bullets:
                tk.Label(card, text=line_txt, bg=SURFACE, fg=TEXT_BODY, font=("Segoe UI", 10)).pack(
                    anchor="w", padx=8, pady=1
                )

            evidence_info = tk.Label(card, text="•  Minh chứng: " + s.evidence_details[1],
                bg=BLUE_SOFT, fg=NAVY, font=("Segoe UI", 10), anchor="w",
                justify="left", padx=8, pady=7, wraplength=760)
            evidence_info.pack(fill="x", padx=8, pady=(8, 2))
            evidence_info.bind("<Configure>", lambda event, label=evidence_info:
                               label.configure(wraplength=max(100, event.width-18)))

            already = s.code.lower() in applied_codes
            btn_frame = tk.Frame(card, bg=SURFACE)
            btn_frame.pack(fill="x", pady=(12, 2))
            if already:
                btn = tk.Button(
                    btn_frame,
                    text="Đã gửi hồ sơ",
                    bg="#e2e8f0",
                    fg=TEXT_MUTED,
                    font=("Segoe UI", 10, "bold"),
                    relief="flat",
                    bd=0,
                    pady=8,
                    state="disabled",
                )
            else:
                btn = tk.Button(
                    btn_frame,
                    text="Đăng ký ngay",
                    bg="#e2e8f0",
                    fg=TEXT_BODY,
                    activebackground=BLUE,
                    activeforeground="#ffffff",
                    cursor="hand2",
                    font=("Segoe UI", 10, "bold"),
                    relief="flat",
                    bd=0,
                    pady=8,
                    command=lambda code=s.code, g=gpa, d=drl: self.register_card_scholarship(code, g, d),
                )
                btn.bind("<Enter>", lambda _e, b=btn: b.configure(bg=BLUE, fg="#ffffff"))
                btn.bind("<Leave>", lambda _e, b=btn: b.configure(bg="#e2e8f0", fg=TEXT_BODY))
            btn.pack(fill="x", padx=20)

    def choose_evidence(self, parent=None):
        paths = filedialog.askopenfilenames(
            title="Chọn một hoặc nhiều minh chứng (Ctrl / Shift)",
            parent=parent or self.root,
            filetypes=[("Tệp minh chứng", "*.pdf *.png *.jpg *.jpeg")],
        )
        for path in paths:
            if path not in self.evidence_paths:
                self.evidence_paths.append(path)
        self.update_evidence_count()

    def update_evidence_count(self):
        count = len(self.evidence_paths)
        self.evidence_path.set(f"Đã chọn {count} tệp minh chứng" if count else "Chưa chọn tệp")

    def manage_evidence(self):
        w = tk.Toplevel(self.root)
        w.title("Chọn và quản lý minh chứng")
        w.geometry("680x350")
        w.transient(self.root)
        ttk.Label(w, text="Đính kèm ít nhất 1 tệp JPG, JPEG, PNG hoặc PDF").pack(pady=10)
        frame = ttk.Frame(w)
        frame.pack(fill="both", expand=True, padx=12)
        sy = ttk.Scrollbar(frame, orient="vertical")
        sx = ttk.Scrollbar(frame, orient="horizontal")
        files = tk.Listbox(frame, selectmode="extended", yscrollcommand=sy.set, xscrollcommand=sx.set)
        sy.config(command=files.yview)
        sx.config(command=files.xview)
        sy.pack(side="right", fill="y")
        sx.pack(side="bottom", fill="x")
        files.pack(fill="both", expand=True)
        def refresh():
            files.delete(0, "end")
            for path in self.evidence_paths:
                files.insert("end", path)
            self.update_evidence_count()
        def add():
            self.choose_evidence(w)
            refresh()
        def remove():
            for index in reversed(files.curselection()):
                del self.evidence_paths[index]
            refresh()
        controls = ttk.Frame(w)
        controls.pack(fill="x", padx=12, pady=10)
        ttk.Button(controls, text="Chọn thêm tệp", command=add).pack(side="left")
        ttk.Button(controls, text="Xóa tệp đã chọn", command=remove).pack(side="left", padx=8)
        ttk.Button(controls, text="Xong", command=w.destroy).pack(side="right")
        refresh()
        w.grab_set()
        if not self.evidence_paths:
            add()

    def register_card_scholarship(self, code, gpa, drl):
        try:
            full_name = self.apply_name.get().strip() or self.user.get("full_name", "")
            mssv = auth.validate_student_id(self.apply_mssv.get())
            if mssv != self.user.get("student_id", ""):
                raise ValueError("MSSV hồ sơ phải trùng với MSSV của tài khoản đang đăng nhập.")
            email = self.apply_email.get().strip() or self.user.get("email", "")
            class_name = self.apply_class.get().strip()
            major = self.apply_major.get().strip()
            if email:
                auth.validate_email(email)

            a = self.svc.submit_application(
                student_id=mssv,
                student_name=full_name,
                gpa=gpa,
                scholarship_code=code,
                training_score=drl,
                email=email,
                class_name=class_name,
                major=major,
                evidence_paths=self.evidence_paths,
            )
            self.refresh_my_apps()
            self.refresh_student_sch()
            self.update_student_home()
            self.show_eligible_cards()
            messagebox.showinfo(
                "Đăng ký thành công",
                f"Hồ sơ đăng ký học bổng {code} đã được gửi!\nMã hồ sơ: {a.application_id}",
            )
        except (ValueError, BusinessError) as e:
            messagebox.showerror("Không thể gửi hồ sơ", str(e))

    def refresh_my_apps(self):
        self.clear_tree(self.my_tree)
        for idx, a in enumerate(self.svc.student_applications(self.user["student_id"])):
            if a.status == "Đã duyệt":
                tag = "approved"
            elif a.status == "Từ chối":
                tag = "rejected"
            elif a.status == "Chờ duyệt":
                tag = "pending"
            else:
                tag = "even" if idx % 2 else "odd"
            self.my_tree.insert(
                "",
                "end",
                values=(a.application_id, a.scholarship_code, a.gpa, a.training_score, a.status, a.submitted_at),
                tags=(tag,),
            )
        self.update_certificate_button()

    def update_certificate_button(self, event=None):
        selection = self.my_tree.selection()
        approved = bool(selection and self.my_tree.item(selection[0], "values")[4] == "Đã duyệt")
        self.certificate_button.configure(state="normal" if approved else "disabled")

    def open_my_certificate(self):
        if not self.user or self.user.get("role") != "student":
            return
        row = self.selected(self.my_tree)
        if not row:
            return
        try:
            from PIL import Image, ImageTk
            from io import BytesIO
            from .certificate_share import CertificateShare
            import webbrowser
        except ImportError:
            messagebox.showinfo("Cần cài thư viện",
                "Chạy CAI_THU_VIEN_PDF.bat một lần để cài thư viện tạo ảnh và PDF.")
            return
        try:
            record = certificates.issue_certificate(self.svc, row[0], self.user["student_id"])
            share = CertificateShare(record)
            matrix = certificates.qr_matrix(share.url)
        except (BusinessError, ValueError, OSError, RuntimeError) as exc:
            messagebox.showerror("Giấy chứng nhận", str(exc))
            return

        w = tk.Toplevel(self.root)
        w.title("Cấp giấy chứng nhận đạt học bổng")
        w.geometry("1020x620")
        w.minsize(930, 560)
        w.configure(bg=BG)
        w.transient(self.root)
        w.grab_set()
        w.bind("<Destroy>", lambda event: share.close() if event.widget == w else None, add="+")
        header = tk.Frame(w, bg=NAVY, padx=20, pady=12)
        header.pack(fill="x")
        tk.Label(header, text="GIẤY CHỨNG NHẬN ĐẠT HỌC BỔNG", bg=NAVY, fg="white",
                 font=("Segoe UI", 17, "bold")).pack(anchor="w")
        tk.Label(header, text="Trường Đại học Công Thương TP.HCM",
                 bg=NAVY, fg="#cbd5e1", font=("Segoe UI", 10)).pack(anchor="w")

        body = tk.Frame(w, bg=SURFACE, padx=12, pady=10,
                        highlightthickness=1, highlightbackground=BORDER_LIGHT)
        body.pack(fill="both", expand=True, padx=12, pady=10)
        body.columnconfigure(0, weight=1)
        body.columnconfigure(1, weight=0)
        body.rowconfigure(0, weight=1)

        preview = tk.Label(body, bg=SURFACE)
        preview.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        certified = Image.open(BytesIO(share.image)).convert("RGB")

        def update_preview(event=None):
            available_w = max(1, preview.winfo_width()-4)
            available_h = max(1, preview.winfo_height()-4)
            if available_w < 100 or available_h < 100:
                return
            ratio = min(available_w/certified.width, available_h/certified.height, 1)
            size = (max(1, int(certified.width*ratio)), max(1, int(certified.height*ratio)))
            if getattr(preview, "_image_size", None) == size:
                return
            thumb = certified.resize(size, Image.Resampling.LANCZOS)
            img = ImageTk.PhotoImage(thumb, master=w)
            preview.configure(image=img)
            preview.image = img
            preview._image_size = size

        # Đặt ảnh ban đầu vừa khung, sau đó tự co giãn khi thay đổi kích thước.
        thumb = certified.copy()
        thumb.thumbnail((665, 425), Image.Resampling.LANCZOS)
        preview.image = ImageTk.PhotoImage(thumb, master=w)
        preview.configure(image=preview.image)
        preview._image_size = thumb.size
        preview.bind("<Configure>", update_preview)

        qr_panel = tk.Frame(body, bg=SURFACE, width=245, padx=10)
        qr_panel.grid(row=0, column=1, sticky="n", pady=6)
        tk.Label(qr_panel, text="QUÉT QR XEM CHỨNG NHẬN", bg=SURFACE, fg=NAVY,
                 font=("Segoe UI", 11, "bold")).pack(pady=(0, 8))
        scale = max(2, min(6, 230 // (len(matrix) + 8)))
        photo = tk.PhotoImage(master=w, data=base64.b64encode(certificates.qr_png(matrix, scale)).decode(), format="png")
        qr_label = tk.Label(qr_panel, image=photo, bg="white")
        qr_label.image = photo
        qr_label.pack()
        hint = ("Kết nối điện thoại và máy tính cùng Wi-Fi, giữ cửa sổ này mở rồi quét QR để xem ảnh."
                if share.host != "127.0.0.1" else
                "Chưa tìm thấy IP mạng nội bộ. Có thể xem ảnh trên máy này; hãy kết nối Wi-Fi rồi mở lại.")
        tk.Label(qr_panel, text=hint, bg=SURFACE, fg=TEXT_MUTED,
                 wraplength=225, justify="center").pack(pady=8)
        ttk.Button(qr_panel, text="Mở ảnh trên trình duyệt",
                   command=lambda: webbrowser.open(share.url)).pack(fill="x", pady=3)

        ttk.Button(qr_panel, text="Tải ảnh xuống",
                   command=lambda: save_file("image")).pack(fill="x", pady=3)
        tk.Label(qr_panel, text="Liên kết hết hiệu lực khi đóng cửa sổ. Không chia sẻ mã QR với người lạ.",
                 bg=SURFACE, fg=TEXT_MUTED, wraplength=225, justify="center").pack(pady=5)

        def save_file(kind):
            extension = ".pdf" if kind == "pdf" else ".png"
            suffix = "-QR" if kind == "qr" else ""
            path = filedialog.asksaveasfilename(parent=w, title="Lưu giấy chứng nhận",
                    defaultextension=extension, initialfile=record["certificate_id"] + suffix + extension,
                    filetypes=[("Tài liệu PDF", "*.pdf")] if kind == "pdf" else [("Ảnh PNG", "*.png")])
            if not path:
                return
            try:
                if kind == "pdf":
                    certificates.export_pdf(record, path, share.url)
                elif kind == "qr":
                    Path(path).write_bytes(certificates.qr_png(matrix, 8))
                else:
                    Path(path).write_bytes(share.image)
                messagebox.showinfo("Thành công", "Đã tải ảnh giấy chứng nhận xuống." if kind == "image" else ("Đã lưu mã QR. Mã QR chỉ mở ảnh khi cửa sổ chứng nhận còn hoạt động." if kind == "qr" else "Đã lưu giấy chứng nhận PDF."), parent=w)
            except ImportError:
                messagebox.showinfo("Cần cài thư viện", "Chạy CAI_THU_VIEN_PDF.bat rồi thử lại.", parent=w)
            except Exception as exc:
                messagebox.showerror("Không thể lưu", str(exc), parent=w)

        actions = ttk.Frame(w, padding=(12, 0, 12, 12))
        actions.pack(fill="x")
        ttk.Button(actions, text="Tải ảnh chứng nhận PNG", style="Primary.TButton",
                   command=lambda: save_file("image")).pack(side="left")
        ttk.Button(actions, text="Tải PDF", command=lambda: save_file("pdf")).pack(side="left", padx=8)
        ttk.Button(actions, text="Lưu ảnh QR", command=lambda: save_file("qr")).pack(side="left")
        ttk.Button(actions, text="Quay lại", command=w.destroy).pack(side="right")

    def cancel_my_application(self):
        v = self.selected(self.my_tree)
        if not v:
            return
        try:
            self.svc.cancel_application(v[0], self.user["student_id"])
            self.refresh_my_apps()
            self.update_student_home()
            messagebox.showinfo("Thành công", "Đã hủy hồ sơ đang chờ xét duyệt.")
        except BusinessError as e:
            messagebox.showerror("Không thể hủy", str(e))

    def student_tab_changed(self, event=None):
        if not self.user or self.user.get("role") != "student": return
        index=self.nb.index(self.nb.select())
        if index==0: self.update_student_home()
        elif index==4:
            auth.mark_notifications_read(self.user["username"])
            self.refresh_notifications()

    def refresh_notifications(self):
        for widget in self.notice_list.winfo_children():
            widget.destroy()
        notices = auth.get_notifications(self.user["username"])
        apps = {a.application_id.casefold(): a for a in self.svc.student_applications(self.user["student_id"])}
        scholarships = {x.code.casefold(): x for x in self.svc.scholarships}
        if not notices:
            tk.Label(self.notice_list, text="Bạn chưa có thông báo nào.", bg=SURFACE, fg=TEXT_MUTED, pady=16).pack(fill="x")
        def notice_date(n):
            try: return datetime.strptime(n.get("created_at", ""), "%d/%m/%Y %H:%M")
            except ValueError: return datetime.min
        for n in sorted(reversed(notices), key=notice_date, reverse=True):
            msg = n.get("message", "")
            match = re.search(r"hồ sơ\s+(\w+)", msg, re.I)
            app = apps.get(match.group(1).casefold()) if match else None
            code_match = re.search(r"học bổng\s+([\w-]+)", msg, re.I)
            code = app.scholarship_code if app else (code_match.group(1) if code_match else "")
            sch = scholarships.get(code.casefold())
            low = msg.casefold()
            status = "Từ chối" if "từ chối" in low else "Đã duyệt" if "được duyệt" in low or "đã duyệt" in low else "Chờ duyệt" if "chờ duyệt" in low else "Thông báo"
            fg, bg = {"Đã duyệt":(SUCCESS_FG,SUCCESS_BG), "Từ chối":(DANGER_FG,DANGER_BG), "Chờ duyệt":(WARN_FG,WARN_BG)}.get(status,(BLUE,BLUE_SOFT))
            card = tk.Frame(self.notice_list, bg=SURFACE, padx=16, pady=12, highlightthickness=1, highlightbackground=BORDER_LIGHT)
            card.pack(fill="x", padx=3, pady=6)
            header = tk.Frame(card,bg=SURFACE); header.pack(fill="x")
            tk.Label(header,text=status,bg=bg,fg=fg,padx=10,pady=4,font=("Segoe UI",10,"bold")).pack(side="left")
            tk.Label(header,text=n.get("created_at",""),bg=SURFACE,fg=TEXT_MUTED).pack(side="right")
            title = sch.name if sch else (f"Học bổng {code}" if code else "Thông báo hệ thống")
            tk.Label(card,text=title,bg=SURFACE,fg=NAVY,font=("Segoe UI",14,"bold"),anchor="w").pack(fill="x",pady=(8,4))
            if sch:
                details = f"Mã học bổng: {sch.code}    |    Giá trị: {fmt_vnd(sch.fund)}\nNhóm học bổng: {sch.group}\nGPA tối thiểu: {sch.min_gpa:.2f}    |    ĐRL tối thiểu: {sch.min_training_score} điểm    |    Hạn nộp: {fmt_date_vn(sch.deadline)}"
                tk.Label(card,text=details,bg=SURFACE_ALT,fg=TEXT_BODY,justify="left",anchor="w",padx=10,pady=8).pack(fill="x")
            if app:
                tk.Label(card,text=f"Mã hồ sơ: {app.application_id}    |    Ngày nộp: {app.submitted_at}    |    GPA: {app.gpa}    |    ĐRL: {app.training_score}",bg=SURFACE,fg=TEXT_BODY,anchor="w").pack(fill="x",pady=4)
            tk.Label(card,text=msg,bg=SURFACE,fg=fg,anchor="w",justify="left",wraplength=850).pack(fill="x",pady=5)
            if app:
                ttk.Button(card,text="Xem chi tiết hồ sơ",command=lambda key=app.application_id:self.jump_student_app(key)).pack(anchor="e")
        self.update_student_home()


def json_users():
    from .auth import USERS_FILE, _read

    return _read(USERS_FILE)


def run_gui():
    root = tk.Tk()
    ScholarshipApp(root)
    root.mainloop()