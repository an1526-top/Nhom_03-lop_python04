HUONG DAN TAO VA SU DUNG FILE EXE
HE THONG QUAN LY HOC BONG - NHOM 3

A. TAO FILE EXE TREN WINDOWS
1. Cai Python 3.12 hoac 3.13 (nen dung 3.13), chon "Add Python to PATH".
2. Giai nen toan bo source code.
3. Mo thu muc quan_ly_hoc_bong.
4. Nhan dup DONG_GOI_EXE.bat va cho chuong trinh cai thu vien, dong goi.
   Script da dung duong dan tuyet doi cho data/fonts de tranh loi build\\spec\\data.
   May can Internet trong lan dong goi dau tien de tai PyInstaller va cac thu vien.
5. Khi hoan tat, thu muc dist se duoc mo ra.

B. CAC FILE TRONG dist
- HeThongQuanLyHocBong.exe: ung dung chinh, mo truc tiep de su dung.
- CauHinhEmail.exe: cong cu cau hinh Gmail gui OTP lan dau tren may nay.
- CAU_HINH_EMAIL.bat: mo cong cu cau hinh OTP.
- HUONG_DAN.txt: huong dan su dung.

C. CAU HINH OTP
1. Mo CAU_HINH_EMAIL.bat (hoac CauHinhEmail.exe).
2. Nhap Gmail dung de GUI OTP.
3. Nhap mat khau ung dung Google 16 ky tu (khong phai mat khau Gmail thuong).
   Khi nhap mat khau, man hinh khong hien ky tu la binh thuong.
4. Sau khi bao da luu cau hinh, mo HeThongQuanLyHocBong.exe.
5. Cau hinh duoc luu trong Windows Credential Manager va LocalAppData cua tai khoan Windows hien tai.
   Moi may/tai khoan Windows can cau hinh OTP rieng.

D. DU LIEU
- Du lieu cua EXE duoc luu tai:
  %LOCALAPPDATA%\QuanLyHocBong\data
- Lan dau mo EXE, chuong trinh tu sao chep du lieu mau trong goi cai dat vao vi tri tren.
- Cac lan chay sau khong ghi de du lieu da phat sinh.
- Khong xoa thu muc QuanLyHocBong trong LocalAppData neu muon giu tai khoan, hoc bong, ho so,
  thong bao, anh minh chung va chung nhan.
- Neu cap nhat EXE, chi thay file EXE va cong cu lien quan; khong xoa thu muc du lieu.

E. LUU Y
- Gui ca thu muc dist cho nguoi dung, khong chi gui rieng HeThongQuanLyHocBong.exe neu can cau hinh OTP.
- File EXE Windows phai duoc tao tren Windows. Khong the tao EXE Windows truc tiep tu macOS/Linux bang PyInstaller.
- Nen kiem thu tren mot may Windows khac chua cai Python truoc khi nop/bàn giao.
- Gmail gui OTP va mat khau ung dung la thong tin rieng tu; khong dua len GitHub hay chia se cong khai.
