"""
FILE MAIN.PY

Mục đích:
- Tạo cửa sổ chính bằng Tkinter.
- Kết nối giao diện với các lớp trong thuc_pham.py.
- Cho phép CRUD, tìm kiếm thực phẩm và tạo thực đơn theo ngày.

Lưu ý:
- Phần đăng nhập trong tai_khoan.py sẽ được nối vào giao diện ở giai đoạn sau.
- Chạy file này để khởi động chương trình.
"""

import os
import tkinter as tk
from datetime import date
from tkinter import messagebox, ttk

from thuc_pham import KhauPhan, MucTieuDinhDuong, QuanLyDinhDuong, ThucPham


# Đường dẫn luôn được tính từ vị trí của file main.py.
# Nhờ vậy chương trình không phụ thuộc vào máy của từng thành viên.
THU_MUC_CHUONG_TRINH = os.path.dirname(os.path.abspath(__file__))
TEP_DU_LIEU = os.path.join(
    THU_MUC_CHUONG_TRINH, "data", "dinh_duong.json"
)


class NutritionGauge(tk.Canvas):
    """
    Custom Widget hiển thị tỷ lệ năng lượng đã dùng.

    Lớp này kế thừa tk.Canvas, minh họa kiến thức kế thừa ở Buổi 6.
    """

    def __init__(self, cua_so_cha):
        super().__init__(
            cua_so_cha,
            width=240,
            height=240,
            bg="white",
            highlightthickness=1,
        )

    def cap_nhat(self, nang_luong, muc_tieu):
        """Vẽ lại đồng hồ khi tổng năng lượng thay đổi."""
        self.delete("all")

        if muc_tieu <= 0:
            ty_le = 0
        else:
            ty_le = min(nang_luong / muc_tieu, 1)

        if nang_luong <= muc_tieu * 1.1:
            mau = "#2e8b57"
        else:
            mau = "#d9534f"

        self.create_oval(30, 30, 210, 210, outline="#dddddd", width=18)
        self.create_arc(
            30,
            30,
            210,
            210,
            start=90,
            extent=-359.9 * ty_le,
            style="arc",
            outline=mau,
            width=18,
        )
        self.create_text(
            120,
            110,
            text=str(round(ty_le * 100)) + "%",
            font=("Arial", 24, "bold"),
            fill=mau,
        )
        self.create_text(
            120,
            140,
            text="Mục tiêu năng lượng",
            font=("Arial", 10),
        )


