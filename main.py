"""Ứng dụng Tkinter quản lý chế độ dinh dưỡng cá nhân."""
import sys
# Không tạo thư mục __pycache__ khi chạy ứng dụng từ main.py.
sys.dont_write_bytecode = True
import queue
import threading
import tkinter as tk
from datetime import date, timedelta
from tkinter import ttk, messagebox, filedialog, simpledialog

from du_lieu import QuanLy


class ThanhTienDo(ttk.Frame):
    """Hiển thị mức năng lượng so với mục tiêu bằng thanh tiến độ."""
    def __init__(self, parent, mo_ta="Đã ghi nhận"):
        """Khởi tạo dữ liệu hoặc thành phần cần dùng cho đối tượng."""
        super().__init__(parent)
        self.mo_ta = mo_ta
        self.nhan = ttk.Label(self, text="")
        self.nhan.pack(anchor="w")
        self.thanh = ttk.Progressbar(self, maximum=100)
        self.thanh.pack(fill="x", pady=5)

    def cap_nhat(self, da_dung, muc_tieu):
        """Cập nhật nội dung và tỷ lệ hiển thị trên thanh năng lượng."""
        if muc_tieu is None:
            self.nhan.config(text=f"{self.mo_ta} {da_dung:.1f} kcal — hãy đặt mục tiêu để so sánh.")
            self.thanh["value"] = 0
            return
        ty_le = da_dung / muc_tieu * 100
        trang_thai = "Vượt mục tiêu" if ty_le > 100 else "Chưa đạt mục tiêu" if ty_le < 100 else "Đạt mục tiêu"
        self.nhan.config(text=f"{da_dung:.1f} / {muc_tieu:.1f} kcal ({ty_le:.1f}%) — {trang_thai}")
        self.thanh["value"] = min(ty_le, 100)


