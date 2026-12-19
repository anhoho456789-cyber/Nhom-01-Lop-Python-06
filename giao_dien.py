"""Nguyễn Quốc Vũ phụ trách giao diện, biểu mẫu và biểu đồ."""

from contextlib import contextmanager
from datetime import date
import sys
import base64
from io import BytesIO
from math import cos, radians, sin
from pathlib import Path
import tkinter as tk
from tkinter import font, ttk

from du_lieu import LOAI_BUA, MucTieu, bo_dau_tu_khoa


NEN = "#F1F5F3"
MAT = "#FFFFFF"
CHU = "#142B2C"
PHU = "#506866"
VIEN = "#D7E4DF"
XANH = "#126957"
XANH_NHAT = "#DBEFE8"
DO = "#A12D35"
THANH_BEN = "#142F35"
CHU_THANH_BEN = "#BBD3D2"
NEN_HO_SO = "#1D3D43"
FONT = "Segoe UI"
FONT_TAI_KHOAN = (FONT, 12)
ANH_DANG_NHAP = Path(__file__).resolve().parent / "data" / "nen_dang_nhap.png"
NEN_DANG_NHAP = "#EDF2E9"
MAT_DANG_NHAP = "#FFFEFA"
BAN_KINH_DANG_NHAP = 22
CUNG_DANG_NHAP = tuple(
    (BAN_KINH_DANG_NHAP * (1 - sin(radians(goc))), BAN_KINH_DANG_NHAP * (1 - cos(radians(goc))))
    for goc in range(90, -1, -5)
)


def toa_do_cung_dang_nhap(x, y, chieu_x, chieu_y, dao=False):
    """Đặt cùng một cung bo vào các góc của ảnh và mặt thẻ."""
    cac_diem = reversed(CUNG_DANG_NHAP) if dao else CUNG_DANG_NHAP
    return [toa_do for dx, dy in cac_diem for toa_do in (x + chieu_x * dx, y + chieu_y * dy)]


@contextmanager
def dpi_windows():
    """Vẽ Tkinter theo DPI của Windows trong luồng chạy giao diện."""
    if sys.platform != "win32":
        yield
        return

    from ctypes import WinDLL, c_void_p

    user32 = WinDLL("user32")
    dat_dpi = getattr(user32, "SetThreadDpiAwarenessContext", None)
    truoc_do = None
    if dat_dpi is not None:
        dat_dpi.argtypes = (c_void_p,)
        dat_dpi.restype = c_void_p
        # Giữ thiết lập HiDPI nếu trình chạy Python đã cấu hình DPI.
        if not user32.IsProcessDPIAware():
            truoc_do = dat_dpi(-2)  # DPI_AWARENESS_CONTEXT_SYSTEM_AWARE
    try:
        yield
    finally:
        if truoc_do:
            dat_dpi(truoc_do)


