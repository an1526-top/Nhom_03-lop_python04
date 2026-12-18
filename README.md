# HỆ THỐNG QUẢN LÝ HỌC BỔNG – PYTHON GUI

## 1. Yêu cầu
- Windows 10/11 hoặc hệ điều hành hỗ trợ Tkinter.
- Python 3.10 trở lên (khuyến nghị Python 3.12/3.13).
- Không cần cài thư viện ngoài; Tkinter thường được tích hợp cùng Python trên Windows.

## 2. Chạy chương trình
1. Giải nén toàn bộ file ZIP.
2. Mở thư mục `quan_ly_hoc_bong` trong VS Code.
3. Chạy `main.py` bằng nút **Run Python File**, hoặc chạy `run.bat` trên Windows.
4. Ứng dụng mở thành cửa sổ riêng.

## 3. Tài khoản Admin mặc định
- Tên đăng nhập: `Admin`
- Mật khẩu: `Admin123`

Admin không cần đăng ký tài khoản. Chỉ tài khoản Admin cố định này mới truy cập được phân hệ quản trị. Tên đăng nhập không phân biệt chữ hoa/chữ thường.

## 4. Đăng ký sinh viên
Sinh viên chọn **Đăng ký tài khoản sinh viên**, nhập họ tên, MSSV, tên đăng nhập và mật khẩu. Hệ thống chỉ cho phép tạo tài khoản sinh viên; không có lựa chọn tự đăng ký Admin. Mật khẩu sinh viên được băm trước khi lưu vào JSON.

## 5. Chức năng
### Sinh viên
- Xem danh sách và điều kiện các học bổng.
- Kiểm tra học bổng phù hợp với GPA.
- Gửi hồ sơ đăng ký, đính kèm minh chứng (PDF/PNG/JPG), xem trạng thái và hủy hồ sơ đang chờ.
- Xem ScoreMeter minh họa điểm xét và đổi mật khẩu trong mục Tài khoản.
- Nhận thông báo khi Admin xét duyệt.

### Admin
- Dashboard tổng quan.
- Thêm, sửa, xóa, đóng/mở học bổng.
- Phân loại học bổng.
- Lọc hồ sơ theo mã học bổng, trạng thái và điều kiện; xem điểm xét bằng Progressbar/ScoreMeter; duyệt/từ chối hồ sơ; duyệt tự động theo điểm xét trọng số và số suất.
- Thống kê, biểu đồ trạng thái hồ sơ và xuất danh sách trúng tuyển CSV.

## 6. Khởi chạy từ đầu (V4)
Bản ZIP V4 không có học bổng, tài khoản sinh viên, hồ sơ hay thông báo chạy thử. Admin đăng nhập bằng tài khoản mặc định, tạo học bổng thuộc một trong bốn nhóm, sau đó sinh viên đăng ký tài khoản và nộp hồ sơ. Không chép lại thư mục data cũ nếu muốn chạy từ đầu.

## 7. Dữ liệu
Dữ liệu lưu trong thư mục `data/`:
- `users.json`: tài khoản sinh viên.
- `scholarships.json`: danh mục học bổng do Admin thêm.
- `applications.json`: hồ sơ đăng ký.
- `notifications.json`: thông báo kết quả.

Không xóa các file JSON nếu muốn giữ dữ liệu. Bản ZIP hiện tại giữ nguyên các bảng JSON từ bản nguồn trước.

## 8. Quy tắc nghiệp vụ
- GPA dùng thang 0-10.
- Không thể nộp nếu học bổng đóng, hết hạn, hết suất hoặc GPA chưa đạt.
- Không cho nộp trùng hồ sơ cho cùng học bổng khi hồ sơ cũ chưa bị từ chối.
- Chỉ hồ sơ Chờ duyệt mới được xét duyệt hoặc hủy.
- Duyệt hồ sơ tự động cập nhật số suất đã cấp. Điểm xét mặc định dùng GPA 70% và ĐRL 30%; nhóm học bổng tài năng/năng khiếu/thể thao/văn nghệ dùng GPA 50% và ĐRL 50%.
- Đây là ứng dụng desktop phục vụ học tập; dữ liệu mẫu và tài khoản Admin cố định chỉ phù hợp môi trường demo, không dùng làm hệ thống triển khai thật.