class UngDungDinhDuong(tk.Tk):
    """Lớp giao diện chính của chương trình."""

    def __init__(self):
        super().__init__()

        self.title("Hệ thống quản lý chế độ dinh dưỡng cá nhân")
        self.geometry("1100x700")
        self.minsize(950, 620)

        # Đối tượng quản lý chứa toàn bộ dữ liệu nghiệp vụ.
        self.quan_ly = QuanLyDinhDuong()

        try:
            self.quan_ly.doc_json(TEP_DU_LIEU)
        except ValueError as loi:
            messagebox.showwarning("Dữ liệu", str(loi))

        self.tao_giao_dien()
        self.lam_moi_bang_thuc_pham()
        self.lam_moi_combobox_thuc_pham()
        self.lam_moi_thuc_don()

        # Khi người dùng đóng cửa sổ, gọi phương thức dong_ung_dung().
        self.protocol("WM_DELETE_WINDOW", self.dong_ung_dung)

    # ================================================================
    # TẠO GIAO DIỆN
    # ================================================================
    def tao_giao_dien(self):
        tieu_de = ttk.Label(
            self,
            text="QUẢN LÝ DINH DƯỠNG CÁ NHÂN",
            font=("Arial", 18, "bold"),
        )
        tieu_de.pack(pady=12)

        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        self.tab_thuc_pham = ttk.Frame(notebook, padding=10)
        self.tab_thuc_don = ttk.Frame(notebook, padding=10)

        notebook.add(self.tab_thuc_pham, text="Thực phẩm")
        notebook.add(self.tab_thuc_don, text="Thực đơn theo ngày")

        self.tao_tab_thuc_pham()
        self.tao_tab_thuc_don()

    def tao_tab_thuc_pham(self):
        """Tạo khu vực CRUD và tìm kiếm thực phẩm."""
        khung_form = ttk.LabelFrame(
            self.tab_thuc_pham,
            text="Thông tin thực phẩm tính trên 100 gam",
            padding=10,
        )
        khung_form.pack(fill="x")

        # StringVar liên kết dữ liệu giữa Entry/Combobox và chương trình.
        self.bien_thuc_pham = {
            "ma": tk.StringVar(),
            "ten": tk.StringVar(),
            "nhom": tk.StringVar(value="Tinh bột"),
            "nang_luong": tk.StringVar(),
            "chat_dam": tk.StringVar(),
            "tinh_bot": tk.StringVar(),
            "chat_beo": tk.StringVar(),
        }

        danh_sach_truong = [
            ("Mã", "ma"),
            ("Tên", "ten"),
            ("Nhóm", "nhom"),
            ("Kcal", "nang_luong"),
            ("Chất đạm", "chat_dam"),
            ("Tinh bột", "tinh_bot"),
            ("Chất béo", "chat_beo"),
        ]

        for cot, (tieu_de, ten_bien) in enumerate(danh_sach_truong):
            ttk.Label(khung_form, text=tieu_de).grid(
                row=0, column=cot, padx=4, sticky="w"
            )

            if ten_bien == "nhom":
                widget = ttk.Combobox(
                    khung_form,
                    textvariable=self.bien_thuc_pham[ten_bien],
                    values=(
                        "Tinh bột",
                        "Chất đạm",
                        "Rau củ",
                        "Trái cây",
                        "Sữa",
                        "Khác",
                    ),
                    width=13,
                )
            else:
                widget = ttk.Entry(
                    khung_form,
                    textvariable=self.bien_thuc_pham[ten_bien],
                    width=14,
                )

            widget.grid(row=1, column=cot, padx=4, pady=4, sticky="ew")
            khung_form.columnconfigure(cot, weight=1)

        khung_nut = ttk.Frame(self.tab_thuc_pham)
        khung_nut.pack(fill="x", pady=8)

        ttk.Button(
            khung_nut, text="Thêm", command=self.them_thuc_pham
        ).pack(side="left", padx=4)
        ttk.Button(
            khung_nut, text="Cập nhật", command=self.cap_nhat_thuc_pham
        ).pack(side="left", padx=4)
        ttk.Button(
            khung_nut, text="Xóa", command=self.xoa_thuc_pham
        ).pack(side="left", padx=4)
        ttk.Button(
            khung_nut, text="Làm mới", command=self.xoa_form_thuc_pham
        ).pack(side="left", padx=4)

        # Tìm kiếm theo mã/tên và lọc theo nhóm là hai tiêu chí khác nhau.
        ttk.Label(khung_nut, text="Tìm mã/tên:").pack(
            side="left", padx=(20, 4)
        )
        self.tu_khoa = tk.StringVar()
        o_tim_kiem = ttk.Entry(khung_nut, textvariable=self.tu_khoa, width=20)
        o_tim_kiem.pack(side="left")
        o_tim_kiem.bind(
            "<KeyRelease>", lambda su_kien: self.lam_moi_bang_thuc_pham()
        )

        ttk.Label(khung_nut, text="Lọc nhóm:").pack(
            side="left", padx=(12, 4)
        )
        self.nhom_loc = tk.StringVar()
        hop_loc = ttk.Combobox(
            khung_nut,
            textvariable=self.nhom_loc,
            values=(
                "",
                "Tinh bột",
                "Chất đạm",
                "Rau củ",
                "Trái cây",
                "Sữa",
                "Khác",
            ),
            state="readonly",
            width=12,
        )
        hop_loc.pack(side="left")
        hop_loc.bind(
            "<<ComboboxSelected>>",
            lambda su_kien: self.lam_moi_bang_thuc_pham(),
        )

        cac_cot = (
            "ma",
            "ten",
            "nhom",
            "kcal",
            "dam",
            "tinh_bot",
            "beo",
        )
        self.bang_thuc_pham = ttk.Treeview(
            self.tab_thuc_pham, columns=cac_cot, show="headings"
        )

        tieu_de_cot = (
            "Mã",
            "Tên",
            "Nhóm",
            "Kcal",
            "Đạm",
            "Tinh bột",
            "Chất béo",
        )
        for ten_cot, tieu_de in zip(cac_cot, tieu_de_cot):
            self.bang_thuc_pham.heading(ten_cot, text=tieu_de)
            self.bang_thuc_pham.column(ten_cot, width=110, anchor="center")

        self.bang_thuc_pham.column("ten", width=180, anchor="w")
        self.bang_thuc_pham.pack(fill="both", expand=True)
        self.bang_thuc_pham.bind(
            "<<TreeviewSelect>>", self.chon_dong_thuc_pham
        )

    def tao_tab_thuc_don(self):
        """Tạo khu vực quản lý khẩu phần theo ngày."""
        khung_form = ttk.LabelFrame(
            self.tab_thuc_don, text="Thêm khẩu phần", padding=10
        )
        khung_form.pack(fill="x")

        self.ngay = tk.StringVar(value=date.today().isoformat())
        self.chon_thuc_pham = tk.StringVar()
        self.khoi_luong = tk.StringVar(value="100")
        self.muc_tieu = tk.StringVar(
            value=str(self.quan_ly.muc_tieu.nang_luong)
        )

        ttk.Label(khung_form, text="Ngày (YYYY-MM-DD)").grid(
            row=0, column=0, padx=5, sticky="w"
        )
        ttk.Entry(khung_form, textvariable=self.ngay).grid(
            row=1, column=0, padx=5, sticky="ew"
        )

        ttk.Label(khung_form, text="Thực phẩm").grid(
            row=0, column=1, padx=5, sticky="w"
        )
        self.combo_thuc_pham = ttk.Combobox(
            khung_form,
            textvariable=self.chon_thuc_pham,
            width=28,
            state="readonly",
        )
        self.combo_thuc_pham.grid(row=1, column=1, padx=5, sticky="ew")

        ttk.Label(khung_form, text="Khối lượng (g)").grid(
            row=0, column=2, padx=5, sticky="w"
        )
        ttk.Entry(khung_form, textvariable=self.khoi_luong).grid(
            row=1, column=2, padx=5, sticky="ew"
        )

        ttk.Label(khung_form, text="Mục tiêu kcal").grid(
            row=0, column=3, padx=5, sticky="w"
        )
        ttk.Entry(khung_form, textvariable=self.muc_tieu).grid(
            row=1, column=3, padx=5, sticky="ew"
        )

        ttk.Button(
            khung_form,
            text="Thêm khẩu phần",
            command=self.them_khau_phan,
        ).grid(row=1, column=4, padx=5)
        ttk.Button(
            khung_form, text="Xem ngày", command=self.lam_moi_thuc_don
        ).grid(row=1, column=5, padx=5)

        for cot in range(4):
            khung_form.columnconfigure(cot, weight=1)

        khung_noi_dung = ttk.Frame(self.tab_thuc_don)
        khung_noi_dung.pack(fill="both", expand=True, pady=10)

        cac_cot = (
            "stt",
            "ma",
            "ten",
            "gram",
            "kcal",
            "dam",
            "tinh_bot",
            "beo",
        )
        self.bang_thuc_don = ttk.Treeview(
            khung_noi_dung, columns=cac_cot, show="headings"
        )
        tieu_de_cot = (
            "STT",
            "Mã",
            "Thực phẩm",
            "Gam",
            "Kcal",
            "Đạm",
            "Tinh bột",
            "Béo",
        )

        for ten_cot, tieu_de in zip(cac_cot, tieu_de_cot):
            self.bang_thuc_don.heading(ten_cot, text=tieu_de)
            self.bang_thuc_don.column(ten_cot, width=80, anchor="center")

        self.bang_thuc_don.column("ten", width=170, anchor="w")
        self.bang_thuc_don.pack(side="left", fill="both", expand=True)

        khung_ben_phai = ttk.Frame(khung_noi_dung, padding=(12, 0))
        khung_ben_phai.pack(side="right", fill="y")

        ttk.Button(
            khung_ben_phai,
            text="Xóa khẩu phần",
            command=self.xoa_khau_phan,
        ).pack(fill="x", pady=4)

        self.tom_tat = ttk.Label(
            khung_ben_phai, text="", justify="left", font=("Arial", 11)
        )
        self.tom_tat.pack(pady=12, anchor="w")

        self.bieu_do = NutritionGauge(khung_ben_phai)
        self.bieu_do.pack()

    # ================================================================
    # CÁC CHỨC NĂNG CRUD THỰC PHẨM
    # ================================================================
    def doc_form_thuc_pham(self):
        """Tạo đối tượng ThucPham từ dữ liệu người dùng nhập trên form."""
        return ThucPham(
            self.bien_thuc_pham["ma"].get(),
            self.bien_thuc_pham["ten"].get(),
            self.bien_thuc_pham["nhom"].get(),
            self.bien_thuc_pham["nang_luong"].get(),
            self.bien_thuc_pham["chat_dam"].get(),
            self.bien_thuc_pham["tinh_bot"].get(),
            self.bien_thuc_pham["chat_beo"].get(),
        )

    def them_thuc_pham(self):
        try:
            thuc_pham = self.doc_form_thuc_pham()
            self.quan_ly.them_thuc_pham(thuc_pham)
            self.sau_khi_thay_doi_thuc_pham()
        except ValueError as loi:
            messagebox.showerror("Dữ liệu không hợp lệ", str(loi))

    def cap_nhat_thuc_pham(self):
        try:
            thuc_pham = self.doc_form_thuc_pham()
            self.quan_ly.cap_nhat_thuc_pham(
                thuc_pham.ma,
                thuc_pham.ten,
                thuc_pham.nhom,
                thuc_pham.nang_luong,
                thuc_pham.chat_dam,
                thuc_pham.tinh_bot,
                thuc_pham.chat_beo,
            )
            self.sau_khi_thay_doi_thuc_pham()
        except (ValueError, KeyError) as loi:
            messagebox.showerror("Không thể cập nhật", str(loi))

    def xoa_thuc_pham(self):
        ma = self.bien_thuc_pham["ma"].get()

        if ma == "":
            messagebox.showinfo("Chọn dữ liệu", "Hãy chọn thực phẩm cần xóa.")
            return

        if not messagebox.askyesno("Xác nhận", "Xóa thực phẩm " + ma + "?"):
            return

        try:
            self.quan_ly.xoa_thuc_pham(ma)
            self.sau_khi_thay_doi_thuc_pham()
        except (ValueError, KeyError) as loi:
            messagebox.showerror("Không thể xóa", str(loi))

    def sau_khi_thay_doi_thuc_pham(self):
        self.xoa_form_thuc_pham()
        self.lam_moi_bang_thuc_pham()
        self.lam_moi_combobox_thuc_pham()

    def xoa_form_thuc_pham(self):
        for bien in self.bien_thuc_pham.values():
            bien.set("")
        self.bien_thuc_pham["nhom"].set("Tinh bột")

    def lam_moi_bang_thuc_pham(self):
        for dong in self.bang_thuc_pham.get_children():
            self.bang_thuc_pham.delete(dong)

        ket_qua = self.quan_ly.tim_thuc_pham(
            self.tu_khoa.get(), self.nhom_loc.get()
        )

        for thuc_pham in ket_qua:
            self.bang_thuc_pham.insert(
                "",
                "end",
                values=(
                    thuc_pham.ma,
                    thuc_pham.ten,
                    thuc_pham.nhom,
                    thuc_pham.nang_luong,
                    thuc_pham.chat_dam,
                    thuc_pham.tinh_bot,
                    thuc_pham.chat_beo,
                ),
            )

    def chon_dong_thuc_pham(self, su_kien=None):
        dong_duoc_chon = self.bang_thuc_pham.selection()
        if len(dong_duoc_chon) == 0:
            return

        gia_tri = self.bang_thuc_pham.item(
            dong_duoc_chon[0], "values"
        )
        danh_sach_bien = list(self.bien_thuc_pham.values())

        for vi_tri in range(len(danh_sach_bien)):
            danh_sach_bien[vi_tri].set(gia_tri[vi_tri])

    # ================================================================
    # CÁC CHỨC NĂNG THỰC ĐƠN
    # ================================================================
    def lam_moi_combobox_thuc_pham(self):
        danh_sach_hien_thi = []
        for thuc_pham in self.quan_ly.tim_thuc_pham():
            danh_sach_hien_thi.append(
                thuc_pham.ma + " - " + thuc_pham.ten
            )

        self.combo_thuc_pham["values"] = danh_sach_hien_thi

        if len(danh_sach_hien_thi) > 0:
            if self.chon_thuc_pham.get() not in danh_sach_hien_thi:
                self.chon_thuc_pham.set(danh_sach_hien_thi[0])

    def them_khau_phan(self):
        try:
            ma = self.chon_thuc_pham.get().split(" - ")[0]
            if ma not in self.quan_ly.thuc_pham:
                raise ValueError("Hãy chọn một thực phẩm.")

            thuc_don = self.quan_ly.lay_hoac_tao_thuc_don(self.ngay.get())
            khau_phan = KhauPhan(
                self.quan_ly.thuc_pham[ma], self.khoi_luong.get()
            )
            thuc_don.them_khau_phan(khau_phan)
            self.lam_moi_thuc_don()
        except (ValueError, KeyError) as loi:
            messagebox.showerror("Không thể thêm", str(loi))

    def xoa_khau_phan(self):
        dong_duoc_chon = self.bang_thuc_don.selection()
        if len(dong_duoc_chon) == 0:
            messagebox.showinfo("Chọn dữ liệu", "Hãy chọn khẩu phần cần xóa.")
            return

        gia_tri = self.bang_thuc_don.item(
            dong_duoc_chon[0], "values"
        )
        vi_tri = int(gia_tri[0]) - 1

        try:
            thuc_don = self.quan_ly.lay_hoac_tao_thuc_don(self.ngay.get())
            thuc_don.xoa_khau_phan(vi_tri)
            self.lam_moi_thuc_don()
        except (ValueError, IndexError) as loi:
            messagebox.showerror("Không thể xóa", str(loi))

    def lam_moi_thuc_don(self):
        try:
            thuc_don = self.quan_ly.lay_hoac_tao_thuc_don(self.ngay.get())
            muc_tieu_kcal = float(self.muc_tieu.get())
            if muc_tieu_kcal <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror(
                "Dữ liệu không hợp lệ",
                "Ngày hoặc mục tiêu kcal không hợp lệ.",
            )
            return

        for dong in self.bang_thuc_don.get_children():
            self.bang_thuc_don.delete(dong)

        for stt, khau_phan in enumerate(
            thuc_don.danh_sach_khau_phan, start=1
        ):
            dinh_duong = khau_phan.tinh_dinh_duong()
            self.bang_thuc_don.insert(
                "",
                "end",
                values=(
                    stt,
                    khau_phan.thuc_pham.ma,
                    khau_phan.thuc_pham.ten,
                    khau_phan.khoi_luong,
                    dinh_duong["nang_luong"],
                    dinh_duong["chat_dam"],
                    dinh_duong["tinh_bot"],
                    dinh_duong["chat_beo"],
                ),
            )

        tong = thuc_don.tong_dinh_duong()

        self.quan_ly.muc_tieu = MucTieuDinhDuong(
            muc_tieu_kcal,
            self.quan_ly.muc_tieu.chat_dam,
            self.quan_ly.muc_tieu.tinh_bot,
            self.quan_ly.muc_tieu.chat_beo,
        )
        danh_gia = self.quan_ly.muc_tieu.danh_gia(tong)

        noi_dung_tom_tat = (
            "Tổng năng lượng: "
            + str(tong["nang_luong"])
            + " kcal\nChất đạm: "
            + str(tong["chat_dam"])
            + " g\nTinh bột: "
            + str(tong["tinh_bot"])
            + " g\nChất béo: "
            + str(tong["chat_beo"])
            + " g\nĐánh giá: "
            + danh_gia["nang_luong"]
        )
        self.tom_tat.config(text=noi_dung_tom_tat)
        self.bieu_do.cap_nhat(tong["nang_luong"], muc_tieu_kcal)

    # ================================================================
    # LƯU DỮ LIỆU VÀ THOÁT
    # ================================================================
    def dong_ung_dung(self):
        if not messagebox.askyesno(
            "Thoát", "Lưu dữ liệu và thoát ứng dụng?"
        ):
            return

        try:
            self.quan_ly.luu_json(TEP_DU_LIEU)
        except OSError as loi:
            messagebox.showerror("Không thể lưu", str(loi))
            return

        self.destroy()


if __name__ == "__main__":
    ung_dung = UngDungDinhDuong()
    ung_dung.mainloop()