def cai_giao_dien(root):
    """Tạo chủ đề sáng với mặt thẻ trắng và thanh điều hướng đậm."""
    root.configure(background=NEN)
    root.option_add("*TCombobox*Listbox.font", (FONT, 10))
    root.option_add("*TCombobox*Listbox.background", MAT)
    root.option_add("*TCombobox*Listbox.foreground", CHU)
    root.option_add("*TCombobox*Listbox.selectBackground", XANH_NHAT)
    root.option_add("*TCombobox*Listbox.selectForeground", CHU)
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", font=(FONT, 10), foreground=CHU, background=NEN)
    style.configure("TLabel", foreground=CHU)
    style.configure("Title.TLabel", font=(FONT, 25, "bold"))
    style.configure("Section.TLabel", font=(FONT, 13, "bold"))
    style.configure("Muted.TLabel", foreground=PHU)
    style.configure("Card.TFrame", background=MAT)
    style.configure("Card.TLabel", background=MAT)
    style.configure("CardTitle.TLabel", background=MAT, font=(FONT, 13, "bold"))
    style.configure("Login.TFrame", background=MAT_DANG_NHAP)
    style.configure("Login.TLabel", background=MAT_DANG_NHAP, foreground=CHU)
    style.configure("LoginTitle.TLabel", background=MAT_DANG_NHAP, foreground=THANH_BEN,
                    font=(FONT, 26, "bold"))
    style.configure("LoginMuted.TLabel", background=MAT_DANG_NHAP, foreground=PHU)
    style.configure("LoginError.TLabel", background=MAT_DANG_NHAP, foreground=DO)
    style.configure("LoginSuccess.TLabel", background=MAT_DANG_NHAP, foreground=XANH)
    style.configure("Login.TCheckbutton", background=MAT_DANG_NHAP, foreground=CHU)
    style.configure("Card.TCheckbutton", background=MAT, foreground=CHU)
    style.configure("CardMuted.TLabel", background=MAT, foreground=PHU)
    style.configure("DialogTitle.TLabel", background=MAT, font=(FONT, 17, "bold"))
    style.configure("Error.Card.TLabel", background=MAT, foreground=DO)
    style.configure("Success.Card.TLabel", background=MAT, foreground=XANH)
    style.configure("Sidebar.TFrame", background=THANH_BEN)
    style.configure("Brand.TLabel", background=THANH_BEN, foreground=MAT, font=(FONT, 17, "bold"))
    style.configure("Profile.TFrame", background=NEN_HO_SO)
    style.configure("ProfileName.TLabel", background=NEN_HO_SO, foreground=MAT, font=(FONT, 10, "bold"))
    style.configure("ProfileRole.TLabel", background=NEN_HO_SO, foreground=CHU_THANH_BEN, font=(FONT, 9))
    style.configure("Profile.TMenubutton", background=NEN_HO_SO, foreground=MAT,
                    arrowcolor=CHU_THANH_BEN, borderwidth=0, bordercolor=NEN_HO_SO,
                    lightcolor=NEN_HO_SO, darkcolor=NEN_HO_SO, padding=(5, 5), width=0)
    style.map("Profile.TMenubutton", background=[("active", "#31555A")])
    style.configure("TButton", width=0, padding=(10, 6), borderwidth=1, background=MAT, bordercolor=VIEN)
    style.map("TButton", background=[("pressed", VIEN), ("active", NEN)])
    style.configure("Accent.TButton", background=XANH, foreground=MAT, bordercolor=XANH)
    style.map("Accent.TButton", background=[("pressed", "#084537"), ("active", "#0D5949")])
    style.configure("Danger.TButton", background=DO, foreground=MAT, bordercolor=DO)
    style.map("Danger.TButton", background=[("pressed", "#73202A"), ("active", "#87262E")])
    style.configure("LoginPrimary.TButton", background="#2A6D57", foreground=MAT, padding=(12, 7),
                    bordercolor="#2A6D57", lightcolor="#2A6D57", darkcolor="#2A6D57")
    style.map("LoginPrimary.TButton", background=[("pressed", "#184B3C"), ("active", "#215D4B")])
    style.configure("LoginSecondary.TButton", background=MAT_DANG_NHAP, foreground="#205845",
                    padding=(10, 5), borderwidth=0, bordercolor=MAT_DANG_NHAP,
                    lightcolor=MAT_DANG_NHAP, darkcolor=MAT_DANG_NHAP)
    style.map("LoginSecondary.TButton", background=[("pressed", "#E3EBE0"), ("active", "#EDF2E9")])
    style.configure("Nav.TButton", anchor="w", padding=(12, 9), background=THANH_BEN,
                    foreground=MAT, bordercolor=THANH_BEN, borderwidth=0)
    style.map("Nav.TButton", background=[("active", "#24464D")])
    style.configure("Current.Nav.TButton", background="#28544F", bordercolor="#3D6C63",
                    borderwidth=1, font=(FONT, 10, "bold"))
    style.map("Current.Nav.TButton", background=[("active", "#35615B")])
    style.configure("TEntry", padding=(6, 5), fieldbackground=MAT, bordercolor=VIEN)
    style.configure("Account.TEntry", padding=(10, 7), fieldbackground=MAT)
    style.map("Account.TEntry", bordercolor=[("focus", XANH)])
    style.configure("Login.TEntry", padding=(10, 7), fieldbackground="#FCFDF9", bordercolor="#CCD9CD")
    style.map("Login.TEntry", bordercolor=[("focus", "#548674")], lightcolor=[("focus", "#548674")],
              darkcolor=[("focus", "#548674")])
    style.map("FoodCode.TEntry", bordercolor=[("invalid", DO), ("focus", XANH)])
    style.configure("TCombobox", padding=(5, 4), arrowsize=14, bordercolor=VIEN)
    style.map("TCombobox", fieldbackground=[("readonly", MAT)], selectbackground=[("readonly", MAT)],
              selectforeground=[("readonly", CHU)])
    cao_dong = font.Font(root=root, family=FONT, size=10).metrics("linespace") + 9
    style.configure("Treeview", rowheight=max(29, cao_dong), fieldbackground=MAT,
                    background=MAT, bordercolor=VIEN)
    style.configure("Treeview.Heading", padding=(7, 6), background=XANH_NHAT,
                    foreground=CHU, font=(FONT, 10, "bold"), bordercolor=VIEN)
    style.map("Treeview", background=[("selected", XANH_NHAT)], foreground=[("selected", CHU)])
    style.configure("Horizontal.TProgressbar", background=XANH, troughcolor=VIEN, bordercolor=VIEN)
    style.configure("App.TNotebook", borderwidth=0, tabmargins=0)
    style.layout("App.TNotebook.Tab", [])