## Khôi phục mật khẩu bằng OTP gửi email thật

1. Trên máy quản trị chạy CAU_HINH_EMAIL.bat. Dùng tài khoản Gmail riêng để gửi thư; bật xác minh hai bước và tạo mật khẩu ứng dụng tại https://myaccount.google.com/apppasswords.
2. Nhập địa chỉ Gmail gửi thư và mật khẩu ứng dụng 16 ký tự vào cửa sổ cấu hình (không nhập mật khẩu đăng nhập Gmail). Chương trình kiểm tra SMTP và lưu mật khẩu trong kho xác thực của hệ điều hành; source không chứa mật khẩu.
3. Chạy main.py như bình thường. Sinh viên vào Quên mật khẩu, nhập email đã đăng ký, nhấn Gửi mã OTP.
4. Kiểm tra hộp thư đến/Spam, nhập mã OTP rồi nhập và xác nhận mật khẩu mới. OTP có hiệu lực 5 phút, tối đa 5 lần thử, một lần sử dụng và có giới hạn gửi lại 60 giây.
5. Cần mạng Internet. Nếu Google không cho phép mật khẩu ứng dụng đối với tài khoản trường/tổ chức, dùng tài khoản Gmail riêng được phép. Không đăng mật khẩu ứng dụng lên GitHub.
6. Cấu hình được lưu riêng trên từng máy; có thể chạy lại CAU_HINH_EMAIL.bat nếu cần đổi tài khoản gửi. Tài khoản Admin mẫu cố định không hỗ trợ OTP.


## Bản nâng cấp giao diện và phân loại
- Trang chủ sinh viên và tổng quan Admin hiển thị dữ liệu JSON thực tế. Đề xuất dùng GPA/ĐRL nhập trong phiên hoặc hồ sơ gần nhất; khi chưa có điểm, yêu cầu nhập thay vì đoán.
- Admin chỉ chọn một trong bốn nhóm học bổng. Dữ liệu cũ được tự ánh xạ vào bốn nhóm khi đọc.
- Minh chứng mới được sao chép vào `data/evidence/`; giữ thư mục này khi chuyển máy. Tệp cũ không có trong ZIP không thể khôi phục.
- Xem minh chứng bằng trình xem mặc định; để xem ảnh và zoom ngay trong ứng dụng, cài tùy chọn `python -m pip install Pillow`. PDF mở bằng trình đọc mặc định.
- OTP được gửi đến email đã đăng ký; không hiển thị mã trên giao diện. Email phải được sở hữu và kiểm tra bởi sinh viên.
- Chạy `run.bat` trên Windows hoặc `python main.py`. Các chức năng cơ bản chạy bằng thư viện chuẩn. QR ảnh/PDF và cấu hình Gmail cần thư viện bổ sung.

## Cập nhật giao diện lần 2

- Trang chủ sinh viên và tổng quan Admin có thanh cuộn dọc; trang xét duyệt và báo cáo dành riêng vùng nút cuối trang. Báo cáo tự căn lại biểu đồ khi đổi chiều rộng.
- Cửa sổ thêm/sửa học bổng chỉ chọn nhóm.
- Trang thông báo hiển thị thông tin học bổng hiện có, hồ sơ, ngày nộp, điều kiện và kết quả; mở chi tiết hồ sơ trực tiếp. Lý do từ chối chỉ có nếu thông báo gốc chứa lý do, không tự suy đoán.
- Đã chạy 10 bài kiểm thử cũ và kiểm tra GUI trên Linux/Xvfb ở 1100×600; chưa kiểm thử trên Windows thực tế.
- Nếu đã nhập dữ liệu mới trên máy của bạn, hãy sao lưu và giữ lại thư mục `data` đang sử dụng (bao gồm thư mục minh chứng nếu có) khi cập nhật mã nguồn. ZIP này chứa dữ liệu của ZIP phiên bản trước, không chứa các thay đổi trên máy bạn.