class UngDung:
    """Tạo giao diện Tkinter và kết nối các thao tác với lớp quản lý."""
    def __init__(self, root):
        """Khởi tạo dữ liệu hoặc thành phần cần dùng cho đối tượng."""
        self.root = root
        self.ql = QuanLy()
        root.title("Quản lý chế độ dinh dưỡng cá nhân")
        root.geometry("1120x720")
        root.minsize(850, 560)
        root.protocol("WM_DELETE_WINDOW", self.thoat)
        self.dang_nhap()

    def xoa_man_hinh(self):
        """Xóa các thành phần của màn hình hiện tại trước khi chuyển trang."""
        for widget in self.root.winfo_children():
            widget.destroy()

    def bao_loi(self, ham):
        """Thực hiện thao tác và hiển thị thông báo nếu gặp lỗi đã dự kiến."""
        try:
            ham()
        except (ValueError, OSError, PermissionError, KeyError) as loi:
            messagebox.showerror("Không thể thực hiện", str(loi), parent=self.root)

    def thoat(self):
        """Xác nhận và đóng ứng dụng sau khi kiểm tra thực đơn chưa lưu."""
        if not self.kiem_tra_thuc_don_chua_luu():
            return
        if messagebox.askyesno("Thoát", "Bạn muốn thoát ứng dụng?"):
            self.root.destroy()

    def dang_nhap(self):
        """Kiểm tra tài khoản hoặc tạo màn hình đăng nhập tùy lớp sử dụng."""
        self.xoa_man_hinh()
        khung = ttk.Frame(self.root, padding=30)
        khung.pack(expand=True)
        ttk.Label(khung, text="QUẢN LÝ DINH DƯỠNG CÁ NHÂN", font=("Arial", 17, "bold")).grid(row=0, column=0, columnspan=2, pady=15)
        ttk.Label(khung, text="Tên đăng nhập").grid(row=1, column=0, sticky="w", pady=5)
        ten = ttk.Entry(khung, width=30)
        ten.grid(row=1, column=1)
        ttk.Label(khung, text="Mật khẩu").grid(row=2, column=0, sticky="w", pady=5)
        mk = ttk.Entry(khung, show="*", width=30)
        mk.grid(row=2, column=1)

        def xu_ly():
            if self.ql.dang_nhap(ten.get().strip(), mk.get()):
                self.giao_dien()
            else:
                messagebox.showerror("Đăng nhập", "Tên đăng nhập hoặc mật khẩu không đúng.")

        ttk.Button(khung, text="Đăng nhập", command=lambda:self.bao_loi(xu_ly)).grid(row=3, column=0, pady=15)
        ttk.Button(khung, text="Tạo tài khoản", command=self.dang_ky).grid(row=3, column=1, pady=15)
        if not self.ql.tai_khoan:
            ttk.Label(khung, text="Tài khoản đầu tiên sẽ là quản trị viên.").grid(row=4, columnspan=2)

    def dang_ky(self):
        """Tạo tài khoản mới hoặc tạo cửa sổ đăng ký tùy lớp sử dụng."""
        w = tk.Toplevel(self.root)
        w.title("Tạo tài khoản")
        w.transient(self.root)
        w.grab_set()
        nhap = {}
        for i, (ten, an) in enumerate((("Tên đăng nhập",False),("Email",False),("Mật khẩu",True))):
            ttk.Label(w, text=ten).grid(row=i, column=0, padx=10, pady=6, sticky="w")
            o = ttk.Entry(w, width=30, show="*" if an else "")
            o.grid(row=i, column=1, padx=10, pady=6)
            nhap[ten] = o
        def luu():
            self.ql.dang_ky(nhap["Tên đăng nhập"].get(), nhap["Mật khẩu"].get(), nhap["Email"].get(), admin=not self.ql.tai_khoan)
            messagebox.showinfo("Thành công", "Đã tạo tài khoản. Hãy đăng nhập.", parent=w)
            w.destroy()
            self.dang_nhap()
        ttk.Button(w, text="Tạo", command=lambda:self.bao_loi(luu)).grid(row=3, columnspan=2, pady=10)

    def giao_dien(self):
        """Tạo menu và các trang chính sau khi đăng nhập."""
        self.xoa_man_hinh()
        menu = tk.Menu(self.root)
        tai_khoan = tk.Menu(menu, tearoff=False)
        tai_khoan.add_command(label="Đổi mật khẩu", command=self.doi_mat_khau)
        tai_khoan.add_command(label="Đăng xuất", command=self.dang_xuat)
        tai_khoan.add_separator()
        tai_khoan.add_command(label="Thoát", command=self.thoat)
        menu.add_cascade(label="Tài khoản", menu=tai_khoan)
        self.root.config(menu=menu)
        ttk.Label(self.root, text=f"Xin chào {self.ql.nguoi_dung['ten']} — {self.ql.nguoi_dung['vai_tro']}", padding=8).pack(anchor="w")
        tabs = ttk.Notebook(self.root)
        self.tabs = tabs
        tabs.pack(fill="both", expand=True, padx=10, pady=5)
        self.tab_tp = ttk.Frame(tabs, padding=10)
        self.tab_bua = ttk.Frame(tabs, padding=10)
        self.tab_thuc_don = ttk.Frame(tabs, padding=10)
        self.tab_tk = ttk.Frame(tabs, padding=10)
        tabs.add(self.tab_tp, text="Thực phẩm")
        tabs.add(self.tab_bua, text="Bữa ăn")
        tabs.add(self.tab_thuc_don, text="Thực đơn")
        tabs.add(self.tab_tk, text="Thống kê")
        self.tao_tab_thuc_pham()
        self.tao_tab_bua_an()
        self.tao_tab_thuc_don()
        self.tao_tab_thong_ke()
        tabs.bind("<<NotebookTabChanged>>", self.khi_doi_tab)

    def khi_doi_tab(self, event):
        """Cập nhật số liệu khi người dùng chuyển sang trang thực đơn hoặc thống kê."""
        if self.tabs.select() == str(self.tab_tk):
            self.bao_loi(self.ve_thong_ke)
        elif self.tabs.select() == str(self.tab_thuc_don):
            self.hien_thuc_don()

    def dang_xuat(self):
        """Xác nhận đăng xuất và trở về màn hình đăng nhập."""
        if not self.kiem_tra_thuc_don_chua_luu():
            return
        if messagebox.askyesno("Đăng xuất", "Bạn muốn đăng xuất?"):
            self.ql.nguoi_dung = None
            self.root.config(menu="")
            self.dang_nhap()

    def doi_mat_khau(self):
        """Kiểm tra mật khẩu cũ rồi lưu mật khẩu mới."""
        cu = simpledialog.askstring("Đổi mật khẩu", "Mật khẩu hiện tại:", show="*", parent=self.root)
        if cu is None: return
        moi = simpledialog.askstring("Đổi mật khẩu", "Mật khẩu mới (ít nhất 6 ký tự):", show="*", parent=self.root)
        if moi is None: return
        def luu():
            self.ql.doi_mat_khau(cu, moi)
            messagebox.showinfo("Thành công", "Đã đổi mật khẩu.")
        self.bao_loi(luu)

    def tao_tab_thuc_pham(self):
        """Tạo bảng danh mục thực phẩm và các nút quản lý."""
        tren = ttk.Frame(self.tab_tp)
        tren.pack(fill="x")
        ttk.Label(tren, text="Tìm theo mã, tên hoặc nhóm:").pack(side="left")
        self.tim = ttk.Entry(tren, width=30)
        self.tim.pack(side="left", padx=6)
        self.tim.bind("<KeyRelease>", lambda e:self.tai_thuc_pham())
        ttk.Button(tren, text="Làm mới", command=self.tai_thuc_pham).pack(side="left")
        cot = ("ma", "ten", "nhom", "nang_luong", "protein", "carbohydrate", "chat_beo")
        self.bang_tp = ttk.Treeview(self.tab_tp, columns=cot, show="headings", selectmode="browse")
        for c, t, width in zip(cot, ("Mã", "Tên thực phẩm", "Nhóm", "kcal/100g", "Protein", "Carb", "Béo"), (100, 240, 120, 100, 80, 80, 80)):
            self.bang_tp.heading(c, text=t)
            self.bang_tp.column(c, width=width, minwidth=55)
        self.bang_tp.pack(fill="both", expand=True, pady=10)
        nut = ttk.Frame(self.tab_tp)
        nut.pack(fill="x")
        if self.ql.nguoi_dung["vai_tro"] == "admin":
            for t, ham in (("Thêm", lambda:self.form_thuc_pham(False)), ("Sửa", lambda:self.form_thuc_pham(True)), ("Xóa", self.xoa_thuc_pham), ("Tìm API", self.tim_api)):
                ttk.Button(nut, text=t, command=ham).pack(side="left", padx=3)
        self.tai_thuc_pham()

    def tai_thuc_pham(self):
        """Hiển thị danh mục theo từ khóa và cập nhật các hộp chọn."""
        self.bang_tp.delete(*self.bang_tp.get_children())
        tu = self.tim.get().strip().casefold()
        danh_sach = sorted(self.ql.thuc_pham, key=lambda x:x["ma"].casefold())
        for tp in danh_sach:
            if tu in " ".join(str(tp[k]) for k in ("ma", "ten", "nhom")).casefold():
                self.bang_tp.insert("", "end", values=[tp[k] for k in ("ma", "ten", "nhom", "nang_luong", "protein", "carbohydrate", "chat_beo")])
        if hasattr(self, "chon_tp") and self.chon_tp.winfo_exists():
            self.cap_nhat_nhom_bua_an()
        if hasattr(self, "chon_tp_td") and self.chon_tp_td.winfo_exists():
            self.cap_nhat_nhom_thuc_don()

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
        o_thuc_pham["values"] = thuc_pham
        if o_thuc_pham.get() not in thuc_pham:
            o_thuc_pham.set("")

    def form_thuc_pham(self, sua, du_lieu=None):
        """Mở biểu mẫu thêm hoặc sửa thông tin thực phẩm."""
        if sua:
            chon = self.bang_tp.selection()
            if not chon:
                messagebox.showwarning("Chọn thực phẩm", "Hãy chọn thực phẩm cần sửa.")
                return
            du_lieu = dict(zip(("ma", "ten", "nhom", "nang_luong", "protein", "carbohydrate", "chat_beo"), self.bang_tp.item(chon[0])["values"]))
        w = tk.Toplevel(self.root)
        w.title("Sửa thực phẩm" if sua else "Thêm thực phẩm")
        w.transient(self.root)
        nhap = {}
        for i, (k, ten) in enumerate((("ma","Mã"),("ten","Tên"),("nhom","Nhóm"),("nang_luong","Năng lượng kcal/100g"),("protein","Protein g/100g"),("carbohydrate","Carbohydrate g/100g"),("chat_beo","Chất béo g/100g"))):
            ttk.Label(w, text=ten).grid(row=i, column=0, padx=10, pady=5, sticky="w")
            o = ttk.Entry(w, width=35)
            o.grid(row=i, column=1, padx=10, pady=5)
            if du_lieu: o.insert(0, str(du_lieu.get(k, "")))
            if sua and k == "ma": o.config(state="readonly")
            nhap[k] = o
        def luu():
            self.ql.luu_thuc_pham({k:o.get() for k,o in nhap.items()}, sua)
            self.tai_thuc_pham()
            w.destroy()
        ttk.Button(w, text="Lưu", command=lambda:self.bao_loi(luu)).grid(row=7, columnspan=2, pady=10)

    def xoa_thuc_pham(self):
        """Xóa thực phẩm được chọn, sau khi kiểm tra quyền hoặc xác nhận."""
        chon = self.bang_tp.selection()
        if not chon:
            messagebox.showwarning("Chọn thực phẩm", "Hãy chọn thực phẩm cần xóa.")
            return
        ma = str(self.bang_tp.item(chon[0])["values"][0])
        if messagebox.askyesno("Xác nhận", "Xóa thực phẩm? Lịch sử khẩu phần vẫn được giữ."):
            self.bao_loi(lambda:(self.ql.xoa_thuc_pham(ma), self.tai_thuc_pham()))

    def tim_api(self):
        """Tìm thực phẩm từ Open Food Facts và kiểm tra dữ liệu trả về."""
        tu = simpledialog.askstring("Open Food Facts", "Nhập tên thực phẩm:", parent=self.root)
        if not tu: return
        ket_qua = queue.Queue()
        nguoi_goi = self.ql.nguoi_dung

        def tim():
            try:
                ket_qua.put((True, self.ql.tim_api(tu)))
            except (ValueError, OSError, PermissionError) as loi:
                ket_qua.put((False, str(loi)))

        def nhan_ket_qua():
            try:
                thanh_cong, ds = ket_qua.get_nowait()
            except queue.Empty:
                self.root.after(100, nhan_ket_qua)
                return
            if self.ql.nguoi_dung is not nguoi_goi:
                return
            if not thanh_cong:
                messagebox.showerror("Không thể tìm API", ds, parent=self.root)
                return
            if not ds:
                messagebox.showinfo("API", "Không tìm thấy kết quả đủ chỉ số.")
                return
            w = tk.Toplevel(self.root)
            w.title("Chọn kết quả Open Food Facts")
            lb = tk.Listbox(w, width=90, height=12)
            lb.pack(fill="both", expand=True, padx=10, pady=10)
            for x in ds: lb.insert("end", f"{x['ten']} — {x['nang_luong']} kcal/100g")
            def chon():
                if lb.curselection():
                    tp = ds[lb.curselection()[0]]
                    w.destroy()
                    self.form_thuc_pham(False, tp)
            ttk.Button(w, text="Xem và lưu", command=chon).pack(pady=8)
        # Tìm dữ liệu trên luồng phụ để cửa sổ không bị đứng khi mạng chậm.
        threading.Thread(target=tim, daemon=True).start()
        self.root.after(100, nhan_ket_qua)

    def tao_tab_bua_an(self):
        """Tạo trang nhập khẩu phần, mục tiêu và bảng bữa ăn."""
        form = ttk.Frame(self.tab_bua)
        form.pack(fill="x")
        ttk.Label(form, text="Ngày (YYYY-MM-DD)").grid(row=0, column=0, padx=4)
        self.ngay = ttk.Entry(form, width=13)
        self.ngay.insert(0, date.today().isoformat())
        self.ngay.grid(row=1, column=0, padx=4)
        ttk.Label(form, text="Bữa").grid(row=0, column=1)
        self.loai = ttk.Combobox(form, values=("Sáng", "Trưa", "Tối", "Phụ"), state="readonly", width=8)
        self.loai.set("Sáng")
        self.loai.grid(row=1, column=1)
        ttk.Label(form, text="Nhóm thực phẩm").grid(row=0, column=2)
        self.loc_nhom_bua = ttk.Combobox(form, state="readonly", width=17)
        self.loc_nhom_bua.set("Tất cả nhóm")
        self.loc_nhom_bua.grid(row=1, column=2, padx=4, sticky="ew")
        self.loc_nhom_bua.bind("<<ComboboxSelected>>", self.cap_nhat_nhom_bua_an)
        ttk.Label(form, text="Thực phẩm").grid(row=0, column=3)
        self.chon_tp = ttk.Combobox(form, state="readonly", width=32)
        self.chon_tp.grid(row=1, column=3, padx=4)
        ttk.Label(form, text="Khối lượng (g)").grid(row=0, column=4)
        self.khoi_luong = ttk.Entry(form, width=10)
        self.khoi_luong.grid(row=1, column=4)
        ttk.Button(form, text="Thêm", command=self.them_bua).grid(row=1, column=5, padx=5)
        ttk.Button(form, text="Xem ngày", command=lambda:self.bao_loi(self.tai_bua)).grid(row=1, column=6)
        self.bang_bua = ttk.Treeview(self.tab_bua, columns=("loai", "ten", "khoi_luong", "kcal"), show="headings", selectmode="extended")
        for c, t in (("loai","Bữa"),("ten","Thực phẩm"),("khoi_luong","Khối lượng (g)"),("kcal","Năng lượng (kcal)")):
            self.bang_bua.heading(c, text=t)
        self.bang_bua.pack(fill="both", expand=True, pady=10)
        self.bang_bua.bind("<Control-a>", self.chon_tat_ca_bua)
        ttk.Label(self.tab_bua, text="Giữ Ctrl để chọn nhiều dòng, Shift để chọn một dải; Ctrl+A chọn tất cả.").pack(anchor="w")
        ttk.Button(self.tab_bua, text="Sửa khẩu phần đã chọn", command=self.sua_bua).pack(anchor="w")
        ttk.Button(self.tab_bua, text="Xóa khẩu phần đã chọn", command=self.xoa_bua).pack(anchor="w")
        self.tong = ttk.Label(self.tab_bua, text="")
        self.tong.pack(anchor="w", pady=8)
        dong = ttk.Frame(self.tab_bua)
        dong.pack(fill="x")
        ttk.Label(dong, text="Mục tiêu kcal/ngày:").pack(side="left")
        self.o_muc_tieu = ttk.Entry(dong, width=12)
        muc_tieu = self.ql.muc_tieu.get(self.ql.nguoi_dung["ten"])
        if muc_tieu is not None:
            self.o_muc_tieu.insert(0, str(muc_tieu))
        self.o_muc_tieu.pack(side="left", padx=5)
        ttk.Button(dong, text="Lưu mục tiêu", command=self.luu_muc_tieu).pack(side="left")
        self.tien_do = ThanhTienDo(self.tab_bua)
        self.tien_do.pack(fill="x", pady=8)
        self.tai_thuc_pham()
        self.tai_bua()

    def them_bua(self):
        """Thêm khẩu phần đã nhập vào bữa ăn của ngày được chọn."""
        def them():
            ma = self.chon_tp.get().split(" | ")[0]
            self.ql.them_khau_phan(self.ngay.get().strip(), self.loai.get(), ma, self.khoi_luong.get())
            self.tai_bua()
        self.bao_loi(them)

    def tai_bua(self):
        """Đọc các khẩu phần của ngày và cập nhật bảng cùng tổng năng lượng."""
        ngay = date.fromisoformat(self.ngay.get().strip()).isoformat()
        self.ngay_bua_hien_thi = ngay
        self.bang_bua.delete(*self.bang_bua.get_children())
        for x in self.ql.lay_bua(ngay):
            self.bang_bua.insert("", "end", iid=x["id"], values=(x["loai"], x["thuc_pham"]["ten"], x["khoi_luong"], round(x["thuc_pham"]["nang_luong"]*x["khoi_luong"]/100, 2)))
        tong = self.ql.tong_ngay(ngay)
        self.tong.config(text=f"Năng lượng: {tong['nang_luong']:.1f} kcal | Protein: {tong['protein']:.1f} g | Carb: {tong['carbohydrate']:.1f} g | Béo: {tong['chat_beo']:.1f} g")
        self.tien_do.cap_nhat(tong["nang_luong"], self.ql.muc_tieu.get(self.ql.nguoi_dung["ten"]))

    def xoa_bua(self):
        """Xác nhận rồi xóa các khẩu phần đã chọn."""
        if not self.kiem_tra_ngay_bua():
            return
        chon = self.bang_bua.selection()
        if not chon:
            messagebox.showwarning("Chọn khẩu phần", "Hãy chọn ít nhất một khẩu phần cần xóa.")
            return
        if messagebox.askyesno("Xác nhận", f"Bạn có chắc muốn xóa {len(chon)} khẩu phần đã chọn?"):
            self.bao_loi(lambda:(self.ql.xoa_nhieu_khau_phan(chon), self.tai_bua()))

    def chon_tat_ca_bua(self, event):
        """Chọn tất cả dòng khẩu phần khi người dùng nhấn Ctrl+A."""
        self.bang_bua.selection_set(self.bang_bua.get_children())
        return "break"

    def kiem_tra_ngay_bua(self):
        """Bảo đảm bảng đang hiển thị đúng ngày trước khi sửa hoặc xóa."""
        try:
            ngay = date.fromisoformat(self.ngay.get().strip()).isoformat()
        except ValueError:
            messagebox.showwarning("Ngày không hợp lệ", "Hãy nhập ngày theo dạng YYYY-MM-DD.")
            return False
        if ngay != self.ngay_bua_hien_thi:
            messagebox.showwarning("Ngày đã thay đổi", "Bảng đang hiển thị ngày khác. Hãy nhấn Xem ngày trước khi sửa hoặc xóa.")
            return False
        return True

    def sua_bua(self):
        """Mở biểu mẫu sửa khẩu phần được chọn trong bảng bữa ăn."""
        if not self.kiem_tra_ngay_bua():
            return
        chon = self.bang_bua.selection()
        if not chon:
            messagebox.showwarning("Chọn khẩu phần", "Hãy chọn khẩu phần cần sửa.")
            return
        if len(chon) != 1:
            messagebox.showwarning("Chọn khẩu phần", "Hãy chọn đúng một khẩu phần để sửa.")
            return
        dong = next((x for x in self.ql.lay_bua(self.ngay_bua_hien_thi) if x["id"] == chon[0]), None)
        if dong is None:
            messagebox.showwarning("Không tìm thấy", "Khẩu phần đã thay đổi. Hãy xem lại ngày.")
            return
        def luu(loai, ma_tp, khoi_luong, ngay):
            self.ql.sua_khau_phan(chon[0], khoi_luong, loai=loai, ma_thuc_pham=ma_tp, ngay=ngay)
            self.ngay.delete(0, "end")
            self.ngay.insert(0, date.fromisoformat(ngay).isoformat())
            self.tai_bua()
        self.mo_form_sua_mon(dong, luu, co_ngay=True)

    def mo_form_sua_mon(self, dong, xu_ly_luu, co_ngay=False):
        """Tạo hộp thoại sửa bữa, thực phẩm, khối lượng và ngày nếu có."""
        cua_so = tk.Toplevel(self.root)
        cua_so.title("Sửa khẩu phần" if co_ngay else "Sửa món thực đơn")
        cua_so.transient(self.root)
        cua_so.grab_set()
        hang = 0
        if co_ngay:
            ttk.Label(cua_so, text="Ngày (YYYY-MM-DD)").grid(row=hang, column=0, padx=10, pady=5, sticky="w")
            ngay = ttk.Entry(cua_so, width=40)
            ngay.insert(0, dong["ngay"])
            ngay.grid(row=hang, column=1, padx=10, pady=5)
            hang += 1
        ttk.Label(cua_so, text="Bữa").grid(row=hang, column=0, padx=10, pady=5, sticky="w")
        loai = ttk.Combobox(cua_so, values=("Sáng", "Trưa", "Tối", "Phụ"), state="readonly", width=37)
        loai.set(dong["loai"])
        loai.grid(row=hang, column=1, padx=10, pady=5)
        hang += 1
        ttk.Label(cua_so, text="Thực phẩm").grid(row=hang, column=0, padx=10, pady=5, sticky="w")
        # Giữ bản chụp cũ nếu chỉ muốn sửa bữa, ngày hoặc khối lượng.
        giu_cu = "Giữ thực phẩm đã lưu: " + dong["thuc_pham"]["ten"]
        ds = [giu_cu] + [x["ma"] + " | " + x["ten"] for x in sorted(self.ql.thuc_pham, key=lambda x:x["ma"].casefold())]
        tp = ttk.Combobox(cua_so, values=ds, state="readonly", width=37)
        tp.current(0)
        tp.grid(row=hang, column=1, padx=10, pady=5)
        hang += 1
        ttk.Label(cua_so, text="Khối lượng (g)").grid(row=hang, column=0, padx=10, pady=5, sticky="w")
        luong = ttk.Entry(cua_so, width=40)
        luong.insert(0, str(dong["khoi_luong"]))
        luong.grid(row=hang, column=1, padx=10, pady=5)
        def luu():
            ma_tp = None if tp.get() == giu_cu else tp.get().split(" | ", 1)[0]
            try:
                xu_ly_luu(loai.get(), ma_tp, luong.get(), ngay.get().strip() if co_ngay else None)
            except (ValueError, OSError, PermissionError, KeyError) as loi:
                messagebox.showerror("Không thể lưu", str(loi), parent=cua_so)
                return
            cua_so.destroy()
        ttk.Button(cua_so, text="Lưu", command=luu).grid(row=hang+1, column=0, columnspan=2, pady=10)

    def luu_muc_tieu(self):
        """Kiểm tra và lưu mục tiêu năng lượng cho tài khoản hiện tại."""
        def luu():
            self.ql.luu_muc_tieu(self.o_muc_tieu.get())
            self.tai_bua()
            self.hien_thuc_don()
        self.bao_loi(luu)

    def tao_tab_thuc_don(self):
        """Tạo trang lập thực đơn theo ngày và hiển thị mục tiêu năng lượng."""
        self.muc_thuc_don = []
        self.thuc_don_chua_luu = False
        hang = ttk.Frame(self.tab_thuc_don)
        hang.pack(fill="x", pady=5)
        ttk.Label(hang, text="Ngày (YYYY-MM-DD):").pack(side="left")
        self.ngay_td = ttk.Entry(hang, width=13)
        self.ngay_td.insert(0, date.today().isoformat())
        self.ngay_td.pack(side="left", padx=5)
        ttk.Button(hang, text="Mở thực đơn", command=lambda:self.bao_loi(self.mo_thuc_don)).pack(side="left")
        ttk.Button(hang, text="Lưu thực đơn", command=lambda:self.bao_loi(self.luu_thuc_don)).pack(side="left", padx=5)
        ttk.Button(hang, text="Xóa thực đơn", command=lambda:self.bao_loi(self.xoa_thuc_don)).pack(side="left")
        form = ttk.Frame(self.tab_thuc_don)
        form.pack(fill="x", pady=5)
        self.loai_td = ttk.Combobox(form, values=("Sáng", "Trưa", "Tối", "Phụ"), state="readonly", width=8)
        self.loai_td.set("Sáng")
        self.loai_td.pack(side="left")
        ttk.Label(form, text="Nhóm:").pack(side="left", padx=(8, 2))
        self.loc_nhom_td = ttk.Combobox(form, state="readonly", width=17)
        self.loc_nhom_td.set("Tất cả nhóm")
        self.loc_nhom_td.pack(side="left")
        self.loc_nhom_td.bind("<<ComboboxSelected>>", self.cap_nhat_nhom_thuc_don)
        ttk.Label(form, text="Thực phẩm:").pack(side="left", padx=(8, 2))
        self.chon_tp_td = ttk.Combobox(form, state="readonly", width=27)
        self.chon_tp_td.pack(side="left", padx=5)
        ttk.Label(form, text="Khối lượng (g):").pack(side="left")
        self.khoi_luong_td = ttk.Entry(form, width=10)
        self.khoi_luong_td.insert(0, "100")
        self.khoi_luong_td.pack(side="left", padx=5)
        ttk.Button(form, text="Thêm món", command=lambda:self.bao_loi(self.them_mon_td)).pack(side="left")
        self.bang_td = ttk.Treeview(self.tab_thuc_don, columns=("loai", "ten", "luong", "kcal"), show="headings")
        for cot, ten in (("loai", "Bữa"), ("ten", "Thực phẩm"), ("luong", "Khối lượng (g)"), ("kcal", "Năng lượng (kcal)")):
            self.bang_td.heading(cot, text=ten)
            self.bang_td.column(cot, width=170)
        self.bang_td.pack(fill="both", expand=True, pady=8)
        nut = ttk.Frame(self.tab_thuc_don)
        nut.pack(fill="x")
        ttk.Button(nut, text="Sửa món chọn", command=self.sua_mon_td).pack(side="left", padx=(0, 5))
        ttk.Button(nut, text="Xóa món chọn", command=self.xoa_mon_td).pack(side="left")
        ttk.Button(nut, text="Gợi ý ngẫu nhiên", command=lambda:self.bao_loi(self.goi_y_td)).pack(side="left", padx=5)
        self.tong_thuc_don = ttk.Label(self.tab_thuc_don, text="")
        self.tong_thuc_don.pack(anchor="w", pady=4)
        ttk.Button(self.tab_thuc_don, text="Đặt mục tiêu kcal/ngày", command=self.dat_muc_tieu_thuc_don).pack(anchor="w")
        self.tien_do_thuc_don = ThanhTienDo(self.tab_thuc_don, mo_ta="Dự kiến")
        self.tien_do_thuc_don.pack(fill="x", pady=4)
        ttk.Label(self.tab_thuc_don, text="Gợi ý chỉ tính kcal; không đảm bảo cân bằng, dị ứng hoặc phù hợp sức khỏe. Hãy tự kiểm tra trước khi áp dụng.").pack(anchor="w", pady=4)
        self.tai_thuc_pham()
        self.hien_thuc_don()

    def dat_muc_tieu_thuc_don(self):
        """Nhập mục tiêu năng lượng và đồng bộ hai trang thực đơn, bữa ăn."""
        gia_tri = simpledialog.askstring("Mục tiêu", "Nhập mục tiêu năng lượng mỗi ngày (kcal):", parent=self.root)
        if gia_tri is None:
            return
        def luu():
            self.ql.luu_muc_tieu(gia_tri)
            self.o_muc_tieu.delete(0, "end")
            self.o_muc_tieu.insert(0, str(self.ql.muc_tieu[self.ql.nguoi_dung["ten"]]))
            self.tai_bua()
            self.hien_thuc_don()
        self.bao_loi(luu)

    def hien_thuc_don(self):
        """Hiển thị món đang soạn và tính tổng các chỉ số dự kiến."""
        self.bang_td.delete(*self.bang_td.get_children())
        tong = {k: 0.0 for k in ("nang_luong", "protein", "carbohydrate", "chat_beo")}
        for i, dong in enumerate(self.muc_thuc_don):
            tp = dong["thuc_pham"]
            for k in tong:
                tong[k] += tp[k] * dong["khoi_luong"] / 100
            self.bang_td.insert("", "end", iid=str(i), values=(dong["loai"], tp["ten"], dong["khoi_luong"], round(tp["nang_luong"] * dong["khoi_luong"] / 100, 1)))
        self.tong_thuc_don.config(text=f"Dự kiến: {tong['nang_luong']:.1f} kcal | Protein: {tong['protein']:.1f} g | Carb: {tong['carbohydrate']:.1f} g | Béo: {tong['chat_beo']:.1f} g")
        self.tien_do_thuc_don.cap_nhat(tong["nang_luong"], self.ql.muc_tieu.get(self.ql.nguoi_dung["ten"]))

    def them_mon_td(self):
        """Thêm món được chọn vào thực đơn đang soạn."""
        ma = self.chon_tp_td.get().split(" | ")[0]
        tp = next((x for x in self.ql.thuc_pham if x["ma"] == ma), None)
        luong = float(self.khoi_luong_td.get())
        import math
        if tp is None or not math.isfinite(luong) or luong <= 0:
            raise ValueError("Chọn thực phẩm và nhập khối lượng hợp lệ lớn hơn 0.")
        self.muc_thuc_don.append({"loai": self.loai_td.get(), "thuc_pham": dict(tp), "khoi_luong": luong})
        # Đánh dấu để nhắc người dùng lưu trước khi rời màn hình.
        self.thuc_don_chua_luu = True
        self.hien_thuc_don()

    def xoa_mon_td(self):
        """Xóa những món được chọn khỏi thực đơn đang soạn."""
        chon = self.bang_td.selection()
        if chon:
            for vi_tri in sorted((int(x) for x in chon), reverse=True):
                self.muc_thuc_don.pop(vi_tri)
            self.thuc_don_chua_luu = True
            self.hien_thuc_don()

    def sua_mon_td(self):
        """Mở biểu mẫu để sửa món được chọn trong thực đơn."""
        chon = self.bang_td.selection()
        if len(chon) != 1:
            messagebox.showwarning("Chọn món", "Hãy chọn đúng một món trong thực đơn để sửa.")
            return
        vi_tri = int(chon[0])
        dong = self.muc_thuc_don[vi_tri]
        def luu(loai, ma_tp, khoi_luong, ngay):
            import math
            khoi_luong = float(khoi_luong)
            if not math.isfinite(khoi_luong) or khoi_luong <= 0:
                raise ValueError("Khối lượng phải là số hữu hạn lớn hơn 0.")
            if loai not in ("Sáng", "Trưa", "Tối", "Phụ"):
                raise ValueError("Loại bữa không hợp lệ.")
            tp = dong["thuc_pham"] if ma_tp is None else next((x for x in self.ql.thuc_pham if x["ma"] == ma_tp), None)
            if tp is None:
                raise ValueError("Không tìm thấy thực phẩm trong danh mục.")
            self.muc_thuc_don[vi_tri] = {"loai": loai, "thuc_pham": dict(tp), "khoi_luong": khoi_luong}
            self.thuc_don_chua_luu = True
            self.hien_thuc_don()
        self.mo_form_sua_mon(dong, luu)

    def mo_thuc_don(self):
        """Tải thực đơn đã lưu của ngày sau khi kiểm tra thay đổi chưa lưu."""
        if not self.kiem_tra_thuc_don_chua_luu():
            return
        td = self.ql.lay_thuc_don(self.ngay_td.get().strip())
        self.muc_thuc_don = list(td["muc"]) if td else []
        self.thuc_don_chua_luu = False
        self.hien_thuc_don()
        if td is None:
            messagebox.showinfo("Thực đơn", "Chưa có thực đơn cho ngày này.")

    def luu_thuc_don(self):
        """Kiểm tra và lưu thực đơn theo ngày của người dùng."""
        ngay = self.ngay_td.get().strip()
        da_co = self.ql.lay_thuc_don(ngay) is not None
        if da_co and not messagebox.askyesno("Xác nhận", "Thay thế thực đơn đã lưu cho ngày này?"):
            return
        muc = [{"loai": x["loai"], "thuc_pham": x["thuc_pham"], "khoi_luong": x["khoi_luong"]} for x in self.muc_thuc_don]
        self.ql.luu_thuc_don(ngay, muc, ghi_de=da_co)
        self.thuc_don_chua_luu = False
        messagebox.showinfo("Thực đơn", "Đã lưu thực đơn.")

    def xoa_thuc_don(self):
        """Xóa thực đơn của người dùng theo ngày sau khi xác nhận."""
        if messagebox.askyesno("Xác nhận", "Xóa thực đơn đã lưu của ngày này?"):
            self.ql.xoa_thuc_don(self.ngay_td.get().strip())
            self.muc_thuc_don = []
            self.thuc_don_chua_luu = False
            self.hien_thuc_don()

    def goi_y_td(self):
        """Tạo và hiển thị thực đơn gợi ý dựa trên mục tiêu năng lượng."""
        if self.muc_thuc_don and not messagebox.askyesno("Xác nhận", "Thay các món đang soạn bằng gợi ý ngẫu nhiên?"):
            return
        ds = self.ql.goi_y_thuc_don()
        self.muc_thuc_don = [{"loai": x["loai"], "thuc_pham": dict(next(tp for tp in self.ql.thuc_pham if tp["ma"] == x["ma"])), "khoi_luong": x["khoi_luong"]} for x in ds]
        self.thuc_don_chua_luu = True
        self.hien_thuc_don()

    def kiem_tra_thuc_don_chua_luu(self):
        """Hỏi xác nhận trước khi bỏ các chỉnh sửa chưa lưu."""
        if getattr(self, "thuc_don_chua_luu", False):
            return messagebox.askyesno("Thực đơn chưa lưu", "Có thay đổi chưa lưu. Bạn muốn bỏ các thay đổi này?")
        return True

    def tao_tab_thong_ke(self):
        """Tạo trang thống kê năng lượng và nút xuất báo cáo CSV."""
        top = ttk.Frame(self.tab_tk)
        top.pack(fill="x")
        ttk.Label(top, text="Ngày bắt đầu (YYYY-MM-DD):").pack(side="left")
        self.ngay_dau = ttk.Entry(top, width=14)
        self.ngay_dau.insert(0, (date.today()-timedelta(days=6)).isoformat())
        self.ngay_dau.pack(side="left", padx=5)
        ttk.Button(top, text="Xem 7 ngày", command=lambda:self.bao_loi(self.ve_thong_ke)).pack(side="left")
        ttk.Button(top, text="Xuất CSV", command=self.xuat).pack(side="left", padx=5)
        self.canvas = tk.Canvas(self.tab_tk, bg="white", height=350)
        self.canvas.pack(fill="both", expand=True, pady=10)
        self.canvas.bind("<Configure>", lambda e:self.bao_loi(self.ve_thong_ke))
        self.nhan_tk = ttk.Label(self.tab_tk)
        self.nhan_tk.pack(anchor="w")
        self.ve_thong_ke()

    def cac_ngay(self):
        """Trả về bảy ngày liên tiếp bắt đầu từ ngày người dùng chọn."""
        dau = date.fromisoformat(self.ngay_dau.get().strip())
        try:
            return [(dau + timedelta(days=i)).isoformat() for i in range(7)]
        except OverflowError as loi:
            raise ValueError("Ngày bắt đầu quá lớn để tính tiếp 7 ngày.") from loi

    def ve_thong_ke(self):
        """Vẽ biểu đồ năng lượng bảy ngày và tính giá trị trung bình."""
        ngay = self.cac_ngay()
        gia_tri = [self.ql.tong_ngay(n)["nang_luong"] for n in ngay]
        self.canvas.delete("all")
        w, h = max(self.canvas.winfo_width(), 400), max(self.canvas.winfo_height(), 250)
        lon = max(max(gia_tri), 1)
        for i, gt in enumerate(gia_tri):
            x = 40 + i * (w-80)/7
            rong = (w-80)/7 * .6
            cao = gt/lon*(h-90)
            self.canvas.create_rectangle(x, h-40-cao, x+rong, h-40, fill="#65a6bc", outline="")
            self.canvas.create_text(x+rong/2, h-23, text=ngay[i][5:])
            self.canvas.create_text(x+rong/2, h-50-cao, text=f"{gt:.0f}")
        self.nhan_tk.config(text=f"Tổng 7 ngày: {sum(gia_tri):.1f} kcal — trung bình cả 7 ngày: {sum(gia_tri)/7:.1f} kcal/ngày")

    def xuat(self):
        """Chọn nơi lưu và xuất thống kê ra file CSV."""
        def thuc_hien():
            ngay = self.cac_ngay()
            duong_dan = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV", "*.csv")])
            if duong_dan:
                self.ql.xuat_csv(duong_dan, ngay)
                messagebox.showinfo("Xuất báo cáo", "Đã xuất báo cáo CSV.")
        self.bao_loi(thuc_hien)


def main():
    """Khởi động ứng dụng và vòng lặp xử lý sự kiện của Tkinter."""
    root = tk.Tk()
    try:
        UngDung(root)
        root.mainloop()
    except (ValueError, OSError) as loi:
        messagebox.showerror("Không thể khởi động", str(loi))
        root.destroy()
        sys.exit(1)


if __name__ == "__main__":
    main()