def go_khong_dau(o):
    """Chỉ dùng bàn phím US tạm thời khi ô tên hoặc email đang dùng Telex của Windows."""
    if sys.platform != "win32":
        return

    from ctypes import WinDLL, c_void_p, c_uint

    user32 = WinDLL("user32")
    hien_tai = user32.GetKeyboardLayout
    hien_tai.restype = c_void_p
    chon = user32.ActivateKeyboardLayout
    chon.argtypes = (c_void_p, c_uint)
    chon.restype = c_void_p
    telex, tieng_anh = 0x0409042A, 0x04090409
    ban_dau = None

    def bat_dau(event):
        nonlocal ban_dau
        if hien_tai(0) == telex:
            # Chỉ chọn bố cục đã có sẵn, không cài thêm bàn phím.
            ban_dau = chon(tieng_anh, 0)

    def ket_thuc(event):
        nonlocal ban_dau
        if ban_dau and hien_tai(0) == tieng_anh:
            chon(ban_dau, 0)
        ban_dau = None

    o.bind("<FocusIn>", bat_dau, add="+")
    o.bind("<FocusOut>", ket_thuc, add="+")
    o.bind("<Destroy>", ket_thuc, add="+")


def nut_hien_mat_khau(parent, *cac_o, style="Card.TCheckbutton"):
    """Tạo ô tích bật hoặc tắt hiển thị cho các ô mật khẩu trong biểu mẫu."""
    hien = tk.BooleanVar(parent, value=False)

    def doi_cach_hien():
        for o in cac_o:
            o.configure(show="" if hien.get() else "•")

    nut = ttk.Checkbutton(parent, text="Hiện mật khẩu", variable=hien,
                          command=doi_cach_hien, style=style)
    return nut


def nhan_tu_xuong_dong(nhan, khung, le=0):
    """Cho nhãn xuống dòng theo chiều rộng được cấp cho khu vực hiển thị."""
    def doi_co(event):
        rong = max(1, event.width - le)
        if event.width > 1 and str(nhan.cget("wraplength")) != str(rong):
            nhan.configure(wraplength=rong)

    khung.bind("<Configure>", doi_co, add="+")


# --- Ảnh đại diện và màn hình đăng nhập ---

def nap_anh_dai_dien(duong_dan):
    """Thu ảnh người dùng chọn về ảnh PNG vuông để lưu trong hồ sơ."""
    try:
        from PIL import Image, ImageOps
    except ImportError as loi:
        raise ValueError("Để chọn ảnh đại diện, hãy chạy python -m pip install Pillow.") from loi

    try:
        with Image.open(duong_dan, formats=("PNG", "JPEG", "WEBP")) as anh:
            if anh.width * anh.height > 25_000_000:
                raise ValueError("Ảnh quá lớn. Hãy chọn ảnh dưới 25 megapixel.")
            anh_vua = ImageOps.fit(ImageOps.exif_transpose(anh).convert("RGB"), (128, 128),
                                  method=Image.Resampling.LANCZOS)
        du_lieu = BytesIO()
        anh_vua.save(du_lieu, format="PNG")
        return base64.b64encode(du_lieu.getvalue()).decode("ascii")
    except (OSError, Image.DecompressionBombError) as loi:
        raise ValueError("Không thể đọc ảnh. Hãy chọn ảnh PNG, JPG hoặc WebP hợp lệ.") from loi