## Cập nhật V3
- Ẩn thông tin tài khoản quản trị trên màn hình chào mừng, không đổi tài khoản.
- Phân loại học bổng: Tổng số suất là `total_slots` của từng học bổng.
- Hồ sơ mới bắt buộc đính kèm minh chứng PDF/PNG/JPG/JPEG; hồ sơ cũ giữ nguyên.

## Cập nhật V4
- Chỉ hiển thị tên và nhóm học bổng; mỗi học bổng có một dòng phân loại, kể cả học bổng trùng tên.
- Giữ trường category nội bộ để tương thích dữ liệu V3 và công thức điểm xét cũ; không có trường loại học bổng trên giao diện. Học bổng mới thuộc nhóm tài năng và nghiên cứu dùng trọng số 50/50 như cơ chế V3 khi chọn nhóm này.
- Giữ 10 học bổng và tài khoản sinh viên có trong ZIP V3. Chỉ xóa hồ sơ đăng ký, thông báo xét duyệt và đặt số suất đã cấp về 0. Tài khoản Admin mặc định vẫn hoạt động.

## Giấy chứng nhận đạt học bổng (QR mở ảnh)

1. Chạy CAI_THU_VIEN_PDF.bat một lần để cài Pillow và ReportLab (hoặc python -m pip install -r requirements.txt).
2. Chạy main.py. Sinh viên chọn hồ sơ Đã duyệt trong Hồ sơ của tôi, nhấn Cấp giấy chứng nhận.
3. Điện thoại và máy tính phải cùng mạng Wi-Fi/mạng nội bộ. Giữ cửa sổ chứng nhận mở và quét QR. Trình duyệt điện thoại sẽ mở trực tiếp ảnh PNG chứng nhận.
4. Nếu Windows hỏi quyền tường lửa, chỉ cho phép trên mạng riêng (Private). Một số mạng Wi-Fi công cộng hoặc mạng khách chặn kết nối giữa thiết bị; khi đó dùng cùng mạng riêng/điểm phát Wi-Fi, không tắt tường lửa.
5. Có thể mở ảnh trên trình duyệt máy tính, lưu ảnh PNG, PDF và mã QR riêng. Ảnh và PDF chứng nhận không in mã QR. Liên kết QR có token ngẫu nhiên, chỉ chia sẻ một ảnh trong phiên hiện tại; hết hiệu lực khi đóng cửa sổ. Không đưa dữ liệu ra Internet.
6. Mã chứng nhận và ngày cấp được lưu ổn định trong data/certificates.json. Bản chứng nhận phục vụ đồ án, không có chữ ký/con dấu chính thức.


## Kiểm tra MSSV, ngân sách và yêu cầu minh chứng

- MSSV mới phải đúng mẫu SV + 3 chữ số, ví dụ SV001. Dữ liệu tài khoản/hồ sơ cũ được giữ nguyên; tài khoản có MSSV cũ không đúng mẫu không thể nộp hồ sơ mới bằng mã đó.
- Tổng ngân sách = tổng số suất × giá trị mỗi suất hiện hành. Suất đã cấp/Tổng = số hồ sơ đã duyệt / tổng số suất. Ngân sách khả dụng = (tổng số suất - số hồ sơ đã duyệt của đúng mã học bổng) × giá trị mỗi suất hiện hành. Chờ duyệt và từ chối không trừ ngân sách. Thay đổi giá trị mỗi suất sẽ tính lại theo giá trị hiện hành, vì dữ liệu cũ không lưu giá trị riêng tại thời điểm duyệt.
- Danh sách học bổng và thẻ đăng ký đều yêu cầu minh chứng kết quả học tập và rèn luyện. Học bổng tài năng/nghiên cứu, vượt khó, hỗ trợ và nữ sinh STEM yêu cầu kèm ảnh giấy chứng nhận tương ứng (ít nhất một ảnh PNG/JPG/JPEG).
- Nội dung giấy chứng nhận phải do quản trị viên kiểm tra thủ công. Hệ thống không dùng OCR hay tự xác minh tính thật của minh chứng.
