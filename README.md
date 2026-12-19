# Sổ Bữa Ăn – Quản lý chế độ dinh dưỡng cá nhân

Sổ Bữa Ăn là ứng dụng máy tính viết bằng Python và Tkinter. Người dùng có thể ghi lại các món đã ăn, lập thực đơn cho từng ngày và theo dõi lượng năng lượng, chất đạm, carbohydrate và chất béo theo khẩu phần.

Ứng dụng có sẵn **565 thực phẩm** và lưu dữ liệu trên máy. Bạn có thể ghi nhật ký, lập thực đơn và xem thống kê khi ngoại tuyến. Chức năng nạp thêm thực phẩm từ web cần kết nối Internet.

## Chức năng chính

| Màn hình | Thao tác |
| --- | --- |
| **Nhật ký** | Ghi, sửa và xóa khẩu phần theo bữa sáng, trưa, tối hoặc bữa phụ. Đặt mục tiêu kcal mỗi ngày và theo dõi tiến độ. |
| **Thực đơn** | Chọn món, điều chỉnh khối lượng, tạo gợi ý theo mục tiêu năng lượng và lưu thực đơn cho từng ngày. |
| **Thực phẩm** | Tra cứu theo mã, tên hoặc nhóm, hỗ trợ tìm tiếng Việt không dấu. Quản trị viên có thể thêm, sửa, xóa và nạp thêm món từ [Chay Việt](https://chayviet.net/duong-chat/thuc-pham/). |
| **Thống kê** | Xem chi tiết từng khẩu phần trong ngày, so sánh năng lượng trên biểu đồ 7 ngày và xuất tổng dinh dưỡng từng ngày ra CSV. |

## Cài đặt và chạy

Dự án đã được kiểm thử trên Windows với Python 3.12 và Tkinter. Mở PowerShell tại thư mục chứa `main.py`, sau đó chạy lần lượt hai lệnh sau.

```powershell
python -m pip install "requests>=2.32,<3" "beautifulsoup4>=4.12,<5" "Pillow>=10"
python main.py
```

Requests và Beautiful Soup dùng để tải và đọc bảng thực phẩm. Pillow dùng để xử lý ảnh đại diện. Sau khi cài thư viện, bạn chỉ cần chạy `python main.py` cho những lần mở tiếp theo.

## Dùng thử lần đầu

1. Chọn **Tạo tài khoản**. Tài khoản đầu tiên trong bộ dữ liệu trên máy có quyền quản trị. Các tài khoản tạo sau có quyền người dùng.
2. Đăng nhập, mở **Nhật ký** và chọn ngày muốn ghi. Bạn có thể nhập ngày theo dạng `DD/MM/YYYY` hoặc `YYYY-MM-DD`.
3. Chọn **Bữa sáng**, nhập `TP001` vào ô **Tìm hoặc chọn món**, nhập `150` vào ô **Gam** rồi bấm **Ghi khẩu phần**.
4. Mở **Thống kê**, chọn nguồn **Nhật ký đã ăn** và bấm **Xem ngày**. Với danh mục ban đầu, 150 g cơm trắng chín cung cấp 195 kcal vì mỗi 100 g chứa 130 kcal.
5. Chọn ngày bắt đầu và bấm **Xem 7 ngày** để xem ngày đó cùng sáu ngày tiếp theo. **Xuất CSV** sử dụng nguồn dữ liệu và khoảng ngày đang chọn.

### Phân biệt nhật ký và thực đơn

**Nhật ký đã ăn** ghi nhận các khẩu phần bạn thực sự ăn. **Thực đơn đã lưu** thể hiện các món dự kiến. Lưu thực đơn không tự động ghi món vào nhật ký. Nếu đã lưu thực đơn nhưng thống kê vẫn hiện 0 kcal, hãy kiểm tra ngày và chuyển mục **Nguồn** sang **Thực đơn đã lưu**.

Gợi ý thực đơn dựa trên mục tiêu kcal. Ứng dụng chưa xét dị ứng thực phẩm hoặc nhu cầu dinh dưỡng riêng của từng người.

## Mã nguồn và phân công

| Thành viên | Tệp phụ trách | Công việc |
| --- | --- | --- |
| Hồ Hoài Ân | [main.py](main.py) | Khởi động ứng dụng, xử lý thao tác người dùng và kết nối các màn hình với dữ liệu. |
| Huỳnh Đăng Vinh | [du_lieu.py](du_lieu.py), [data/thucpham.json](data/thucpham.json) | Xây dựng mô hình dữ liệu, tính dinh dưỡng, đọc ghi JSON và thu thập thực phẩm. |
| Nguyễn Quốc Vũ | [giao_dien.py](giao_dien.py), [ảnh nền](data/nen_dang_nhap.png), [ảnh nền cỡ vừa](data/nen_dang_nhap_vua.png) | Thiết kế biểu mẫu, bảng dữ liệu, biểu đồ và kiểm thử giao diện. |

## Lưu trữ và chia sẻ dữ liệu

Ứng dụng tự tạo các tệp dữ liệu cá nhân trong thư mục `data/` khi bạn sử dụng từng chức năng. Để giữ lịch sử khi cập nhật mã nguồn, hãy đóng ứng dụng và sao lưu thư mục này trước khi thay đổi.

Khi đưa dự án lên GitHub, chỉ chia sẻ ba tệp dùng chung trong `data/` gồm `thucpham.json`, `nen_dang_nhap.png` và `nen_dang_nhap_vua.png`. Giữ `tai_khoan.json`, `bua_an.json`, `muc_tieu.json`, `thuc_don.json` và các bản sao lưu `.bak` trên máy cá nhân.