class AnhDaiDien(tk.Canvas):
    """Hiển thị avatar tròn cùng kích thước dù đã có ảnh hay dùng chữ cái."""

    def __init__(self, parent, co=128, nen=MAT):
        super().__init__(parent, width=co, height=co, background=nen, highlightthickness=0,
                         takefocus=False)
        self.co = co
        self.create_oval(1, 1, co - 1, co - 1, fill="#DCEFE7", outline="")
        self.chu = self.create_text(co / 2, co / 2, fill="#215745",
                                    font=(FONT, -round(co * 0.34), "bold"))
        self.hinh = self.create_image(co / 2, co / 2)
        self.anh = None

    def cap_nhat(self, du_lieu, ten):
        self.anh = None
        if du_lieu:
            try:
                from PIL import Image, ImageDraw, ImageTk

                with Image.open(BytesIO(base64.b64decode(du_lieu)), formats=("PNG",)) as anh:
                    if anh.size != (128, 128):
                        raise ValueError("Kích thước ảnh đại diện không hợp lệ.")
                    anh = anh.convert("RGBA").resize((self.co, self.co), Image.Resampling.LANCZOS)
                co_mat_na = self.co * 3
                mat_na = Image.new("L", (co_mat_na, co_mat_na))
                ImageDraw.Draw(mat_na).ellipse((1, 1, co_mat_na - 2, co_mat_na - 2), fill=255)
                anh.putalpha(mat_na.resize(anh.size, Image.Resampling.LANCZOS))
                self.anh = ImageTk.PhotoImage(anh, master=self)
            except (ImportError, ValueError, OSError, tk.TclError):
                pass
        cac_tu = ten.split()
        chu_cai = (cac_tu[0][0] + cac_tu[-1][0] if len(cac_tu) > 1 else ten[:1]).upper()
        self.itemconfigure(self.chu, text="" if self.anh else chu_cai)
        self.itemconfigure(self.hinh, image=self.anh or "")


class AnhNenDangNhap(tk.Canvas):
    """Hiển thị ảnh phủ khung và giữ điểm nhìn giữa ảnh khi đổi kích thước."""

    def __init__(self, parent):
        super().__init__(parent, background=THANH_BEN, highlightthickness=0, takefocus=False)
        try:
            anh_goc = tk.PhotoImage(master=self, file=str(ANH_DANG_NHAP))
        except tk.TclError:
            self.co_anh = False
            return

        self.co_anh = True
        self.cac_anh = [anh_goc]
        duong_dan_vua = ANH_DANG_NHAP.with_name("nen_dang_nhap_vua.png")
        try:
            self.cac_anh.insert(0, tk.PhotoImage(master=self, file=str(duong_dan_vua)))
        except tk.TclError:
            pass
        self.anh_hien_thi = anh_goc
        self.hinh = self.create_image(0, 0, image=anh_goc)
        self.goc_tren = self.create_polygon([0] * 6, fill=NEN_DANG_NHAP, outline="")
        self.goc_duoi = self.create_polygon([0] * 6, fill=NEN_DANG_NHAP, outline="")
        self.bind("<Configure>", self.doi_kich_thuoc)

    def doi_kich_thuoc(self, event):
        rong, cao = event.width, event.height
        anh = next((anh for anh in self.cac_anh if anh.width() >= rong and anh.height() >= cao),
                   self.cac_anh[-1])
        if anh is not self.anh_hien_thi:
            self.itemconfigure(self.hinh, image=anh)
            self.anh_hien_thi = anh
        self.coords(self.hinh, rong / 2, cao / 2)
        self.coords(self.goc_tren, 0, 0, *toa_do_cung_dang_nhap(0, 0, 1, 1))
        self.coords(self.goc_duoi, 0, cao, *toa_do_cung_dang_nhap(0, cao, 1, -1))


