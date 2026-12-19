"""Hồ Hoài Ân phụ trách khởi động ứng dụng và xử lý thao tác trên từng màn hình."""

import sys
sys.dont_write_bytecode = True

import queue
import threading
import tkinter as tk
from datetime import date, timedelta
from tkinter import filedialog, font, ttk

from du_lieu import BuaAn, KhauPhan, LOAI_BUA, MaThucPhamTrung, QuanLy, chuan_hoa_ngay, tai_bang_thuc_pham
from giao_dien import (
    CHU, FONT, MAT, NEN_HO_SO, VIEN, AnhDaiDien, HopThoai, KhungDangNhap,
    ThanhTienDo, ThongBao, VongNangLuong, cai_giao_dien, dpi_windows, nap_anh_dai_dien,
    nhan_tu_xuong_dong, nut_hien_mat_khau, tao_bang, tao_bang_khau_phan,
    tao_form_khau_phan, ve_bieu_do,
)


class UngDung:
    """Tạo giao diện Tkinter và kết nối các thao tác với lớp quản lý."""
    def __init__(self, root, quan_ly=None):
        self.root = root
        self.dung_tai = None
        self.ql = quan_ly if quan_ly is not None else QuanLy()
        root.title("Quản lý chế độ dinh dưỡng cá nhân")
        rong_man_hinh, cao_man_hinh = root.winfo_screenwidth(), root.winfo_screenheight()
        # Chừa chỗ cho tiêu đề, thanh tác vụ và ít nhất một dòng trong bảng.
        dpi = min(root.winfo_fpixels("1i"), (rong_man_hinh - 32) / 8, (cao_man_hinh - 100) / 5.5)
        root.tk.call("tk", "scaling", dpi / 72)
        he_so = max(1, dpi / 144)
        rong = min(round(1240 * he_so), rong_man_hinh - 32)
        cao = min(round(810 * he_so), cao_man_hinh - 100)
        root.geometry(f"{rong}x{cao}")
        root.minsize(min(max(950, round(8 * dpi)), rong), min(max(680, round(5.5 * dpi)), cao))
        cai_giao_dien(root)
        self.thong_bao = ThongBao(root)
        root.protocol("WM_DELETE_WINDOW", self.thoat)
        self.dang_nhap()

    def xoa_man_hinh(self):
        """Xóa các thành phần của màn hình hiện tại trước khi chuyển trang."""
        if getattr(self, "dung_tai", None):
            self.dung_tai.set()
            self.dung_tai = None
        for widget in self.root.winfo_children():
            widget.destroy()

    def bao_loi(self, ham, *tham_so):
        """Thực hiện thao tác và hiển thị thông báo nếu gặp lỗi đã dự kiến."""
        try:
            ham(*tham_so)
        except (ValueError, OSError, KeyError) as loi:
            self.thong_bao.hien("Không thể thực hiện", str(loi), loi=True)

    def thoat(self):
        """Xác nhận và đóng ứng dụng sau khi kiểm tra thực đơn chưa lưu."""
        if not self.kiem_tra_thuc_don_chua_luu():
            return
        if self.thong_bao.hien("Thoát ứng dụng", "Bạn muốn thoát ứng dụng?", nut="Thoát"):
            self.root.destroy()

    # --- Đăng nhập và tài khoản ---

    def dang_nhap(self, ten_co_san="", thong_bao=""):
        """Mở trang chính khi tên đăng nhập và mật khẩu hợp lệ."""
        self.xoa_man_hinh()
        self.thuc_don_chua_luu = False
        self.muc_thuc_don = []
        nen = KhungDangNhap(self.root)
        nen.place(x=0, y=0, relwidth=1, relheight=1)

        def xu_ly(ten, mat_khau):
            if self.ql.dang_nhap(ten, mat_khau):
                self.giao_dien()
            else:
                nen.bao_sai_mat_khau()

        nen.tao_form(lambda ten, mk: self.bao_loi(xu_ly, ten, mk), self.dang_ky,
                     not self.ql.tai_khoan, ten_co_san, thong_bao)

    def dang_ky(self):
        """Tạo tài khoản từ biểu mẫu dùng chung của ứng dụng."""
        cua_so = HopThoai(self.root, "Tạo tài khoản")
        ten = cua_so.truong_tai_khoan(0, "Tên đăng nhập")
        ttk.Label(cua_so.noi_dung, text="3–30 ký tự gồm chữ không dấu, số hoặc _",
                  style="CardMuted.TLabel").grid(row=1, column=1, sticky="w", pady=(0, 6))
        email = cua_so.truong_tai_khoan(2, "Email")
        mat_khau = cua_so.truong_tai_khoan(3, "Mật khẩu", mat_khau=True)
        ttk.Label(cua_so.noi_dung, text="Ít nhất 6 ký tự",
                  style="CardMuted.TLabel").grid(row=4, column=1, sticky="w")
        nut_hien_mat_khau(cua_so.noi_dung, mat_khau).grid(row=5, column=1, sticky="w", pady=(5, 0))

        def luu():
            try:
                self.ql.dang_ky(ten.get(), mat_khau.get(), email.get(), admin=not self.ql.tai_khoan)
            except (ValueError, OSError) as loi:
                cua_so.hien_loi(loi)
                return
            ten_moi = ten.get().strip()
            cua_so.destroy()
            self.dang_nhap(ten_co_san=ten_moi, thong_bao="Đã tạo tài khoản. Hãy nhập mật khẩu để đăng nhập.")

        cua_so.dat_nut("Tạo tài khoản", luu)
        ten.bind("<Return>", lambda event: email.focus_set())
        email.bind("<Return>", lambda event: mat_khau.focus_set())
        mat_khau.bind("<Return>", lambda event: luu())
        cua_so.mo(ten)

    def giao_dien(self):
        """Tạo menu và các trang chính sau khi đăng nhập."""
        self.xoa_man_hinh()
        co_thuong_hieu = font.Font(root=self.root, family=FONT, size=17, weight="bold")
        co_vai_tro = font.Font(root=self.root, family=FONT, size=9)
        co_anh = 38
        vai_tro = "Quản trị viên" if self.ql.nguoi_dung["vai_tro"] == "admin" else "Người dùng"
        rong_thanh_ben = max(198, co_thuong_hieu.measure("Sổ Bữa Ăn") + 32,
                             co_vai_tro.measure(vai_tro) + co_anh + 62)
        thanh_ben = ttk.Frame(self.root, padding=(15, 22), style="Sidebar.TFrame", width=rong_thanh_ben)
        thanh_ben.pack(side="left", fill="y")
        thanh_ben.pack_propagate(False)
        ttk.Label(thanh_ben, text="Sổ Bữa Ăn", style="Brand.TLabel").pack(anchor="w", pady=(0, 27))
        tai_khoan = tk.Menu(thanh_ben, tearoff=False, font=(FONT, 10),
                            background=MAT, foreground=CHU, activebackground=VIEN, activeforeground=CHU)
        tai_khoan.add_command(label="Hồ sơ của tôi", command=self.ho_so_ca_nhan)
        tai_khoan.add_command(label="Đổi mật khẩu", command=self.doi_mat_khau)
        if self.ql.nguoi_dung["vai_tro"] == "admin":
            tai_khoan.add_command(label="Quản lý tài khoản", command=lambda: self.bao_loi(self.quan_ly_tai_khoan))
        tai_khoan.add_command(label="Đăng xuất", command=self.dang_xuat)
        tai_khoan.add_separator()
        tai_khoan.add_command(label="Thoát", command=self.thoat)
        ho_so = ttk.Frame(thanh_ben, style="Profile.TFrame", padding=(10, 10, 10, 5))
        ho_so.pack(side="bottom", fill="x")
        thong_tin = ttk.Frame(ho_so, style="Profile.TFrame")
        thong_tin.pack(fill="x", pady=(1, 5))
        self.anh_ho_so = AnhDaiDien(thong_tin, co=co_anh, nen=NEN_HO_SO)
        self.anh_ho_so.pack(side="left", padx=(0, 8))
        noi_dung = ttk.Frame(thong_tin, style="Profile.TFrame")
        noi_dung.pack(side="left", fill="x", expand=True)
        self.ten_ho_so = ttk.Label(noi_dung, style="ProfileName.TLabel",
                                  wraplength=rong_thanh_ben - co_anh - 58)
        self.ten_ho_so.pack(anchor="w")
        ttk.Label(noi_dung, text=vai_tro, style="ProfileRole.TLabel").pack(anchor="w")
        ttk.Menubutton(ho_so, text="Tài khoản", menu=tai_khoan, style="Profile.TMenubutton").pack(fill="x")
        self.cap_nhat_ho_so()

        tabs = ttk.Notebook(self.root, style="App.TNotebook")
        self.tabs = tabs
        tabs.pack(side="left", fill="both", expand=True)
        self.tab_bua = ttk.Frame(tabs, padding=(22, 16))
        self.tab_tp = ttk.Frame(tabs, padding=(22, 16))
        self.tab_thuc_don = ttk.Frame(tabs, padding=(22, 16))
        self.tab_tk = ttk.Frame(tabs, padding=(22, 16))
        self.nut_trang = {}
        for trang, ten in ((self.tab_bua, "Nhật ký"), (self.tab_thuc_don, "Thực đơn"),
                           (self.tab_tp, "Thực phẩm"), (self.tab_tk, "Thống kê")):
            tabs.add(trang, text=ten)
            nut = ttk.Button(thanh_ben, text=ten, style="Nav.TButton",
                             command=lambda dich=trang: tabs.select(dich))
            nut.pack(fill="x", pady=3)
            self.nut_trang[str(trang)] = nut
        self.tao_tab_thuc_pham()
        self.tao_tab_bua_an()
        self.tao_tab_thuc_don()
        self.tai_thuc_pham()
        self.tao_tab_thong_ke()
        tabs.bind("<<NotebookTabChanged>>", self.khi_doi_tab)
        self.khi_doi_tab()

    def cap_nhat_ho_so(self):
        tk_hien_tai = self.ql.nguoi_dung
        ten = tk_hien_tai.get("ten_hien_thi") or tk_hien_tai["ten"]
        self.ten_ho_so.configure(text=ten)
        self.anh_ho_so.cap_nhat(tk_hien_tai.get("anh_dai_dien"), ten)

    def ho_so_ca_nhan(self):
        """Cho người dùng cập nhật hồ sơ và chọn ảnh đại diện của chính mình."""
        tk_hien_tai = self.ql.nguoi_dung
        cua_so = HopThoai(self.root, "Hồ sơ của tôi")
        noi_dung = cua_so.noi_dung
        anh = tk_hien_tai.get("anh_dai_dien", "")
        xem_truoc = AnhDaiDien(noi_dung)
        xem_truoc.grid(row=0, column=0, pady=(0, 12), sticky="w")
        xem_truoc.cap_nhat(anh, tk_hien_tai["ten"])
        thao_tac_anh = ttk.Frame(noi_dung, style="Card.TFrame")
        thao_tac_anh.grid(row=0, column=1, sticky="w", pady=(0, 12))

        def chon_anh():
            nonlocal anh
            duong_dan = filedialog.askopenfilename(parent=cua_so, title="Chọn ảnh đại diện",
                                                   filetypes=[("Ảnh", "*.png *.jpg *.jpeg *.webp")])
            if not duong_dan:
                return
            try:
                anh = nap_anh_dai_dien(duong_dan)
            except ValueError as loi:
                cua_so.hien_loi(loi)
                return
            cua_so.loi.pack_forget()
            xem_truoc.cap_nhat(anh, ten.get().strip() or tk_hien_tai["ten"])

        def bo_anh():
            nonlocal anh
            anh = ""
            xem_truoc.cap_nhat(anh, ten.get().strip() or tk_hien_tai["ten"])

        ttk.Button(thao_tac_anh, text="Chọn ảnh", command=chon_anh).pack(side="left")
        ttk.Button(thao_tac_anh, text="Bỏ ảnh", command=bo_anh).pack(side="left", padx=(6, 0))
        ttk.Label(noi_dung, text="Tên đăng nhập", style="Card.TLabel").grid(row=1, column=0, sticky="w", pady=5)
        ttk.Label(noi_dung, text=tk_hien_tai["ten"], style="CardMuted.TLabel").grid(row=1, column=1, sticky="w")
        ten = cua_so.them_truong(2, "Tên hiển thị", gia_tri=tk_hien_tai.get("ten_hien_thi", ""), width=30)
        email = cua_so.them_truong(3, "Email", gia_tri=tk_hien_tai["email"], width=30)

        def luu():
            try:
                self.ql.luu_ho_so(ten.get(), email.get(), anh)
            except (ValueError, OSError) as loi:
                cua_so.hien_loi(loi)
                return
            self.cap_nhat_ho_so()
            cua_so.destroy()

        cua_so.dat_nut("Lưu hồ sơ", luu)
        cua_so.mo(ten)

    def quan_ly_tai_khoan(self):
        """Danh sách tài khoản và biểu mẫu đặt lại mật khẩu dành cho quản trị viên."""
        danh_sach = self.ql.danh_sach_tai_khoan()
        cua_so = HopThoai(self.root, "Quản lý tài khoản")
        noi_dung = cua_so.noi_dung
        khung_bang = ttk.Frame(noi_dung, style="Card.TFrame")
        khung_bang.grid(row=0, column=0, columnspan=2, sticky="nsew", pady=(0, 10))
        bang = tao_bang(khung_bang, [
            ("ten", "Tên đăng nhập", 170), ("email", "Email", 260), ("vai_tro", "Vai trò", 145),
        ], chon="browse", cao=5)
        for i, (ten, email, vai_tro) in enumerate(danh_sach):
            bang.insert("", "end", iid=ten, values=(ten, email, "Quản trị viên" if vai_tro == "admin" else "Người dùng"),
                        tags=("xen_ke",) if i % 2 else ())

        cu = cua_so.them_truong(1, "Mật khẩu của quản trị viên", width=26, show="•")
        moi = cua_so.them_truong(2, "Mật khẩu mới cho người dùng", width=26, show="•")
        nhap_lai = cua_so.them_truong(3, "Nhập lại mật khẩu mới", width=26, show="•")
        nut_hien_mat_khau(noi_dung, cu, moi, nhap_lai).grid(row=4, column=1, sticky="w")

        def luu():
            try:
                if not bang.selection():
                    raise ValueError("Hãy chọn người dùng trong bảng.")
                if moi.get() != nhap_lai.get():
                    raise ValueError("Mật khẩu mới nhập lại chưa khớp.")
                self.ql.dat_lai_mat_khau(bang.selection()[0], cu.get(), moi.get())
            except (ValueError, OSError) as loi:
                cua_so.hien_loi(loi)
                return
            cua_so.destroy()
            self.thong_bao.hien("Quản lý tài khoản", "Đã đặt lại mật khẩu cho người dùng.")

        cua_so.dat_nut("Đặt lại mật khẩu", luu)
        cua_so.mo(bang)

    def khi_doi_tab(self, event=None):
        """Cập nhật số liệu khi người dùng chuyển sang trang thực đơn hoặc thống kê."""
        dang_chon = self.tabs.select()
        for trang, nut in self.nut_trang.items():
            nut.configure(style="Current.Nav.TButton" if trang == dang_chon else "Nav.TButton")
        if dang_chon == str(self.tab_tk):
            self.bao_loi(self.tai_thong_ke, self.so_ngay_tk)
        elif dang_chon == str(self.tab_thuc_don):
            self.hien_thuc_don()

    def dang_xuat(self):
        """Xác nhận đăng xuất và trở về màn hình đăng nhập."""
        if not self.kiem_tra_thuc_don_chua_luu():
            return
        if self.thong_bao.hien("Đăng xuất", "Bạn muốn đăng xuất?", nut="Đăng xuất"):
            self.ql.nguoi_dung = None
            self.root.config(menu="")
            self.dang_nhap()

    def doi_mat_khau(self):
        """Đổi mật khẩu trong một biểu mẫu có thông báo lỗi tại chỗ."""
        cua_so = HopThoai(self.root, "Đổi mật khẩu")
        cu = cua_so.them_truong(0, "Mật khẩu hiện tại", width=28, show="•")
        moi = cua_so.them_truong(1, "Mật khẩu mới", width=28, show="•")
        nhap_lai = cua_so.them_truong(2, "Nhập lại mật khẩu mới", width=28, show="•")
        nut_hien_mat_khau(cua_so.noi_dung, cu, moi, nhap_lai).grid(row=3, column=1, sticky="w")

        def luu():
            try:
                if moi.get() != nhap_lai.get():
                    raise ValueError("Mật khẩu mới nhập lại chưa khớp.")
                self.ql.doi_mat_khau(cu.get(), moi.get())
            except (ValueError, OSError) as loi:
                cua_so.hien_loi(loi)
                return
            cua_so.destroy()
            self.thong_bao.hien("Đổi mật khẩu", "Đã lưu mật khẩu mới.")

        cua_so.dat_nut("Lưu mật khẩu", luu)
        nhap_lai.bind("<Return>", lambda event: luu())
        cua_so.mo(cu)

    # --- Danh mục thực phẩm ---

    def tao_tab_thuc_pham(self):
        """Tạo bảng danh mục thực phẩm và các nút quản lý."""
        ttk.Label(self.tab_tp, text="Danh mục thực phẩm", style="Title.TLabel").pack(anchor="w")
        mo_ta = ttk.Label(self.tab_tp, text="Giá trị trên 100 g phần ăn được · Đạm, Carb và Béo tính bằng gam",
                          style="Muted.TLabel")
        mo_ta.pack(anchor="w", pady=(0, 10))
        nhan_tu_xuong_dong(mo_ta, self.tab_tp, le=44)
        tren = ttk.Frame(self.tab_tp)
        tren.pack(fill="x")
        ttk.Label(tren, text="Tìm theo").pack(side="left")
        self.tieu_chi_tim = ttk.Combobox(tren, values=("Tất cả", "Mã", "Tên", "Nhóm"),
                                         state="readonly", width=8)
        self.tieu_chi_tim.current(0)
        self.tieu_chi_tim.pack(side="left", padx=(6, 0))
        self.tieu_chi_tim.bind("<<ComboboxSelected>>", self.hien_ket_qua_tim)
        self.tim = ttk.Entry(tren, width=12)
        self.tim.pack(side="left", padx=6, fill="x", expand=True)
        self.tim.bind("<KeyRelease>", self.hien_ket_qua_tim)
        ttk.Button(tren, text="Làm mới", command=lambda: self.bao_loi(self.doc_lai_danh_muc)).pack(side="left")
        self.dem_thuc_pham = ttk.Label(tren, style="Muted.TLabel")
        self.dem_thuc_pham.pack(side="right")
        khung_bang = ttk.Frame(self.tab_tp)
        khung_bang.pack(fill="both", expand=True, pady=10)
        self.bang_tp = tao_bang(khung_bang, [
            ("ma", "Mã", 72), ("ten", "Tên thực phẩm", 172), ("nhom", "Nhóm", 110),
            ("nang_luong", "Calo (kcal)", 83), ("protein", "Đạm", 66),
            ("carbohydrate", "Carb", 66), ("chat_beo", "Béo", 61), ("don_vi", "Đơn vị", 62),
        ], chon="browse")
        nut = ttk.Frame(self.tab_tp)
        nut.pack(fill="x", before=khung_bang)
        if self.ql.nguoi_dung["vai_tro"] == "admin":
            thao_tac = [
                ("Thêm", lambda: self.form_thuc_pham(False)),
                ("Sửa", lambda: self.form_thuc_pham(True)),
                ("Xóa", self.xoa_thuc_pham),
                ("Nạp danh mục", self.nap_danh_muc),
            ]
            for t, ham in thao_tac:
                mau = "Accent.TButton" if t == "Nạp danh mục" else "TButton"
                nut_lenh = ttk.Button(nut, text=t, command=ham, style=mau)
                nut_lenh.pack(side="left", padx=(0, 6))
                if t == "Nạp danh mục":
                    self.nut_nap = nut_lenh

    def tai_thuc_pham(self):
        """Cập nhật cả ba trang khi danh mục thay đổi."""
        self.hien_ket_qua_tim()
        self.cap_nhat_nhom_bua_an()
        self.cap_nhat_nhom_thuc_don()

    def hien_ket_qua_tim(self, event=None):
        """Chỉ lọc bảng thực phẩm khi người dùng tìm kiếm."""
        self.bang_tp.delete(*self.bang_tp.get_children())
        tu = self.tim.get().strip()
        danh_sach = self.ql.tim_thuc_pham(tu, self.tieu_chi_tim.get())
        for i, tp in enumerate(danh_sach):
            self.bang_tp.insert("", "end", iid=tp["ma"], values=[tp[k] for k in self.bang_tp["columns"]],
                                tags=("xen_ke",) if i % 2 else ())
        so_ket_qua = len(danh_sach)
        self.dem_thuc_pham.configure(text=f"{so_ket_qua}/{len(self.ql.thuc_pham)} thực phẩm" if tu
                                     else f"{so_ket_qua} thực phẩm")

    def doc_lai_danh_muc(self):
        """Cập nhật danh mục trên giao diện từ file JSON."""
        self.ql.doc_lai_thuc_pham()
        self.tim.delete(0, "end")
        self.tieu_chi_tim.current(0)
        self.tai_thuc_pham()

    def cap_nhat_nhom_bua_an(self, event=None):
        """Lọc thực phẩm theo nhóm trên trang bữa ăn."""
        self.cap_nhat_bo_loc_nhom(self.loc_nhom_bua, self.chon_tp)

    def cap_nhat_nhom_thuc_don(self, event=None):
        """Lọc thực phẩm theo nhóm trên trang thực đơn."""
        self.cap_nhat_bo_loc_nhom(self.loc_nhom_td, self.chon_tp_td)

    def cap_nhat_bo_loc_nhom(self, o_nhom, o_thuc_pham):
        """Cập nhật danh sách nhóm và thực phẩm tương ứng cho một bộ lọc."""
        nhom = sorted({tp["nhom"] for tp in self.ql.thuc_pham}, key=str.casefold)
        lua_chon = ["Tất cả nhóm"] + nhom
        o_nhom["values"] = lua_chon
        if o_nhom.get() not in lua_chon:
            o_nhom.set("Tất cả nhóm")
        nhom_chon = o_nhom.get()
        danh_sach = sorted(self.ql.thuc_pham, key=lambda tp: tp["ma"].casefold())
        thuc_pham = [tp["ma"] + " | " + tp["ten"] for tp in danh_sach
                     if nhom_chon == "Tất cả nhóm" or tp["nhom"] == nhom_chon]
        o_thuc_pham.dat_danh_sach(thuc_pham)

    def form_thuc_pham(self, sua, du_lieu=None):
        """Mở biểu mẫu thêm hoặc sửa thông tin thực phẩm."""
        truong = (
            ("ma", "Mã thực phẩm"), ("ten", "Tên thực phẩm"), ("nhom", "Nhóm"),
            ("nang_luong", "Năng lượng (kcal/100 g)"), ("protein", "Protein (g/100 g)"),
            ("carbohydrate", "Carb (g/100 g)"), ("chat_beo", "Chất béo (g/100 g)"),
        )
        if sua:
            chon = self.bang_tp.selection()
            if not chon:
                self.thong_bao.hien("Chọn thực phẩm", "Hãy chọn thực phẩm cần sửa.", loi=True)
                return
            du_lieu = self.ql.lay_thuc_pham(chon[0])

        cua_so = HopThoai(self.root, "Sửa thực phẩm" if sua else "Thêm thực phẩm")
        du_lieu = du_lieu or {}
        ma_nhap = tk.StringVar(master=cua_so)
        o_ma = cua_so.them_truong(0, truong[0][1], gia_tri=du_lieu.get("ma", ""), width=34,
                                   textvariable=ma_nhap, style="FoodCode.TEntry")
        nhap = {"ma": o_ma}
        for i, (k, ten) in enumerate(truong[1:], start=2):
            nhap[k] = cua_so.them_truong(i, ten, gia_tri=du_lieu.get(k, ""), width=34)
        loi_ma = ttk.Label(cua_so.noi_dung, style="Error.Card.TLabel", wraplength=245, justify="left")

        def xoa_loi_ma(*_):
            loi_ma.grid_remove()
            o_ma.state(["!invalid"])

        if sua:
            o_ma.configure(state="readonly")
        else:
            ma_nhap.trace_add("write", xoa_loi_ma)

        def luu():
            cua_so.loi.pack_forget()
            gia_tri = {k: o.get() for k, o in nhap.items()}
            gia_tri["ma"] = ma_nhap.get()
            try:
                self.ql.luu_thuc_pham(gia_tri, sua)
            except MaThucPhamTrung as loi:
                loi_ma.configure(text=str(loi))
                loi_ma.grid(row=1, column=1, sticky="w", pady=(0, 3))
                o_ma.state(["invalid"])
                o_ma.selection_range(0, "end")
                o_ma.focus_set()
                return
            except (ValueError, OSError, KeyError) as loi:
                cua_so.hien_loi(loi)
                return
            cua_so.destroy()
            self.tim.delete(0, "end")
            self.tai_thuc_pham()
            ma = gia_tri["ma"].strip()
            self.bang_tp.selection_set(ma)
            self.bang_tp.see(ma)

        cua_so.dat_nut("Lưu thực phẩm", luu)
        nhap["chat_beo"].bind("<Return>", lambda event: luu())
        cua_so.mo(nhap["ten" if sua else "ma"])

    def xoa_thuc_pham(self):
        """Xóa thực phẩm được chọn, sau khi kiểm tra quyền hoặc xác nhận."""
        chon = self.bang_tp.selection()
        if not chon:
            self.thong_bao.hien("Chọn thực phẩm", "Hãy chọn thực phẩm cần xóa.", loi=True)
            return
        ma = chon[0]
        if self.thong_bao.hien("Xóa thực phẩm", "Xóa thực phẩm này khỏi danh mục? Lịch sử khẩu phần vẫn được giữ.", nut="Xóa thực phẩm", xoa=True):
            self.bao_loi(lambda:(self.ql.xoa_thuc_pham(ma), self.tai_thuc_pham()))

    def nap_danh_muc(self):
        """Tải trên luồng phụ và ghi danh mục khi phiên quản trị vẫn còn hiệu lực."""
        self.ql.yeu_cau_admin()
        if self.dung_tai is not None:
            return
        ket_qua = queue.Queue()
        dung = self.dung_tai = threading.Event()
        self.nut_nap.configure(text="Đang tải…", state="disabled")

        def tien_do(i, tong):
            ket_qua.put(("trang", f"Đang tải {i}/{tong}"))

        def tai():
            try:
                ket_qua.put(("xong", tai_bang_thuc_pham(tien_do, dung)))
            except (ValueError, OSError) as loi:
                ket_qua.put(("loi", str(loi)))
            except Exception as loi:
                # Không để nút chờ vô thời hạn nếu thư viện phân tích HTML gặp lỗi.
                ket_qua.put(("loi", f"Không đọc được bảng thực phẩm. {loi}"))

        def luu(ds):
            so_moi = self.ql.nap_danh_muc(ds)
            self.tai_thuc_pham()
            thong_bao = (f"Đã thêm {so_moi} thực phẩm vào thucpham.json."
                         if so_moi else "Danh mục đã có đủ các mã hợp lệ từ nguồn.")
            self.thong_bao.hien("Nạp danh mục", thong_bao)

        def nhan_ket_qua():
            if dung.is_set() or self.dung_tai is not dung:
                return
            if self.root.grab_current() is not None:
                self.root.after(150, nhan_ket_qua)
                return
            try:
                trang_thai, du_lieu = ket_qua.get_nowait()
                while trang_thai == "trang":
                    self.nut_nap.configure(text=du_lieu)
                    trang_thai, du_lieu = ket_qua.get_nowait()
            except queue.Empty:
                self.root.after(100, nhan_ket_qua)
                return
            self.dung_tai = None
            self.nut_nap.configure(text="Nạp danh mục", state="normal")
            if trang_thai == "xong":
                self.bao_loi(luu, du_lieu)
            else:
                self.thong_bao.hien("Không thể nạp danh mục", du_lieu, loi=True)

        threading.Thread(target=tai, daemon=True).start()
        self.root.after(100, nhan_ket_qua)

    # --- Nhật ký bữa ăn ---

    def tao_tab_bua_an(self):
        """Tạo nhật ký, tổng quan dinh dưỡng và vùng ghi khẩu phần."""
        dau = ttk.Frame(self.tab_bua)
        dau.pack(fill="x", pady=(0, 10))
        ttk.Label(dau, text="Nhật ký", style="Title.TLabel").pack(side="left")
        ngay = ttk.Frame(dau)
        ngay.pack(side="right")
        ttk.Button(ngay, text="‹", width=3, command=lambda: self.doi_ngay_nhat_ky(-1)).pack(side="left")
        self.ngay = ttk.Entry(ngay, width=12, justify="center")
        self.ngay.insert(0, date.today().isoformat())
        self.ngay.pack(side="left", padx=4)
        self.ngay.bind("<Return>", lambda event: self.bao_loi(self.tai_bua))
        ttk.Button(ngay, text="›", width=3, command=lambda: self.doi_ngay_nhat_ky(1)).pack(side="left")
        ttk.Button(ngay, text="Hôm nay", command=self.doi_ngay_nhat_ky).pack(side="left", padx=4)
        ttk.Button(ngay, text="Xem ngày", command=lambda: self.bao_loi(self.tai_bua)).pack(side="left")

        tong_quan = ttk.Frame(self.tab_bua, padding=(12, 8, 15, 8), style="Card.TFrame")
        tong_quan.pack(fill="x", pady=(0, 10))
        self.vong_nang_luong = VongNangLuong(tong_quan)
        self.vong_nang_luong.pack(side="left", padx=(0, 14))
        chi_so = ttk.Frame(tong_quan, style="Card.TFrame")
        chi_so.pack(side="left", fill="both", expand=True)
        ttk.Label(chi_so, text="Dinh dưỡng trong ngày", style="CardTitle.TLabel").pack(anchor="w", pady=(3, 5))
        chat_da_luong = ttk.Frame(chi_so, style="Card.TFrame")
        chat_da_luong.pack(fill="x")
        self.nhan_macro = {}
        for cot, (k, ten, mau) in enumerate((
            ("protein", "Protein", "#176251"), ("carbohydrate", "Carb", "#8A5323"), ("chat_beo", "Chất béo", "#594B88")
        )):
            chat_da_luong.columnconfigure(cot, weight=1, uniform="macro")
            ttk.Label(chat_da_luong, text=ten, style="CardMuted.TLabel").grid(row=0, column=cot, sticky="w")
            nhan = ttk.Label(chat_da_luong, style="Card.TLabel", foreground=mau, font=(FONT, 15, "bold"))
            nhan.grid(row=1, column=cot, sticky="w")
            self.nhan_macro[k] = nhan
        self.tien_do = ThanhTienDo(chi_so)
        self.tien_do.configure(style="Card.TFrame")
        self.tien_do.nhan.configure(style="CardMuted.TLabel")
        self.tien_do.pack(fill="x", pady=(4, 0))
        muc = ttk.Frame(tong_quan, style="Card.TFrame")
        muc.pack(side="right", padx=(16, 0), before=chi_so)
        ttk.Label(muc, text="Mục tiêu kcal/ngày", style="CardMuted.TLabel").pack(anchor="w")
        self.o_muc_tieu = ttk.Entry(muc, width=14)
        muc_tieu = self.ql.muc_tieu.get(self.ql.nguoi_dung["ten"])
        if muc_tieu is not None:
            self.o_muc_tieu.insert(0, str(muc_tieu))
        self.o_muc_tieu.pack(fill="x", pady=4)
        self.o_muc_tieu.bind("<Return>", lambda event: self.luu_muc_tieu())
        ttk.Button(muc, text="Lưu mục tiêu", command=self.luu_muc_tieu).pack(fill="x")

        cac_bua = ttk.Frame(self.tab_bua)
        cac_bua.pack(fill="x", pady=(0, 11))
        self.nhan_bua = {}
        for cot, ma in enumerate(LOAI_BUA):
            ten = "Bữa " + ma.lower()
            cac_bua.columnconfigure(cot, weight=1, uniform="bua")
            the = ttk.Frame(cac_bua, style="Card.TFrame", padding=(8, 6))
            the.grid(row=0, column=cot, padx=(0, 7) if cot < 3 else 0, sticky="nsew")
            ttk.Button(the, text=f"+ {ten}", command=lambda loai=ma: self.chon_bua_nhap(loai)).pack(fill="x")
            nhan = ttk.Label(the, style="CardMuted.TLabel")
            nhan.pack(anchor="center", pady=(4, 0))
            self.nhan_bua[ma] = nhan

        ttk.Label(self.tab_bua, text="Khẩu phần", style="Section.TLabel").pack(anchor="w", pady=(0, 3))
        self.loai, self.loc_nhom_bua, self.chon_tp, self.khoi_luong = tao_form_khau_phan(
            self.tab_bua, self.cap_nhat_nhom_bua_an, "Ghi khẩu phần", self.them_bua, noi_bat=True
        )
        khung_bang = ttk.Frame(self.tab_bua)
        khung_bang.pack(fill="both", expand=True, pady=8)
        self.bang_bua = tao_bang_khau_phan(khung_bang, cao=4)
        self.bang_bua.bind("<Control-a>", self.chon_tat_ca_bua)
        self.bang_bua.bind("<Double-1>", lambda event: self.sua_bua()
                           if self.bang_bua.identify_row(event.y) else None)
        thao_tac = ttk.Frame(self.tab_bua)
        thao_tac.pack(side="bottom", fill="x", before=khung_bang)
        ttk.Button(thao_tac, text="Sửa khẩu phần", command=self.sua_bua).pack(side="left", padx=(0, 6))
        ttk.Button(thao_tac, text="Xóa mục đã chọn", command=self.xoa_bua).pack(side="left")
        self.tong = ttk.Label(thao_tac, style="Muted.TLabel")
        self.tong.pack(side="right")
        nhan_tu_xuong_dong(self.tong, thao_tac, le=350)
        self.tai_bua()

    def doi_ngay_nhat_ky(self, so_ngay=None):
        """Chuyển nhật ký sang hôm nay hoặc một ngày liền kề."""
        def doi():
            try:
                ngay = date.today() if so_ngay is None else date.fromisoformat(chuan_hoa_ngay(self.ngay.get())) + timedelta(days=so_ngay)
            except OverflowError as loi:
                raise ValueError("Không thể chuyển ra ngoài phạm vi ngày hợp lệ.") from loi
            self.ngay.delete(0, "end")
            self.ngay.insert(0, ngay.isoformat())
            self.tai_bua()
        self.bao_loi(doi)

    def chon_bua_nhap(self, loai):
        """Chọn bữa từ thẻ và chuyển tiêu điểm tới ô chọn món."""
        self.loai.set(loai)
        self.chon_tp.focus_set()

    def them_bua(self):
        """Thêm khẩu phần đã nhập vào bữa ăn của ngày được chọn."""
        def them():
            ma = self.chon_tp.lay_ma()
            self.ql.them_khau_phan(self.ngay.get().strip(), self.loai.get(), ma, self.khoi_luong.get())
            self.tai_bua()
        self.bao_loi(them)

    def tai_bua(self):
        """Đọc các khẩu phần của ngày và cập nhật bảng cùng tổng năng lượng."""
        ngay = chuan_hoa_ngay(self.ngay.get())
        if self.ngay.get() != ngay:
            self.ngay.delete(0, "end")
            self.ngay.insert(0, ngay)
        self.ngay_bua_hien_thi = ngay
        self.bang_bua.delete(*self.bang_bua.get_children())
        danh_sach = self.ql.lay_bua(ngay)
        tong_bua = {loai: 0.0 for loai in self.nhan_bua}
        dem_bua = dict.fromkeys(self.nhan_bua, 0)
        for i, x in enumerate(danh_sach):
            tp = x["thuc_pham"]
            kcal = KhauPhan.tu_ban_ghi(x).tinh_dinh_duong()["nang_luong"]
            loai = x["loai"]
            if loai in tong_bua:
                tong_bua[loai] += kcal
                dem_bua[loai] += 1
            self.bang_bua.insert("", "end", iid=x["id"], values=(loai, tp["ten"], x["khoi_luong"], round(kcal, 2)),
                                 tags=("xen_ke",) if i % 2 else ())
        for loai, nhan in self.nhan_bua.items():
            nhan.configure(text=f"{tong_bua[loai]:.0f} kcal · {dem_bua[loai]} món" if dem_bua[loai] else "Chưa ghi món")
        tong = self.ql.tong_ngay(ngay)
        for k, nhan in self.nhan_macro.items():
            nhan.configure(text=f"{tong[k]:.1f} g")
        self.tong.configure(text=f"{len(danh_sach)} khẩu phần" if danh_sach else "Chưa có khẩu phần cho ngày này")
        self.hien_tien_do(tong["nang_luong"])
        self.cap_nhat_thong_ke(ngay)

    def hien_tien_do(self, nang_luong):
        muc = self.ql.muc_tieu.get(self.ql.ten_hien_tai())
        self.tien_do.cap_nhat(nang_luong, muc)
        self.vong_nang_luong.cap_nhat(nang_luong, muc)

    def xoa_bua(self):
        """Xác nhận rồi xóa các khẩu phần đã chọn."""
        if not self.kiem_tra_ngay_bua():
            return
        chon = self.bang_bua.selection()
        if not chon:
            self.thong_bao.hien("Chọn khẩu phần", "Hãy chọn ít nhất một khẩu phần cần xóa.", loi=True)
            return
        if self.thong_bao.hien("Xóa khẩu phần", f"Bạn muốn xóa {len(chon)} khẩu phần đã chọn?", nut="Xóa khẩu phần", xoa=True):
            self.bao_loi(lambda:(self.ql.xoa_nhieu_khau_phan(chon), self.tai_bua()))

    def chon_tat_ca_bua(self, event):
        """Chọn tất cả dòng khẩu phần khi người dùng nhấn Ctrl+A."""
        self.bang_bua.selection_set(self.bang_bua.get_children())
        return "break"

    def kiem_tra_ngay_bua(self):
        """Bảo đảm bảng đang hiển thị đúng ngày trước khi sửa hoặc xóa."""
        try:
            ngay = chuan_hoa_ngay(self.ngay.get())
        except ValueError:
            self.thong_bao.hien("Ngày không hợp lệ", "Hãy nhập ngày theo dạng YYYY-MM-DD.", loi=True)
            return False
        if ngay != self.ngay_bua_hien_thi:
            self.thong_bao.hien("Ngày đã thay đổi", "Bảng đang hiển thị ngày khác. Hãy nhấn Xem ngày trước khi sửa hoặc xóa.", loi=True)
            return False
        return True

    def sua_bua(self):
        """Mở biểu mẫu sửa khẩu phần được chọn trong bảng bữa ăn."""
        if not self.kiem_tra_ngay_bua():
            return
        chon = self.bang_bua.selection()
        if not chon:
            self.thong_bao.hien("Chọn khẩu phần", "Hãy chọn khẩu phần cần sửa.", loi=True)
            return
        if len(chon) != 1:
            self.thong_bao.hien("Chọn khẩu phần", "Hãy chọn đúng một khẩu phần để sửa.", loi=True)
            return
        dong = next((x for x in self.ql.lay_bua(self.ngay_bua_hien_thi) if x["id"] == chon[0]), None)
        if dong is None:
            self.thong_bao.hien("Không tìm thấy", "Khẩu phần đã thay đổi. Hãy xem lại ngày.", loi=True)
            return
        def luu(loai, ma_tp, khoi_luong, ngay):
            self.ql.sua_khau_phan(chon[0], khoi_luong, loai=loai, ma_thuc_pham=ma_tp, ngay=ngay)
            self.ngay.delete(0, "end")
            self.ngay.insert(0, chuan_hoa_ngay(ngay))
            self.tai_bua()
        self.mo_form_sua_mon(dong, luu, co_ngay=True)

    def mo_form_sua_mon(self, dong, xu_ly_luu, co_ngay=False):
        """Tạo hộp thoại sửa bữa, thực phẩm, khối lượng và ngày nếu có."""
        cua_so = HopThoai(self.root, "Sửa khẩu phần" if co_ngay else "Sửa món thực đơn")
        hang = int(co_ngay)
        if co_ngay:
            ngay = cua_so.them_truong(0, "Ngày (YYYY-MM-DD)", gia_tri=dong["ngay"], width=38)
        loai = cua_so.them_truong(hang, "Bữa", ttk.Combobox, dong["loai"],
                                 values=LOAI_BUA, state="readonly", width=36)
        # Giữ bản chụp cũ nếu chỉ muốn sửa bữa, ngày hoặc khối lượng.
        giu_cu = "Giữ món: " + dong["thuc_pham"]["ten"]
        lua_chon = [giu_cu] + [tp["ma"] + " | " + tp["ten"]
                              for tp in sorted(self.ql.thuc_pham, key=lambda tp: tp["ma"].casefold())]
        tp = cua_so.them_truong(hang + 1, "Thực phẩm", ttk.Combobox, giu_cu,
                               values=lua_chon, state="readonly", width=36)
        luong = cua_so.them_truong(hang + 2, "Khối lượng (g)", gia_tri=dong["khoi_luong"], width=38)

        def luu():
            ma_tp = None if tp.current() == 0 else tp.get().split(" | ", 1)[0]
            try:
                xu_ly_luu(loai.get(), ma_tp, luong.get(), ngay.get().strip() if co_ngay else None)
            except (ValueError, OSError, KeyError) as loi:
                cua_so.hien_loi(loi)
                return
            cua_so.destroy()

        cua_so.dat_nut("Lưu thay đổi", luu)
        luong.bind("<Return>", lambda event: luu())
        cua_so.mo(luong)
        luong.selection_range(0, "end")

    def cap_nhat_muc_tieu(self, gia_tri):
        """Lưu một lần và đồng bộ mục tiêu giữa nhật ký và thực đơn."""
        self.ql.luu_muc_tieu(gia_tri)
        self.o_muc_tieu.delete(0, "end")
        self.o_muc_tieu.insert(0, str(self.ql.muc_tieu[self.ql.nguoi_dung["ten"]]))
        self.hien_tien_do(self.ql.tong_ngay(self.ngay_bua_hien_thi)["nang_luong"])
        self.hien_thuc_don()
        self.cap_nhat_thong_ke()

    def luu_muc_tieu(self):
        self.bao_loi(self.cap_nhat_muc_tieu, self.o_muc_tieu.get())

    # --- Lập thực đơn ---

    def tao_tab_thuc_don(self):
        """Tạo trang lập thực đơn theo ngày và hiển thị mục tiêu năng lượng."""
        self.ngay_td_hien_thi = date.today().isoformat()
        da_luu = self.ql.lay_thuc_don(self.ngay_td_hien_thi)
        self.muc_thuc_don = list(da_luu["muc"]) if da_luu else []
        self.thuc_don_chua_luu = False
        ttk.Label(self.tab_thuc_don, text="Lập thực đơn", style="Title.TLabel").pack(anchor="w", pady=(0, 8))
        hang = ttk.Frame(self.tab_thuc_don)
        hang.pack(fill="x", pady=5)
        ttk.Label(hang, text="Ngày (YYYY-MM-DD):").pack(side="left")
        self.ngay_td = ttk.Entry(hang, width=13)
        self.ngay_td.insert(0, self.ngay_td_hien_thi)
        self.ngay_td.pack(side="left", padx=5)
        self.ngay_td.bind("<Return>", lambda event: self.bao_loi(self.mo_thuc_don))
        self.trang_thai_td = ttk.Label(hang, style="Muted.TLabel")
        self.trang_thai_td.pack(side="left", padx=6)
        nut_ngay = ttk.Frame(self.tab_thuc_don)
        nut_ngay.pack(fill="x", pady=(0, 5))
        ttk.Button(nut_ngay, text="Mở thực đơn", command=lambda: self.bao_loi(self.mo_thuc_don)).pack(side="left")
        ttk.Button(nut_ngay, text="Lưu thực đơn", style="Accent.TButton",
                   command=lambda: self.bao_loi(self.luu_thuc_don)).pack(side="left", padx=5)
        ttk.Button(nut_ngay, text="Xóa thực đơn", command=lambda: self.bao_loi(self.xoa_thuc_don)).pack(side="left")
        self.loai_td, self.loc_nhom_td, self.chon_tp_td, self.khoi_luong_td = tao_form_khau_phan(
            self.tab_thuc_don, self.cap_nhat_nhom_thuc_don, "Thêm món", lambda: self.bao_loi(self.them_mon_td)
        )
        khung_bang = ttk.Frame(self.tab_thuc_don)
        khung_bang.pack(fill="both", expand=True, pady=8)
        self.bang_td = tao_bang_khau_phan(khung_bang, cao=5)
        self.bang_td.bind("<Double-1>", lambda event: self.sua_mon_td()
                          if self.bang_td.identify_row(event.y) else None)
        chan_trang = ttk.Frame(self.tab_thuc_don)
        chan_trang.pack(side="bottom", fill="x", before=khung_bang)
        nut = ttk.Frame(chan_trang)
        nut.pack(fill="x")
        ttk.Button(nut, text="Sửa món chọn", command=self.sua_mon_td).pack(side="left", padx=(0, 5))
        ttk.Button(nut, text="Xóa món chọn", command=self.xoa_mon_td).pack(side="left")
        ttk.Button(nut, text="Gợi ý ngẫu nhiên", command=lambda: self.bao_loi(self.goi_y_td)).pack(side="left", padx=5)
        self.tong_thuc_don = ttk.Label(chan_trang, style="Section.TLabel")
        self.tong_thuc_don.pack(anchor="w", pady=4)
        nhan_tu_xuong_dong(self.tong_thuc_don, chan_trang)
        ttk.Button(chan_trang, text="Đặt mục tiêu kcal/ngày", command=self.dat_muc_tieu_thuc_don).pack(anchor="w")
        self.tien_do_thuc_don = ThanhTienDo(chan_trang, mo_ta="Dự kiến")
        self.tien_do_thuc_don.pack(fill="x", pady=4)
        ghi_chu = ttk.Label(chan_trang, text="Gợi ý chỉ tính kcal; không đảm bảo cân bằng, dị ứng hoặc phù hợp sức khỏe. Hãy tự kiểm tra trước khi áp dụng.")
        ghi_chu.pack(anchor="w", pady=4)
        nhan_tu_xuong_dong(ghi_chu, chan_trang)
        self.hien_thuc_don()

    def dat_muc_tieu_thuc_don(self):
        """Nhập mục tiêu năng lượng và đồng bộ hai trang thực đơn, bữa ăn."""
        cua_so = HopThoai(self.root, "Đặt mục tiêu")
        gia_tri = cua_so.them_truong(0, "Mục tiêu kcal/ngày", width=14,
                                     gia_tri=self.ql.muc_tieu.get(self.ql.nguoi_dung["ten"], ""))

        def luu():
            try:
                self.cap_nhat_muc_tieu(gia_tri.get())
            except (ValueError, OSError, KeyError) as loi:
                cua_so.hien_loi(loi)
                return
            cua_so.destroy()

        cua_so.dat_nut("Lưu mục tiêu", luu)
        gia_tri.bind("<Return>", lambda event: luu())
        cua_so.mo(gia_tri)
        gia_tri.selection_range(0, "end")

    def hien_thuc_don(self):
        """Hiển thị món đang soạn và tính tổng các chỉ số dự kiến."""
        trang_thai = "Chưa lưu" if self.thuc_don_chua_luu else ("Đã lưu" if self.muc_thuc_don else "Chưa có món")
        self.trang_thai_td.config(text=f"{self.ngay_td_hien_thi}  ·  {trang_thai}")
        self.bang_td.delete(*self.bang_td.get_children())
        khau_phan = [KhauPhan.tu_ban_ghi(dong) for dong in self.muc_thuc_don]
        tong = BuaAn(self.ngay_td.get(), "Thực đơn", khau_phan).tinh_tong()
        for i, (dong, mon) in enumerate(zip(self.muc_thuc_don, khau_phan)):
            self.bang_td.insert("", "end", iid=str(i),
                                values=(dong["loai"], mon.thuc_pham.ten, mon.khoi_luong,
                                        round(mon.tinh_dinh_duong()["nang_luong"], 1)),
                                tags=("xen_ke",) if i % 2 else ())
        self.tong_thuc_don.config(text=f"Dự kiến: {tong['nang_luong']:.1f} kcal | Protein: {tong['protein']:.1f} g | Carb: {tong['carbohydrate']:.1f} g | Béo: {tong['chat_beo']:.1f} g")
        self.tien_do_thuc_don.cap_nhat(tong["nang_luong"], self.ql.muc_tieu.get(self.ql.nguoi_dung["ten"]))

    def them_mon_td(self):
        """Thêm món được chọn vào thực đơn đang soạn."""
        if not self.dung_ngay_thuc_don():
            return
        ma = self.chon_tp_td.lay_ma()
        mon = self.ql.tao_mon(self.loai_td.get(), self.khoi_luong_td.get(), ma=ma)
        self.muc_thuc_don.append(mon)
        self.thuc_don_chua_luu = True
        self.hien_thuc_don()

    def xoa_mon_td(self):
        """Xóa những món được chọn khỏi thực đơn đang soạn."""
        if not self.dung_ngay_thuc_don():
            return
        chon = self.bang_td.selection()
        if not chon:
            self.thong_bao.hien("Chọn món", "Hãy chọn món cần xóa khỏi thực đơn.", loi=True)
            return
        for vi_tri in sorted((int(x) for x in chon), reverse=True):
            self.muc_thuc_don.pop(vi_tri)
        self.thuc_don_chua_luu = True
        self.hien_thuc_don()

    def sua_mon_td(self):
        """Mở biểu mẫu để sửa món được chọn trong thực đơn."""
        if not self.dung_ngay_thuc_don():
            return
        chon = self.bang_td.selection()
        if len(chon) != 1:
            self.thong_bao.hien("Chọn món", "Hãy chọn đúng một món trong thực đơn để sửa.", loi=True)
            return
        vi_tri = int(chon[0])
        dong = self.muc_thuc_don[vi_tri]
        def luu(loai, ma_tp, khoi_luong, ngay):
            mon_cu = dong["thuc_pham"] if ma_tp is None else None
            self.muc_thuc_don[vi_tri] = self.ql.tao_mon(loai, khoi_luong, ma=ma_tp, thuc_pham=mon_cu)
            self.thuc_don_chua_luu = True
            self.hien_thuc_don()
        self.mo_form_sua_mon(dong, luu)

    def dung_ngay_thuc_don(self):
        """Không sửa hoặc xóa món của ngày cũ khi ô ngày vừa thay đổi."""
        try:
            ngay = chuan_hoa_ngay(self.ngay_td.get())
        except ValueError as loi:
            self.thong_bao.hien("Ngày không hợp lệ", str(loi), loi=True)
            return False
        if ngay != self.ngay_td_hien_thi:
            if not self.muc_thuc_don and not self.thuc_don_chua_luu and not self.ql.lay_thuc_don(ngay):
                self.ngay_td_hien_thi = ngay
                self.hien_thuc_don()
                return True
            self.thong_bao.hien("Ngày đã thay đổi", "Nhấn Mở thực đơn hoặc Enter để xem ngày vừa nhập.", loi=True)
            return False
        return True

    def mo_thuc_don(self):
        """Tải thực đơn đã lưu của ngày sau khi kiểm tra thay đổi chưa lưu."""
        ngay = chuan_hoa_ngay(self.ngay_td.get())
        if not self.kiem_tra_thuc_don_chua_luu():
            self.ngay_td.delete(0, "end")
            self.ngay_td.insert(0, self.ngay_td_hien_thi)
            return
        td = self.ql.lay_thuc_don(ngay)
        self.ngay_td_hien_thi = ngay
        self.muc_thuc_don = list(td["muc"]) if td else []
        self.thuc_don_chua_luu = False
        self.hien_thuc_don()
        self.cap_nhat_thong_ke(ngay, du_kien=True)

    def luu_thuc_don(self):
        """Kiểm tra và lưu thực đơn theo ngày của người dùng."""
        ngay = chuan_hoa_ngay(self.ngay_td.get())
        if not self.muc_thuc_don:
            raise ValueError("Hãy thêm món trước khi lưu hoặc chọn Xóa thực đơn để xóa bản đã lưu.")
        da_co = self.ql.lay_thuc_don(ngay) is not None
        if ngay != self.ngay_td_hien_thi or da_co:
            hanh_dong = "Ghi đè" if da_co else "Lưu"
            noi_dung = f"{hanh_dong} thực đơn ngày {ngay} bằng các món đang hiển thị của ngày {self.ngay_td_hien_thi}?"
            if not self.thong_bao.hien("Lưu thực đơn", noi_dung, nut=hanh_dong):
                return
        self.ql.luu_thuc_don(ngay, self.muc_thuc_don, ghi_de=da_co)
        self.ngay_td_hien_thi = ngay
        self.thuc_don_chua_luu = False
        self.hien_thuc_don()
        self.cap_nhat_thong_ke(ngay, du_kien=True)
        self.thong_bao.hien("Thực đơn", f"Đã lưu ngày {ngay}. Xem trong Thống kê → Thực đơn đã lưu.")

    def xoa_thuc_don(self):
        """Xóa thực đơn của người dùng theo ngày sau khi xác nhận."""
        if not self.dung_ngay_thuc_don():
            return
        ngay = self.ngay_td_hien_thi
        if not self.ql.lay_thuc_don(ngay):
            self.thong_bao.hien("Thực đơn", f"Ngày {ngay} chưa có thực đơn đã lưu. Bản nháp được giữ nguyên.")
            return
        noi_dung = f"Xóa thực đơn đã lưu ngày {ngay}?"
        if self.thuc_don_chua_luu:
            noi_dung += " Các thay đổi chưa lưu cũng sẽ bị bỏ."
        if self.thong_bao.hien("Xóa thực đơn", noi_dung, nut="Xóa thực đơn", xoa=True):
            self.ql.xoa_thuc_don(ngay)
            self.muc_thuc_don = []
            self.thuc_don_chua_luu = False
            self.hien_thuc_don()
            self.cap_nhat_thong_ke(ngay, du_kien=True)

    def goi_y_td(self):
        """Tạo và hiển thị thực đơn gợi ý dựa trên mục tiêu năng lượng."""
        if not self.dung_ngay_thuc_don():
            return
        if self.muc_thuc_don and not self.thong_bao.hien("Thay món đang soạn", "Thay các món đang soạn bằng gợi ý ngẫu nhiên?", nut="Dùng gợi ý"):
            return
        self.muc_thuc_don = [self.ql.tao_mon(**mon) for mon in self.ql.goi_y_thuc_don()]
        self.thuc_don_chua_luu = True
        self.hien_thuc_don()

    def kiem_tra_thuc_don_chua_luu(self):
        """Hỏi xác nhận trước khi bỏ các chỉnh sửa chưa lưu."""
        if getattr(self, "thuc_don_chua_luu", False):
            return self.thong_bao.hien("Thực đơn chưa lưu", "Bạn muốn bỏ các thay đổi chưa lưu?", nut="Bỏ thay đổi", xoa=True)
        return True

    # --- Thống kê và xuất báo cáo ---

    def tao_tab_thong_ke(self):
        """Dùng chung bộ lọc cho bảng ngày, biểu đồ tuần và tệp xuất."""
        trang = self.tab_tk
        tren = ttk.Frame(trang)
        tren.pack(fill="x", pady=(0, 8))
        ttk.Label(tren, text="Thống kê", style="Title.TLabel").pack(side="left")
        self.nguon_tk = ttk.Combobox(tren, values=("Nhật ký đã ăn", "Thực đơn đã lưu"),
                                     state="readonly", width=18)
        hom_nay = date.today().isoformat()
        co_ke_hoach = self.ql.lay_thuc_don(hom_nay) is not None
        self.nguon_tk.current(1 if co_ke_hoach and not self.ql.lay_bua(hom_nay) else 0)
        self.nguon_tk.pack(side="right")
        ttk.Label(tren, text="Nguồn").pack(side="right", padx=7)
        self.nguon_tk.bind("<<ComboboxSelected>>", lambda e: self.bao_loi(self.tai_thong_ke, self.so_ngay_tk))

        loc = ttk.Frame(trang)
        loc.pack(fill="x")
        self.nhan_ngay_tk = ttk.Label(loc, text="Từ ngày")
        self.nhan_ngay_tk.pack(side="left")
        self.ngay_dau = ttk.Entry(loc, width=12)
        self.ngay_dau.pack(side="left", padx=6)
        self.ngay_dau.bind("<Return>", lambda e: self.bao_loi(self.tai_thong_ke, self.so_ngay_tk))
        self.nut_ngay = ttk.Button(loc, text="Xem ngày", command=lambda: self.bao_loi(self.tai_thong_ke, 1))
        self.nut_tuan = ttk.Button(loc, text="Xem 7 ngày", command=lambda: self.bao_loi(self.tai_thong_ke, 7))
        self.nut_ngay.pack(side="left")
        self.nut_tuan.pack(side="left", padx=5)
        ttk.Button(loc, text="Hôm nay", command=self.thong_ke_hom_nay).pack(side="left")
        ttk.Button(loc, text="Xuất CSV", command=self.xuat).pack(side="right")

        self.ky_tk = ttk.Label(trang, style="Muted.TLabel")
        self.ky_tk.pack(anchor="w", pady=(10, 5))
        nhan_tu_xuong_dong(self.ky_tk, trang, le=44)
        self.nhan_tk = ttk.Label(trang, style="Section.TLabel", justify="left")
        self.nhan_tk.pack(side="bottom", anchor="w", pady=6)
        nhan_tu_xuong_dong(self.nhan_tk, trang, le=44)
        self.canvas = tk.Canvas(trang, bg=MAT, highlightthickness=1, highlightbackground=VIEN)
        self.canvas.bind("<Configure>", lambda event: self.ve_thong_ke())
        self.khung_ngay = ttk.Frame(trang)
        self.bang_ngay = tao_bang(self.khung_ngay, [
            ("loai", "Bữa", 75), ("ten", "Thực phẩm", 200), ("khoi_luong", "Gam", 75),
            ("kcal", "Kcal", 80), ("protein", "Đạm (g)", 80),
            ("carbohydrate", "Carb (g)", 85), ("chat_beo", "Béo (g)", 80)
        ])
        self.thong_ke_hom_nay()

    def thong_ke_hom_nay(self):
        self.ngay_dau.delete(0, "end")
        self.ngay_dau.insert(0, date.today().isoformat())
        self.tai_thong_ke(1)

    def cac_ngay(self, so_ngay=None):
        dau = date.fromisoformat(chuan_hoa_ngay(self.ngay_dau.get()))
        try:
            return [(dau + timedelta(days=i)).isoformat() for i in range(so_ngay or self.so_ngay_tk)]
        except OverflowError as loi:
            raise ValueError("Ngày bắt đầu quá lớn để tính tiếp 7 ngày.") from loi

    def tai_thong_ke(self, so_ngay=7):
        """Chỉ thay kỳ đang xem khi đã kiểm tra được ngày nhập."""
        try:
            ngay = self.cac_ngay(so_ngay)
        except ValueError:
            if hasattr(self, "ngay_thong_ke"):
                self.ngay_dau.delete(0, "end")
                self.ngay_dau.insert(0, self.ngay_thong_ke[0])
                self.nguon_tk.current(int(self.du_kien_tk))
            raise
        self.so_ngay_tk = len(ngay)
        self.ngay_thong_ke = ngay
        self.du_kien_tk = self.nguon_tk.current() == 1
        self.ngay_dau.delete(0, "end")
        self.ngay_dau.insert(0, ngay[0])
        theo_ngay = len(ngay) == 1
        self.nhan_ngay_tk.config(text="Ngày" if theo_ngay else "Từ ngày")
        self.nut_ngay.configure(style="Accent.TButton" if theo_ngay else "TButton")
        self.nut_tuan.configure(style="TButton" if theo_ngay else "Accent.TButton")
        self.cap_nhat_thong_ke()

    def cap_nhat_thong_ke(self, ngay=None, du_kien=False):
        """Làm mới sau khi ghi dữ liệu. Theo ngày vừa xem nếu ngoài kỳ đang hiển thị."""
        if not hasattr(self, "ngay_dau") or not self.ngay_dau.winfo_exists():
            return
        if ngay:
            self.nguon_tk.current(int(du_kien))
            self.du_kien_tk = du_kien
        if ngay and ngay not in self.ngay_thong_ke:
            self.ngay_dau.delete(0, "end")
            self.ngay_dau.insert(0, ngay)
            self.tai_thong_ke(1)
            return

        cac_ngay = self.ngay_thong_ke
        nguon = self.du_kien_tk
        tong = [self.ql.tong_ngay(n, nguon) for n in cac_ngay]
        self.kcal_tk = [dong["nang_luong"] for dong in tong]
        so_mon = sum(len(self.ql.cac_mon_ngay(n, nguon)) for n in cac_ngay)
        ky = cac_ngay[0] if len(cac_ngay) == 1 else f"{cac_ngay[0]} đến {cac_ngay[-1]}"
        loai = "Thực đơn dự kiến" if nguon else "Nhật ký đã ăn"
        mo_ta = f"{loai}  ·  {ky}  ·  {so_mon} khẩu phần"
        if not so_mon:
            if any(self.ql.cac_mon_ngay(n, not nguon) for n in cac_ngay):
                mo_ta += "  ·  Có dữ liệu ở nguồn " + ("Nhật ký đã ăn" if nguon else "Thực đơn đã lưu")
            else:
                mo_ta += "  ·  Chưa có dữ liệu trong kỳ này"
        self.ky_tk.config(text=mo_ta)
        if len(cac_ngay) == 1:
            self.canvas.pack_forget()
            self.khung_ngay.pack(fill="both", expand=True, pady=6)
            self.bang_ngay.delete(*self.bang_ngay.get_children())
            for i, dong in enumerate(self.ql.cac_mon_ngay(cac_ngay[0], nguon)):
                mon = KhauPhan.tu_ban_ghi(dong)
                chi_so = mon.tinh_dinh_duong()
                gia_tri = [round(chi_so[k], 2) for k in ("nang_luong", "protein", "carbohydrate", "chat_beo")]
                self.bang_ngay.insert("", "end", values=(dong["loai"], mon.thuc_pham.ten,
                                      mon.khoi_luong, *gia_tri), tags=("xen_ke",) if i % 2 else ())
            t = tong[0]
            self.nhan_tk.config(text=f"Tổng ngày  {t['nang_luong']:.1f} kcal\n"
                                     f"Đạm {t['protein']:.1f} g   ·   Carb {t['carbohydrate']:.1f} g   ·   Béo {t['chat_beo']:.1f} g")
        else:
            self.khung_ngay.pack_forget()
            self.canvas.pack(fill="both", expand=True, pady=6)
            kcal = sum(self.kcal_tk)
            self.nhan_tk.config(text=f"Tổng 7 ngày  {kcal:.1f} kcal     ·     Trung bình  {kcal/7:.1f} kcal/ngày")
            self.ve_thong_ke()

    def ve_thong_ke(self):
        """Khi co giãn cửa sổ chỉ cần vẽ lại từ số liệu đang hiển thị."""
        if self.so_ngay_tk == 7:
            muc_tieu = self.ql.muc_tieu.get(self.ql.ten_hien_tai(), 0)
            ve_bieu_do(self.canvas, self.ngay_thong_ke, self.kcal_tk, muc_tieu)

    def xuat(self):
        def thuc_hien():
            self.tai_thong_ke(self.so_ngay_tk)
            nguon = "thuc_don" if self.du_kien_tk else "nhat_ky"
            ten = f"{nguon}_{self.ngay_thong_ke[0]}_{self.so_ngay_tk}ngay.csv"
            duong_dan = filedialog.asksaveasfilename(parent=self.root, title="Lưu báo cáo dinh dưỡng",
                                                     initialfile=ten, defaultextension=".csv",
                                                     filetypes=[("CSV", "*.csv")])
            if duong_dan:
                self.ql.xuat_csv(duong_dan, self.ngay_thong_ke, self.du_kien_tk)
                self.thong_bao.hien("Xuất báo cáo", "Đã xuất báo cáo CSV.")
        self.bao_loi(thuc_hien)


def main():
    """Khởi động ứng dụng và vòng lặp xử lý sự kiện của Tkinter."""
    with dpi_windows():
        root = tk.Tk()
        try:
            UngDung(root)
            root.mainloop()
        except (ValueError, OSError) as loi:
            cai_giao_dien(root)
            ThongBao(root).hien("Không thể khởi động", str(loi), loi=True)
            root.destroy()
            sys.exit(1)


if __name__ == "__main__":
    main()