class KhungDangNhap(tk.Canvas):
    """Đặt ảnh và biểu mẫu trên một mặt thẻ co giãn ở giữa cửa sổ."""

    def __init__(self, parent):
        super().__init__(parent, background=NEN_DANG_NHAP, highlightthickness=0, takefocus=False)
        self.the = self.create_polygon([0] * 6, fill=MAT_DANG_NHAP, outline="")
        self.anh = AnhNenDangNhap(self)
        self.noi_dung = ttk.Frame(self, style="Login.TFrame")
        self.he_so = max(1, self.winfo_fpixels("1i") / 144)
        self.bind("<Configure>", self.bo_tri)

    def bo_tri(self, event):
        if event.width < 100 or event.height < 100:
            return
        rong = min(round((1020 if self.anh.co_anh else 460) * self.he_so), event.width - 84)
        cao = min(round(570 * self.he_so), event.height - 52)
        x, y = (event.width - rong) // 2, (event.height - cao) // 2
        self.coords(self.the,
                    *toa_do_cung_dang_nhap(x, y, 1, 1),
                    *toa_do_cung_dang_nhap(x + rong, y, -1, 1, dao=True),
                    *toa_do_cung_dang_nhap(x + rong, y + cao, -1, -1),
                    *toa_do_cung_dang_nhap(x, y + cao, 1, -1, dao=True))
        cot_anh = round(rong * 0.46) if self.anh.co_anh else 0
        if cot_anh:
            self.anh.place(x=x, y=y, width=cot_anh, height=cao)
        self.noi_dung.place(x=x + cot_anh + 16, y=y + 10, width=rong - cot_anh - 32, height=cao - 20)


    def tao_form(self, dang_nhap, dang_ky, lan_dau, ten_co_san, thong_bao):
        """Lấy thông tin đăng nhập và hiển thị lỗi ngay trên biểu mẫu."""
        khung = ttk.Frame(self.noi_dung, padding=(10, 5), style="Login.TFrame")
        khung.place(relx=0.5, rely=0.5, relwidth=0.9, anchor="center")
        khung.columnconfigure(0, weight=1)
        ttk.Label(khung, text="Sổ Bữa Ăn", style="LoginTitle.TLabel", anchor="center").grid(
            row=0, column=0, sticky="ew")
        mo_ta = ttk.Label(khung, text="Đăng nhập để mở nhật ký dinh dưỡng",
                          style="LoginMuted.TLabel", anchor="center", justify="center")
        mo_ta.grid(row=1, column=0, sticky="ew", pady=(5, 15))
        nhan_tu_xuong_dong(mo_ta, khung, le=20)
        ttk.Label(khung, text="Tên đăng nhập", style="Login.TLabel").grid(row=2, column=0, sticky="w")
        ten = ttk.Entry(khung, width=1, style="Login.TEntry", font=FONT_TAI_KHOAN)
        go_khong_dau(ten)
        ten.grid(row=3, column=0, sticky="ew", pady=(4, 10))
        ten.insert(0, ten_co_san)
        ttk.Label(khung, text="Mật khẩu", style="Login.TLabel").grid(row=4, column=0, sticky="w")
        mk = ttk.Entry(khung, show="•", width=1, style="Login.TEntry", font=FONT_TAI_KHOAN)
        mk.grid(row=5, column=0, sticky="ew", pady=(4, 3))
        nut_hien_mat_khau(khung, mk, style="Login.TCheckbutton").grid(row=6, column=0, sticky="w", pady=(0, 9))
        trang_thai = ttk.Label(khung, text=thong_bao, style="LoginSuccess.TLabel")
        trang_thai.grid(row=7, column=0, sticky="w", pady=(0, 8))
        nhan_tu_xuong_dong(trang_thai, khung, le=20)
        if not thong_bao:
            trang_thai.grid_remove()

        def gui(event=None):
            dang_nhap(ten.get().strip(), mk.get())

        self.mat_khau = mk
        self.trang_thai = trang_thai
        ttk.Button(khung, text="Đăng nhập", style="LoginPrimary.TButton",
                   command=gui).grid(row=8, column=0, sticky="ew")
        ttk.Button(khung, text="Tạo tài khoản", style="LoginSecondary.TButton",
                   command=dang_ky).grid(row=9, column=0, sticky="ew", pady=(4, 0))
        if lan_dau:
            ghi_chu = ttk.Label(khung, text="Tài khoản đầu tiên sẽ là quản trị viên.",
                                style="LoginMuted.TLabel", justify="center")
            ghi_chu.grid(row=10, column=0, pady=(6, 0))
            nhan_tu_xuong_dong(ghi_chu, khung, le=20)
        ten.bind("<Return>", lambda event: mk.focus_set())
        mk.bind("<Return>", gui)
        (mk if ten_co_san else ten).focus_set()

    def bao_sai_mat_khau(self):
        self.trang_thai.configure(text="Tên đăng nhập hoặc mật khẩu không đúng.", style="LoginError.TLabel")
        self.trang_thai.grid()
        self.mat_khau.selection_range(0, "end")
        self.mat_khau.focus_set()


# --- Cửa sổ nhập liệu và thông báo ---

class HopThoai(tk.Toplevel):
    """Cửa sổ chung cho biểu mẫu và thông báo trong ứng dụng."""

    def __init__(self, parent, tieu_de):
        super().__init__(parent, background=MAT)
        self.withdraw()
        self.title(tieu_de)
        self.transient(parent)
        self.resizable(False, False)
        self.bind("<Escape>", lambda event: self.destroy())
        self.khung = ttk.Frame(self, padding=(24, 18), style="Card.TFrame")
        self.khung.pack(fill="both", expand=True)
        ttk.Label(self.khung, text=tieu_de, style="DialogTitle.TLabel").pack(anchor="w", pady=(0, 12))
        self.noi_dung = ttk.Frame(self.khung, style="Card.TFrame")
        self.noi_dung.pack(fill="x")
        self.noi_dung.columnconfigure(1, weight=1)
        self.loi = ttk.Label(self.khung, style="Error.Card.TLabel", wraplength=380, justify="left")

    def them_truong(self, hang, ten, loai=ttk.Entry, gia_tri="", **tuy_chon):
        ttk.Label(self.noi_dung, text=ten, style="Card.TLabel").grid(
            row=hang, column=0, sticky="w", padx=(0, 14), pady=5)
        o = loai(self.noi_dung, **tuy_chon)
        o.grid(row=hang, column=1, sticky="ew", pady=5)
        if loai is ttk.Combobox:
            o.set(gia_tri)
        elif gia_tri != "":
            o.insert(0, str(gia_tri))
        return o

    def truong_tai_khoan(self, hang, ten, mat_khau=False):
        o = self.them_truong(hang, ten, width=26, font=FONT_TAI_KHOAN,
                             style="Account.TEntry", show="•" if mat_khau else "")
        if not mat_khau:
            go_khong_dau(o)
        return o

    def hien_loi(self, loi):
        self.loi.configure(text=str(loi))
        self.loi.pack(fill="x", before=self.thao_tac, pady=(8, 0))

    def dat_nut(self, ten, lenh, style="Accent.TButton", co_huy=True):
        self.thao_tac = ttk.Frame(self.khung, style="Card.TFrame")
        self.thao_tac.pack(fill="x", pady=(16, 0))
        nut = ttk.Button(self.thao_tac, text=ten, command=lenh, style=style)
        nut.pack(side="right")
        if co_huy:
            ttk.Button(self.thao_tac, text="Hủy", command=self.destroy).pack(side="right", padx=(0, 8))
        return nut

    def mo(self, tieu_diem):
        self.update_idletasks()
        rong, cao = self.winfo_reqwidth(), self.winfo_reqheight()
        cha = self.master
        x = cha.winfo_rootx() + (cha.winfo_width() - rong) // 2
        y = cha.winfo_rooty() + (cha.winfo_height() - cao) // 2
        if not cha.winfo_viewable():
            self.transient("")
        x = max(0, min(x, self.winfo_screenwidth() - rong - 12))
        y = max(0, min(y, self.winfo_screenheight() - cao - 70))
        self.geometry(f"+{x}+{y}")
        self.deiconify()
        self.grab_set()
        tieu_diem.focus_set()


class ThongBao:
    """Thông báo và xác nhận dùng chủ đề của ứng dụng."""

    def __init__(self, parent):
        self.parent = parent

    def hien(self, tieu_de, noi_dung, *, loi=False, nut=None, xoa=False):
        cua_so = HopThoai(self.parent, tieu_de)
        ttk.Label(cua_so.noi_dung, text=noi_dung, wraplength=375, justify="left",
                  style="Error.Card.TLabel" if loi else "Card.TLabel").pack(anchor="w")
        dong_y = False

        def chap_nhan():
            nonlocal dong_y
            dong_y = True
            cua_so.destroy()

        cua_so.dat_nut(nut or "Đóng", chap_nhan, style="Danger.TButton" if xoa else "Accent.TButton",
                       co_huy=nut is not None)
        # Xác nhận ưu tiên Hủy khi dùng bàn phím.
        tieu_diem = cua_so.thao_tac.winfo_children()[-1]
        cua_so.bind("<Return>", lambda event: (event.widget if isinstance(event.widget, ttk.Button)
                                              else tieu_diem).invoke())
        cua_so.mo(tieu_diem)
        cua_so.wait_window()
        return dong_y


# --- Hiển thị năng lượng ---

class VongNangLuong(tk.Canvas):
    """Vẽ năng lượng đã ghi và phần tương ứng với mục tiêu ngày."""

    def __init__(self, parent):
        super().__init__(parent, width=132, height=132, background=MAT, highlightthickness=0)
        self.cap_nhat(0, None)

    def cap_nhat(self, da_dung, muc_tieu):
        self.delete("all")
        self.create_oval(10, 10, 122, 122, outline=VIEN, width=8)
        if muc_tieu and da_dung:
            ti_le = min(da_dung / muc_tieu, 1)
            mau = "#A45235" if da_dung > muc_tieu else XANH
            if ti_le == 1:
                self.create_oval(10, 10, 122, 122, outline=mau, width=8)
            else:
                self.create_arc(10, 10, 122, 122, start=90, extent=-360 * ti_le,
                                style=tk.ARC, outline=mau, width=8)
        chuoi = f"{da_dung:,.0f}"
        co = min(32, max(14, 154 // len(chuoi)))
        self.create_text(66, 54, text=chuoi, fill=CHU, font=(FONT, -co, "bold"))
        self.create_text(66, 84, text="kcal đã ghi", fill=PHU, font=(FONT, -14))


class ThanhTienDo(ttk.Frame):
    """Hiển thị mức năng lượng so với mục tiêu bằng thanh tiến độ."""
    def __init__(self, parent, mo_ta="Đã ghi nhận"):
        super().__init__(parent)
        self.mo_ta = mo_ta
        self.nhan = ttk.Label(self, text="")
        self.nhan.pack(anchor="w")
        nhan_tu_xuong_dong(self.nhan, self)
        self.thanh = ttk.Progressbar(self, maximum=100)
        self.thanh.pack(fill="x", pady=5)

    def cap_nhat(self, da_dung, muc_tieu):
        """Cập nhật nội dung và tỷ lệ hiển thị trên thanh năng lượng."""
        if muc_tieu is None:
            self.nhan.config(text=f"{self.mo_ta} {da_dung:.1f} kcal — hãy đặt mục tiêu để so sánh.")
            self.thanh["value"] = 0
            return
        ty_le = round(MucTieu(muc_tieu).tinh_ty_le(da_dung), 1)
        if ty_le == 100:
            trang_thai = "Đạt mục tiêu" if round(da_dung, 1) == round(muc_tieu, 1) else "Gần mục tiêu"
        else:
            trang_thai = "Vượt mục tiêu" if ty_le > 100 else "Chưa đạt mục tiêu"
        self.nhan.config(text=f"{da_dung:.1f} / {muc_tieu:.1f} kcal ({ty_le:.1f}%) — {trang_thai}")
        self.thanh["value"] = min(ty_le, 100)


def ve_bieu_do(canvas, ngay, gia_tri, muc_tieu):
    """Vẽ biểu đồ kcal trong tuần và đường mục tiêu."""
    canvas.delete("all")
    w, h = max(canvas.winfo_width(), 400), max(canvas.winfo_height(), 195)
    lon = max(max(gia_tri), muc_tieu, 100) * 1.15
    chu = font.Font(root=canvas, family=FONT, size=9)
    dong = chu.metrics("linespace")
    trai, phai = max(52, chu.measure(f"{lon:.0f}") + 20), w - 20
    tren, duoi = max(48, 2 * dong + 12), h - dong - 12
    cao = duoi - tren
    canvas.create_text(18, dong, text="Năng lượng (kcal)", anchor="w",
                            fill=CHU, font=(FONT, 10, "bold"))
    for i in range(5):
        y = duoi - i * cao / 4
        canvas.create_line(trai, y, phai, y, fill=VIEN)
        canvas.create_text(trai - 8, y, text=f"{lon * i / 4:.0f}", anchor="e",
                                fill=PHU, font=(FONT, 9))
    buoc = (phai - trai) / 7
    for i, gt in enumerate(gia_tri):
        x = trai + buoc * (i + 0.5)
        y = duoi - gt / lon * cao
        if gt:
            canvas.create_rectangle(x - buoc * 0.24, y, x + buoc * 0.24, duoi, fill=XANH, outline="")
        canvas.create_text(x, y - 3, text=f"{gt:.0f}", anchor="s", fill=CHU, font=(FONT, 9))
        canvas.create_text(x, duoi + 5, anchor="n", text=date.fromisoformat(ngay[i]).strftime("%d/%m"),
                                fill=PHU, font=(FONT, 9))
    if muc_tieu:
        y = duoi - muc_tieu / lon * cao
        canvas.create_line(trai, y, phai, y, fill="#955225", width=2, dash=(5, 4))
        canvas.create_text(phai, dong, text=f"Mục tiêu ngày · {muc_tieu:.0f} kcal",
                                anchor="e", fill="#955225", font=(FONT, 10))


# --- Bảng và biểu mẫu dùng chung ---

def tao_bang(khung, cac_cot, chon="extended", cao=10):
    """Mỗi cột có mã, tiêu đề và chiều rộng ban đầu."""
    bang = ttk.Treeview(khung, columns=[cot[0] for cot in cac_cot],
                        show="headings", selectmode=chon, height=cao)
    chu = font.Font(root=khung, family=FONT, size=10, weight="bold")
    for ma, ten, rong in cac_cot:
        bang.heading(ma, text=ten)
        rong = max(rong, chu.measure(ten) + 18)
        la_so = ma in ("khoi_luong", "kcal", "nang_luong", "protein", "carbohydrate", "chat_beo")
        bang.column(ma, width=rong, minwidth=130 if ma == "ten" else rong,
                    stretch=ma in ("ten", "nhom"), anchor="e" if la_so else "w")

    ngang = ttk.Scrollbar(khung, orient="horizontal", command=bang.xview)
    doc = ttk.Scrollbar(khung, command=bang.yview)
    bang.configure(xscrollcommand=ngang.set, yscrollcommand=doc.set)
    bang.tag_configure("xen_ke", background="#F6FAF8")
    ngang.pack(side="bottom", fill="x")
    doc.pack(side="right", fill="y")
    bang.pack(side="left", fill="both", expand=True)
    return bang


def tao_bang_khau_phan(khung, cao):
    return tao_bang(khung, [
        ("loai", "Bữa", 75), ("ten", "Thực phẩm", 260),
        ("khoi_luong", "Khối lượng (g)", 115), ("kcal", "Kcal", 100),
    ], cao=cao)


class OChonMon(ttk.Combobox):
    """Cho gõ mã hoặc tên không dấu rồi chọn trong danh sách đã lọc."""

    def __init__(self, parent):
        super().__init__(parent, width=10, postcommand=self.loc)
        self.danh_sach = []
        self.bind("<Return>", self.chon_khi_go)

    def dat_danh_sach(self, ds):
        self.danh_sach = ds
        self["values"] = ds
        if self.get() not in ds:
            self.set("")

    def loc(self):
        chuoi = self.get().strip()
        if not chuoi or chuoi in self.danh_sach:
            self["values"] = self.danh_sach
            return
        tu = bo_dau_tu_khoa(chuoi)
        self["values"] = [mon for mon in self.danh_sach if tu in bo_dau_tu_khoa(mon)]

    def lay_ma(self):
        chuoi = self.get().strip()
        if chuoi in self.danh_sach:
            return chuoi.split(" | ", 1)[0]
        if not chuoi:
            raise ValueError("Hãy chọn thực phẩm trước khi thêm món.")
        tu = bo_dau_tu_khoa(chuoi)
        khop = [mon for mon in self.danh_sach if tu in bo_dau_tu_khoa(mon)]
        if not khop:
            raise ValueError("Không tìm thấy món. Hãy kiểm tra tên hoặc nhóm thực phẩm.")
        ma_trung = [mon for mon in khop if mon.split(" | ", 1)[0].casefold() == tu]
        if not ma_trung and len(khop) > 1:
            raise ValueError("Có nhiều món phù hợp. Hãy bấm mũi tên để chọn một món.")
        mon = (ma_trung or khop)[0]
        self.set(mon)
        return mon.split(" | ", 1)[0]

    def chon_khi_go(self, event):
        try:
            self.lay_ma()
        except ValueError:
            self.event_generate("<Down>")
        return "break"


def tao_form_khau_phan(trang, loc_nhom, ten_nut, them, noi_bat=False):
    """Nhật ký và thực đơn có cùng bốn ô nhập, chỉ khác hành động khi thêm."""
    form = ttk.Frame(trang)
    form.pack(fill="x", pady=0 if noi_bat else 5)
    form.columnconfigure(2, weight=1)
    bua = ttk.Combobox(form, values=LOAI_BUA, state="readonly", width=6)
    bua.current(0)
    nhom = ttk.Combobox(form, state="readonly", width=13)
    nhom.bind("<<ComboboxSelected>>", loc_nhom)
    mon = OChonMon(form)
    luong = ttk.Entry(form, width=8)
    luong.insert(0, "100")
    luong.bind("<Return>", lambda event: them())

    cac_o = [("Bữa", bua), ("Nhóm", nhom), ("Tìm hoặc chọn món", mon), ("Gam", luong)]
    for cot, (ten, o) in enumerate(cac_o):
        le = 7 if cot % 2 else 0
        ttk.Label(form, text=ten).grid(row=0, column=cot, sticky="w", padx=le)
        o.grid(row=1, column=cot, sticky="ew", padx=le)
    kieu = "Accent.TButton" if noi_bat else "TButton"
    ttk.Button(form, text=ten_nut, command=them, style=kieu).grid(row=1, column=4)
    return bua, nhom, mon, luong
