"""Huỳnh Đăng Vinh phụ trách tính dinh dưỡng, lưu dữ liệu và thu thập thực phẩm."""

import base64
import csv
import hashlib
import hmac
import json
import math
import os
import random
import re
import secrets
import sys
import tempfile
import unicodedata
from datetime import date
from pathlib import Path

# Khi đóng gói, lưu data cạnh file .exe; khi chạy mã nguồn, lưu cạnh file .py.
THU_MUC = (Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent) / "data"
# Dữ liệu khởi tạo khi chưa có file thực phẩm; chỉ dùng làm dữ liệu minh họa.
TEN_DANH_MUC = "thucpham"
LOAI_BUA = ("Sáng", "Trưa", "Tối", "Phụ")
THUC_PHAM_MAU = [
    {"ma":"TP001", "ten":"Cơm trắng chín", "nhom":"Ngũ cốc", "nang_luong":130, "protein":2.7, "carbohydrate":28.2, "chat_beo":0.3},
    {"ma":"TP002", "ten":"Ức gà chín", "nhom":"Thịt", "nang_luong":165, "protein":31, "carbohydrate":0, "chat_beo":3.6},
    {"ma":"TP003", "ten":"Trứng gà luộc", "nhom":"Trứng", "nang_luong":155, "protein":12.6, "carbohydrate":1.1, "chat_beo":10.6},
    {"ma":"TP004", "ten":"Chuối", "nhom":"Trái cây", "nang_luong":89, "protein":1.1, "carbohydrate":22.8, "chat_beo":0.3},
    {"ma":"TP005", "ten":"Bông cải xanh", "nhom":"Rau", "nang_luong":34, "protein":2.8, "carbohydrate":6.6, "chat_beo":0.4},
]


def doc_so(gia_tri, ten, cho_phep_khong=False):
    """Nhận một dấu phẩy hoặc dấu chấm thập phân, không nhận NaN hay vô cực."""
    if isinstance(gia_tri, str):
        gia_tri = gia_tri.strip().replace(",", ".")
        if not re.fullmatch(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)", gia_tri):
            raise ValueError(f"{ten} cần là số, ví dụ 100 hoặc 12,5.")
    try:
        so = float(gia_tri)
    except (TypeError, ValueError, OverflowError) as loi:
        raise ValueError(f"{ten} không hợp lệ.") from loi
    if isinstance(gia_tri, bool) or not math.isfinite(so) or so < 0 or (not cho_phep_khong and so == 0):
        dieu_kien = "không âm" if cho_phep_khong else "lớn hơn 0"
        raise ValueError(f"{ten} phải là số hữu hạn {dieu_kien}.")
    return so


def chuan_hoa_ngay(gia_tri):
    """Chấp nhận ngày Việt Nam khi nhập, luôn lưu theo năm-tháng-ngày."""
    chuoi = gia_tri.strip() if isinstance(gia_tri, str) else ""
    try:
        if re.fullmatch(r"\d{1,2}/\d{1,2}/\d{4}", chuoi):
            ngay, thang, nam = map(int, chuoi.split("/"))
            return date(nam, thang, ngay).isoformat()
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", chuoi):
            return date.fromisoformat(chuoi).isoformat()
    except ValueError:
        pass
    raise ValueError("Ngày không hợp lệ. Hãy nhập YYYY-MM-DD hoặc DD/MM/YYYY.")


# --- Thực phẩm, khẩu phần, bữa ăn và mục tiêu ---

class ThucPham:
    """Lưu thông tin một thực phẩm và dinh dưỡng tính theo 100 gam."""
    def __init__(self, ma, ten, nhom, nang_luong, protein, carbohydrate, chat_beo, don_vi="g"):
        self.ma = ma.strip()
        self.ten = ten.strip()
        self.nhom = nhom.strip()
        if don_vi != "g":
            raise ValueError("Khẩu phần thực phẩm phải được tính bằng gam (g).")
        self.don_vi = don_vi
        if not self.ma or not self.ten or not self.nhom:
            raise ValueError("Mã, tên và nhóm thực phẩm không được để trống.")
        self.nang_luong = doc_so(nang_luong, "Năng lượng", cho_phep_khong=True)
        self.protein = doc_so(protein, "Protein", cho_phep_khong=True)
        self.carbohydrate = doc_so(carbohydrate, "Carb", cho_phep_khong=True)
        self.chat_beo = doc_so(chat_beo, "Chất béo", cho_phep_khong=True)

    def thanh_dict(self):
        """Chuyển thuộc tính thực phẩm thành dictionary để lưu JSON."""
        return vars(self).copy()


class KhauPhan:
    """Lưu thực phẩm và khối lượng của một khẩu phần."""
    def __init__(self, thuc_pham, khoi_luong):
        self.thuc_pham = thuc_pham
        self.khoi_luong = self.chuan_hoa_khoi_luong(khoi_luong)

    @staticmethod
    def chuan_hoa_khoi_luong(khoi_luong):
        """Chấp nhận số nhập từ giao diện và kiểm tra miền khối lượng."""
        return doc_so(khoi_luong, "Khối lượng")

    @classmethod
    def tu_ban_ghi(cls, dong):
        """Dùng chỉ số đã lưu trong khẩu phần, kể cả khi món gốc đã đổi."""
        return cls(ThucPham(**dong["thuc_pham"]), dong["khoi_luong"])

    def tinh_dinh_duong(self):
        """Tính dinh dưỡng theo tỷ lệ khối lượng khẩu phần trên 100 gam."""
        he_so = self.khoi_luong / 100
        return {
            "nang_luong": self.thuc_pham.nang_luong * he_so,
            "protein": self.thuc_pham.protein * he_so,
            "carbohydrate": self.thuc_pham.carbohydrate * he_so,
            "chat_beo": self.thuc_pham.chat_beo * he_so,
        }


class BuaAn:
    """Lưu các khẩu phần thuộc một bữa và tính tổng dinh dưỡng."""
    def __init__(self, ngay, loai, danh_sach=None):
        self.ngay = ngay
        self.loai = loai
        self.danh_sach = danh_sach if danh_sach is not None else []

    def tinh_tong(self):
        """Cộng chỉ số dinh dưỡng của các khẩu phần trong bữa."""
        tong = {"nang_luong": 0.0, "protein": 0.0, "carbohydrate": 0.0, "chat_beo": 0.0}
        for khau_phan in self.danh_sach:
            ket_qua = khau_phan.tinh_dinh_duong()
            for ten in tong:
                tong[ten] += ket_qua[ten]
        return tong


class MucTieu:
    """Lưu mục tiêu năng lượng và tính tỷ lệ đã đạt."""
    def __init__(self, nang_luong):
        self.nang_luong = doc_so(nang_luong, "Mục tiêu")

    def tinh_ty_le(self, da_dung):
        """Tính phần trăm năng lượng đã dùng so với mục tiêu."""
        return da_dung / self.nang_luong * 100


# --- Lưu và kiểm tra dữ liệu ---

class MaThucPhamTrung(ValueError):
    """Mã thêm mới đã thuộc về một thực phẩm trong danh mục."""


class KhoJSON:
    """Đọc và ghi file JSON, tạo bản sao lưu và phát hiện thay đổi bên ngoài."""
    def __init__(self, thu_muc=THU_MUC):
        self.thu_muc = Path(thu_muc)
        self.thu_muc.mkdir(parents=True, exist_ok=True)
        self.dau_van_ban = {}

    def dau_file(self, duong_dan):
        """Tính mã băm nội dung file để phát hiện thay đổi bên ngoài."""
        try:
            return hashlib.sha256(duong_dan.read_bytes()).digest()
        except FileNotFoundError:
            return None

    def doc(self, ten, mac_dinh, kiem_tra=None):
        """Đọc JSON và kiểm tra cấu trúc trước khi nhận bản dữ liệu."""
        duong_dan = self.thu_muc / (ten + ".json")
        try:
            noi_dung = duong_dan.read_bytes()
            du_lieu = json.loads(noi_dung.decode("utf-8-sig"))
            if not isinstance(du_lieu, type(mac_dinh)):
                raise ValueError(f"Cấu trúc file {duong_dan.name} không hợp lệ. Hãy kiểm tra hoặc phục hồi bản sao lưu.")
            if kiem_tra is not None:
                try:
                    kiem_tra(du_lieu)
                except ValueError as loi:
                    raise ValueError(f"File {duong_dan.name}: {loi} Hãy kiểm tra hoặc phục hồi bản sao lưu nếu có.") from loi
            self.dau_van_ban[ten] = hashlib.sha256(noi_dung).digest()
            return du_lieu
        except FileNotFoundError:
            self.dau_van_ban[ten] = None
            return mac_dinh
        except PermissionError as loi:
            raise PermissionError(f"Không có quyền đọc {duong_dan.name}. Hãy kiểm tra quyền truy cập thư mục dữ liệu.") from loi
        except (json.JSONDecodeError, UnicodeDecodeError) as loi:
            raise ValueError(f"File {duong_dan.name} rỗng hoặc sai định dạng. Hãy phục hồi bản sao lưu.") from loi

    def ghi(self, ten, du_lieu):
        """Ghi JSON qua file tạm, sao lưu dữ liệu cũ và tránh ghi đè thay đổi ngoài ứng dụng."""
        duong_dan = self.thu_muc / (ten + ".json")
        if ten in self.dau_van_ban and self.dau_file(duong_dan) != self.dau_van_ban[ten]:
            raise ValueError(f"File {duong_dan.name} đã thay đổi bên ngoài ứng dụng. Hãy đóng các cửa sổ khác và mở lại để tránh ghi đè dữ liệu.")
        # Ghi vào file tạm trước, sau đó mới thay file chính để giảm nguy cơ mất dữ liệu.
        fd, tam = tempfile.mkstemp(prefix=ten + "_", suffix=".tmp", dir=self.thu_muc)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(du_lieu, f, ensure_ascii=False, indent=2, allow_nan=False)
                f.flush()
                os.fsync(f.fileno())
            if duong_dan.exists():
                import shutil
                shutil.copy2(duong_dan, self.thu_muc / (ten + ".bak"))
            os.replace(tam, duong_dan)
            self.dau_van_ban[ten] = self.dau_file(duong_dan)
        finally:
            if os.path.exists(tam):
                os.unlink(tam)


def bam_mat_khau(mat_khau, muoi=None):
    """Băm mật khẩu với muối ngẫu nhiên bằng PBKDF2-HMAC-SHA256."""
    muoi = muoi or secrets.token_hex(16)
    ma = hashlib.pbkdf2_hmac("sha256", mat_khau.encode(), bytes.fromhex(muoi), 200000).hex()
    return muoi + ":" + ma


def kiem_tra_mat_khau(mat_khau, ban_bam):
    """So sánh mật khẩu nhập vào với mật khẩu đã băm."""
    muoi, _ = ban_bam.split(":", 1)
    return hmac.compare_digest(bam_mat_khau(mat_khau, muoi), ban_bam)


def bo_dau_tu_khoa(van_ban):
    """Giúp người dùng tìm tên và nhóm thực phẩm bằng tiếng Việt không dấu."""
    van_ban = unicodedata.normalize("NFD", van_ban.casefold()).replace("đ", "d")
    return "".join(c for c in van_ban if not unicodedata.combining(c))


def kiem_tra_danh_sach(ds, kiem_tra_dong, khoa=()):
    """Báo vị trí của bản ghi sai thay vì bỏ qua hoặc thay bằng dữ liệu rỗng."""
    if not isinstance(ds, list):
        raise ValueError("Cần một danh sách bản ghi.")
    da_co = set()
    for vi_tri, dong in enumerate(ds, 1):
        if not isinstance(dong, dict):
            raise ValueError(f"Bản ghi số {vi_tri} phải là một đối tượng.")
        try:
            kiem_tra_dong(dong)
            if khoa:
                gia_tri = tuple(dong[k].casefold() for k in khoa)
                if gia_tri in da_co:
                    raise ValueError(f"Trùng trường định danh {', '.join(khoa)}.")
                da_co.add(gia_tri)
        except KeyError as loi:
            raise ValueError(f"Bản ghi số {vi_tri} thiếu trường “{loi.args[0]}”.") from loi
        except (TypeError, ValueError, AttributeError, OverflowError) as loi:
            raise ValueError(f"Bản ghi số {vi_tri} không hợp lệ. {loi}") from loi


def kiem_tra_chuoi(dong, *cac_truong):
    for truong in cac_truong:
        if not isinstance(dong[truong], str) or not dong[truong].strip():
            raise ValueError(f"Trường “{truong}” phải là văn bản có nội dung.")


def kiem_tra_tai_khoan(dong):
    kiem_tra_chuoi(dong, "ten", "email", "mat_khau", "vai_tro")
    for truong in ("ten_hien_thi", "anh_dai_dien"):
        if truong in dong and not isinstance(dong[truong], str):
            raise ValueError(f"Trường {truong} cần là chuỗi.")
    if dong["vai_tro"] not in ("admin", "user"):
        raise ValueError("Vai trò tài khoản không hợp lệ.")
    if not re.fullmatch(r"[0-9a-f]{32}:[0-9a-f]{64}", dong["mat_khau"]):
        raise ValueError("Bản băm mật khẩu sai định dạng.")


def kiem_tra_ngay_luu(dong):
    kiem_tra_chuoi(dong, "nguoi_dung", "ngay")
    try:
        ngay = date.fromisoformat(dong["ngay"]).isoformat()
    except ValueError as loi:
        raise ValueError("Ngày lưu không hợp lệ.") from loi
    if ngay != dong["ngay"]:
        raise ValueError("Ngày lưu phải theo dạng YYYY-MM-DD.")


def kiem_tra_khau_phan(dong):
    if dong["loai"] not in LOAI_BUA:
        raise ValueError("Loại bữa không hợp lệ.")
    KhauPhan.tu_ban_ghi(dong)


def kiem_tra_bua_an(dong):
    kiem_tra_chuoi(dong, "id")
    kiem_tra_ngay_luu(dong)
    kiem_tra_khau_phan(dong)


def kiem_tra_thuc_don(dong):
    kiem_tra_ngay_luu(dong)
    if dong["muc"] == []:
        raise ValueError("Thực đơn phải có ít nhất một khẩu phần.")
    kiem_tra_danh_sach(dong["muc"], kiem_tra_khau_phan)


def kiem_tra_muc_tieu(ds):
    for ten, gia_tri in ds.items():
        try:
            if not ten.strip() or type(gia_tri) not in (int, float):
                raise ValueError("Hồ sơ phải có tên và mục tiêu phải là số.")
            MucTieu(gia_tri)
        except (ValueError, OverflowError) as loi:
            raise ValueError(f"Mục tiêu không hợp lệ. {loi}") from loi


# --- Quản lý dữ liệu của ứng dụng ---

class QuanLy:
    """Quản lý tài khoản, thực phẩm, bữa ăn, thực đơn và thống kê."""
    def __init__(self, kho=None):
        self.kho = kho or KhoJSON()
        self.doc_lai_thuc_pham()
        self.tai_khoan = self.kho.doc("tai_khoan", [], lambda ds: kiem_tra_danh_sach(ds, kiem_tra_tai_khoan, ("ten",)))
        self.bua_an = self.kho.doc("bua_an", [], lambda ds: kiem_tra_danh_sach(ds, kiem_tra_bua_an, ("id",)))
        self.muc_tieu = self.kho.doc("muc_tieu", {}, kiem_tra_muc_tieu)
        self.thuc_don = self.kho.doc(
            "thuc_don", [], lambda ds: kiem_tra_danh_sach(ds, kiem_tra_thuc_don, ("nguoi_dung", "ngay"))
        )
        self.nguoi_dung = None

    def doc_lai_thuc_pham(self):
        """Nạp danh mục từ đĩa và giữ bản đang dùng nếu dữ liệu bị lỗi."""
        dau_cu = self.kho.dau_van_ban.copy()
        try:
            ds = self.kho.doc(TEN_DANH_MUC, [])
            if self.kho.dau_van_ban[TEN_DANH_MUC] is None:
                ds = self.kho.doc("thuc_pham", THUC_PHAM_MAU)
            danh_muc = [ThucPham(**tp).thanh_dict() for tp in ds]
            if len({tp["ma"].casefold() for tp in danh_muc}) != len(danh_muc):
                raise ValueError("Danh mục có mã thực phẩm trùng.")
        except (ValueError, OSError, TypeError, AttributeError, OverflowError) as loi:
            self.kho.dau_van_ban = dau_cu
            raise ValueError(f"Không thể mở danh mục thực phẩm. {loi}") from loi
        self.thuc_pham = danh_muc

    def tim_thuc_pham(self, tu_khoa, tieu_chi="Tất cả"):
        """Tìm trong mã, tên, nhóm hoặc đồng thời tất cả các trường."""
        cac_cot = {"Mã": ("ma",), "Tên": ("ten",), "Nhóm": ("nhom",),
                   "Tất cả": ("ma", "ten", "nhom")}[tieu_chi]
        tu = bo_dau_tu_khoa(tu_khoa.strip())
        if not tu:
            return sorted(self.thuc_pham, key=lambda tp: tp["ma"].casefold())
        return sorted(
            (tp for tp in self.thuc_pham if any(tu in bo_dau_tu_khoa(tp[cot]) for cot in cac_cot)),
            key=lambda tp: tp["ma"].casefold(),
        )

    # Tài khoản và phân quyền

    def dang_ky(self, ten, mat_khau, email, admin=False):
        """Kiểm tra thông tin và lưu tài khoản mới."""
        ten, email = ten.strip(), email.strip()
        if not re.fullmatch(r"[A-Za-z0-9_]{3,30}", ten):
            raise ValueError("Tên đăng nhập gồm 3-30 chữ không dấu, số hoặc dấu gạch dưới.")
        if len(email) > 254 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
            raise ValueError("Email không hợp lệ.")
        if len(mat_khau) < 6 or not mat_khau.strip():
            raise ValueError("Mật khẩu cần ít nhất 6 ký tự.")
        if any(x["ten"].casefold() == ten.casefold() for x in self.tai_khoan):
            raise ValueError("Tên đăng nhập đã tồn tại.")
        if admin and self.tai_khoan:
            raise PermissionError("Chỉ tài khoản đầu tiên được tạo làm quản trị viên.")
        # Chỉ lưu mật khẩu đã băm; bản danh sách mới chỉ được dùng sau khi ghi thành công.
        ds = self.tai_khoan + [{"ten":ten, "email":email, "mat_khau":bam_mat_khau(mat_khau), "vai_tro":"admin" if admin else "user"}]
        self.kho.ghi("tai_khoan", ds)
        self.tai_khoan = ds

    def dang_nhap(self, ten, mat_khau):
        """Xác thực tài khoản và ghi nhận người dùng hiện tại."""
        self.nguoi_dung = None
        ten = ten.strip().casefold()
        for tk in self.tai_khoan:
            if tk["ten"].casefold() == ten and kiem_tra_mat_khau(mat_khau, tk["mat_khau"]):
                self.nguoi_dung = tk
                return True
        return False

    def doi_mat_khau(self, cu, moi):
        """Kiểm tra mật khẩu cũ rồi lưu mật khẩu mới."""
        if not self.nguoi_dung or not kiem_tra_mat_khau(cu, self.nguoi_dung["mat_khau"]):
            raise ValueError("Mật khẩu hiện tại không đúng.")
        if len(moi) < 6 or not moi.strip():
            raise ValueError("Mật khẩu mới cần ít nhất 6 ký tự.")
        self._cap_nhat_tai_khoan(self.nguoi_dung["ten"], mat_khau=bam_mat_khau(moi))

    def luu_ho_so(self, ten_hien_thi, email, anh_dai_dien):
        """Lưu thông tin cá nhân, giữ nguyên tên đăng nhập dùng để liên kết dữ liệu."""
        if not self.nguoi_dung:
            raise PermissionError("Hãy đăng nhập để cập nhật hồ sơ.")
        ten_hien_thi, email = ten_hien_thi.strip(), email.strip()
        if len(ten_hien_thi) > 50:
            raise ValueError("Tên hiển thị tối đa 50 ký tự.")
        if len(email) > 254 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
            raise ValueError("Email không hợp lệ.")
        if anh_dai_dien:
            if len(anh_dai_dien) > 100_000:
                raise ValueError("Ảnh đại diện vượt quá kích thước lưu trữ.")
            anh = base64.b64decode(anh_dai_dien, validate=True)
            if not anh.startswith(b"\x89PNG\r\n\x1a\n") or anh[16:24] != b"\0\0\0\x80" * 2:
                raise ValueError("Ảnh đại diện cần là ảnh PNG 128 × 128.")
        self._cap_nhat_tai_khoan(self.nguoi_dung["ten"], ten_hien_thi=ten_hien_thi,
                                email=email, anh_dai_dien=anh_dai_dien)

    def danh_sach_tai_khoan(self):
        """Trả về thông tin để quản trị viên tra cứu tài khoản."""
        self.yeu_cau_admin()
        return [(tk["ten"], tk["email"], tk["vai_tro"]) for tk in self.tai_khoan]

    def dat_lai_mat_khau(self, ten, mat_khau_admin, moi):
        """Quản trị viên xác thực lại trước khi đặt mật khẩu cho người dùng."""
        self.yeu_cau_admin()
        if not kiem_tra_mat_khau(mat_khau_admin, self.nguoi_dung["mat_khau"]):
            raise ValueError("Mật khẩu quản trị hiện tại không đúng.")
        if len(moi) < 6 or not moi.strip():
            raise ValueError("Mật khẩu mới cần ít nhất 6 ký tự.")
        if not any(tk["ten"] == ten and tk["vai_tro"] == "user" for tk in self.tai_khoan):
            raise ValueError("Chọn một tài khoản người dùng để đặt lại mật khẩu.")
        self._cap_nhat_tai_khoan(ten, mat_khau=bam_mat_khau(moi))

    def _cap_nhat_tai_khoan(self, ten, **thay_doi):
        ds = [dict(tk, **thay_doi) if tk["ten"] == ten else tk for tk in self.tai_khoan]
        self.kho.ghi("tai_khoan", ds)
        ten_dang_nhap = self.nguoi_dung["ten"]
        self.tai_khoan = ds
        self.nguoi_dung = next(tk for tk in ds if tk["ten"] == ten_dang_nhap)

    def yeu_cau_admin(self):
        """Từ chối thao tác nếu tài khoản hiện tại không phải quản trị viên."""
        if not self.nguoi_dung or self.nguoi_dung["vai_tro"] != "admin":
            raise PermissionError("Chỉ quản trị viên được thực hiện thao tác này.")

    def ten_hien_tai(self):
        if not self.nguoi_dung:
            raise PermissionError("Hãy đăng nhập.")
        return self.nguoi_dung["ten"]

    # Danh mục thực phẩm

    def luu_thuc_pham(self, du_lieu, sua=False):
        """Kiểm tra mã và chỉ số dinh dưỡng trước khi thêm hoặc cập nhật."""
        self.yeu_cau_admin()
        ma = du_lieu["ma"].strip()
        if not re.fullmatch(r"[A-Za-z0-9_-]{2,30}", ma):
            raise ValueError("Mã thực phẩm gồm 2-30 chữ không dấu, số, _ hoặc -.")
        mon_cu = next((x for x in self.thuc_pham if x["ma"].casefold() == ma.casefold()), None)
        if mon_cu and not sua:
            raise MaThucPhamTrung(f'Mã {mon_cu["ma"]} đã dùng cho “{mon_cu["ten"]}”. Hãy nhập mã khác.')
        if sua and mon_cu is None:
            raise ValueError("Không tìm thấy mã cần sửa.")

        # Giữ mã gốc của bản ghi khi sửa để các lựa chọn theo mã vẫn khớp.
        tp = ThucPham(**dict(du_lieu, ma=mon_cu["ma"] if sua else ma)).thanh_dict()
        ds = [x for x in self.thuc_pham if x is not mon_cu] + [tp]
        self.kho.ghi(TEN_DANH_MUC, ds)
        self.thuc_pham = ds

    def xoa_thuc_pham(self, ma):
        """Chỉ quản trị viên được xóa thực phẩm."""
        self.yeu_cau_admin()
        ds = [x for x in self.thuc_pham if x["ma"] != ma]
        self.kho.ghi(TEN_DANH_MUC, ds)
        self.thuc_pham = ds

    def lay_thuc_pham(self, ma):
        """Tìm đúng mã trong danh mục hiện tại."""
        if not ma:
            raise ValueError("Hãy chọn thực phẩm trước khi thêm món.")
        for tp in self.thuc_pham:
            if tp["ma"] == ma:
                return tp
        raise ValueError("Không tìm thấy thực phẩm trong danh mục.")

    def tao_mon(self, loai, khoi_luong, ma=None, thuc_pham=None):
        """Dùng chung cho nhật ký và thực đơn. Giữ giá trị cũ khi chỉ đổi lượng."""
        if loai not in LOAI_BUA:
            raise ValueError("Loại bữa không hợp lệ.")
        if thuc_pham is None:
            thuc_pham = self.lay_thuc_pham(ma)
        elif not isinstance(thuc_pham, dict):
            raise ValueError("Thông tin thực phẩm trong thực đơn không hợp lệ.")
        else:
            thuc_pham = ThucPham(**thuc_pham).thanh_dict()
        return {
            "loai": loai,
            "thuc_pham": dict(thuc_pham),
            "khoi_luong": KhauPhan.chuan_hoa_khoi_luong(khoi_luong),
        }

    # Nhật ký và mục tiêu

    def them_khau_phan(self, ngay, loai, ma, khoi_luong):
        """Lưu khẩu phần của người dùng và giữ ảnh chụp chỉ số thực phẩm."""
        if not self.nguoi_dung:
            raise PermissionError("Hãy đăng nhập.")
        ngay = chuan_hoa_ngay(ngay)
        dong = self.tao_mon(loai, khoi_luong, ma=ma)
        dong.update(id=secrets.token_hex(8), nguoi_dung=self.nguoi_dung["ten"], ngay=ngay)
        ds = self.bua_an + [dong]
        self.kho.ghi("bua_an", ds)
        self.bua_an = ds

    def xoa_khau_phan(self, ma):
        """Xóa một khẩu phần bằng chức năng xóa nhiều khẩu phần."""
        self.xoa_nhieu_khau_phan([ma])

    def xoa_nhieu_khau_phan(self, danh_sach_ma):
        """Xóa các khẩu phần được chọn thuộc tài khoản hiện tại."""
        if not self.nguoi_dung:
            raise PermissionError("Hãy đăng nhập.")
        cac_ma = set(danh_sach_ma)
        ds = [x for x in self.bua_an if not (x["id"] in cac_ma and x["nguoi_dung"] == self.nguoi_dung["ten"])]
        self.kho.ghi("bua_an", ds)
        self.bua_an = ds

    def sua_khau_phan(self, ma, khoi_luong, loai=None, ma_thuc_pham=None, ngay=None):
        """Sửa ngày, bữa, thực phẩm hoặc khối lượng của khẩu phần được chọn."""
        if not self.nguoi_dung:
            raise PermissionError("Hãy đăng nhập.")
        khoi_luong = KhauPhan.chuan_hoa_khoi_luong(khoi_luong)
        ds = [dict(x) for x in self.bua_an]
        dong = next((x for x in ds if x["id"] == ma and x["nguoi_dung"] == self.nguoi_dung["ten"]), None)
        if dong is None:
            raise ValueError("Không tìm thấy khẩu phần.")
        if loai is not None:
            if loai not in LOAI_BUA:
                raise ValueError("Loại bữa không hợp lệ.")
            dong["loai"] = loai
        if ngay is not None:
            dong["ngay"] = chuan_hoa_ngay(ngay)
        if ma_thuc_pham is not None:
            dong["thuc_pham"] = dict(self.lay_thuc_pham(ma_thuc_pham))
        dong["khoi_luong"] = khoi_luong
        self.kho.ghi("bua_an", ds)
        self.bua_an = ds

    def luu_muc_tieu(self, gia_tri):
        """Kiểm tra và lưu mục tiêu năng lượng cho tài khoản hiện tại."""
        gia_tri = MucTieu(gia_tri).nang_luong
        ds = dict(self.muc_tieu)
        ds[self.ten_hien_tai()] = gia_tri
        self.kho.ghi("muc_tieu", ds)
        self.muc_tieu = ds

    def lay_bua(self, ngay):
        """Lấy các khẩu phần của tài khoản hiện tại trong ngày."""
        ten = self.ten_hien_tai()
        ngay = chuan_hoa_ngay(ngay)
        return [x for x in self.bua_an if x["nguoi_dung"] == ten and x["ngay"] == ngay]

    def cac_mon_ngay(self, ngay, du_kien=False):
        """Tách riêng thực đơn dự kiến và nhật ký đã ăn."""
        if not du_kien:
            return self.lay_bua(ngay)
        thuc_don = self.lay_thuc_don(ngay)
        return thuc_don["muc"] if thuc_don else []

    def tong_ngay(self, ngay, du_kien=False):
        """Cộng năng lượng và chất dinh dưỡng từ một nguồn duy nhất."""
        cac_khau_phan = [KhauPhan.tu_ban_ghi(dong) for dong in self.cac_mon_ngay(ngay, du_kien)]
        return BuaAn(ngay, "Cả ngày", cac_khau_phan).tinh_tong()

    # Thực đơn

    def luu_thuc_don(self, ngay, muc, ghi_de=False):
        """Kiểm tra và lưu thực đơn theo ngày của người dùng."""
        if not self.nguoi_dung:
            raise PermissionError("Hãy đăng nhập.")
        ngay = chuan_hoa_ngay(ngay)
        if not muc:
            raise ValueError("Thực đơn phải có ít nhất một khẩu phần.")
        ds_moi = [
            self.tao_mon(dong.get("loai"), dong.get("khoi_luong", 0),
                         ma=dong.get("ma"), thuc_pham=dong.get("thuc_pham"))
            for dong in muc
        ]
        ten = self.nguoi_dung["ten"]
        if not ghi_de and self.lay_thuc_don(ngay) is not None:
            raise ValueError("Đã có thực đơn cho ngày này. Hãy xác nhận thay thế.")
        ds = [x for x in self.thuc_don if not (x["ngay"] == ngay and x["nguoi_dung"] == ten)]
        ds.append({"ngay": ngay, "nguoi_dung": ten, "muc": ds_moi})
        self.kho.ghi("thuc_don", ds)
        self.thuc_don = ds

    def lay_thuc_don(self, ngay):
        """Tìm thực đơn đã lưu theo ngày của tài khoản hiện tại."""
        ngay = chuan_hoa_ngay(ngay)
        ten = self.ten_hien_tai()
        return next((x for x in self.thuc_don if x["ngay"] == ngay and x["nguoi_dung"] == ten), None)

    def xoa_thuc_don(self, ngay):
        """Xóa thực đơn của người dùng theo ngày sau khi xác nhận."""
        ngay = chuan_hoa_ngay(ngay)
        ten = self.ten_hien_tai()
        ds = [x for x in self.thuc_don if not (x["ngay"] == ngay and x["nguoi_dung"] == ten)]
        if len(ds) == len(self.thuc_don):
            raise ValueError(f"Chưa có thực đơn đã lưu ngày {ngay}.")
        self.kho.ghi("thuc_don", ds)
        self.thuc_don = ds

    def goi_y_thuc_don(self):
        """Tạo gợi ý ngẫu nhiên gần mục tiêu kcal trong giới hạn khối lượng."""
        if not self.nguoi_dung:
            raise PermissionError("Hãy đăng nhập.")
        muc_tieu = self.muc_tieu.get(self.nguoi_dung["ten"])
        if muc_tieu is None:
            raise ValueError("Hãy đặt mục tiêu kcal/ngày trước khi tạo gợi ý.")
        nhom_loai = ("dau, mo", "dau mo", "dau an", "gia vi", "nuoc cham", "nuoc giai khat", "do ngot")
        nhom_chinh = ("ngu coc", "khoai", "thit", "ca", "thuy san", "hai san", "trung", "dau",
                      "hat, qua giau dam", "thuc an truyen thong")
        hop_le = []
        mon_chinh = []
        for tp in self.thuc_pham:
            nhom = bo_dau_tu_khoa(tp["nhom"])
            ten = tp["ten"].casefold()
            if tp["nang_luong"] <= 0 or nhom.startswith(nhom_loai) or ten.startswith(
                ("dầu ", "mỡ ", "bơ thực vật", "nước mắm", "nước tương")
            ):
                continue
            hop_le.append(tp)
            if nhom.startswith(nhom_chinh):
                mon_chinh.append(tp)
        if not hop_le:
            raise ValueError("Chưa có món phù hợp để gợi ý. Hãy bổ sung thực phẩm cho bữa chính.")

        # Thử không lặp trước. Kho ít món hoặc mục tiêu khó mới cho lặp giữa các bữa.
        for cho_lap in (False, True):
            gioi_han = min(3, len(hop_le) if cho_lap else len(hop_le) // 3)
            if gioi_han == 0:
                continue
            for _ in range(120):
                so_mon = random.randint(1, gioi_han)
                if cho_lap:
                    cac_bua = []
                    for _ in LOAI_BUA[:3]:
                        chinh = random.choice(mon_chinh or hop_le)
                        phu = [tp for tp in hop_le if tp["ma"] != chinh["ma"]]
                        cac_bua.append([chinh, *random.sample(phu, so_mon - 1)])
                else:
                    ba_mon = random.sample(mon_chinh if len(mon_chinh) >= 3 else hop_le, 3)
                    ma_chinh = {tp["ma"] for tp in ba_mon}
                    phu = random.sample([tp for tp in hop_le if tp["ma"] not in ma_chinh], 3 * (so_mon - 1))
                    n = so_mon - 1
                    cac_bua = [[chinh, *phu[i*n:(i+1)*n]] for i, chinh in enumerate(ba_mon)]

                # Cùng tăng khẩu phần để món chính lớn hơn món phụ.
                cac_mon = [(loai, tp, 300 if i == 0 else 240)
                           for loai, bua in zip(LOAI_BUA, cac_bua) for i, tp in enumerate(bua)]
                kcal_min = sum(tp["nang_luong"] * 0.2 for _, tp, _ in cac_mon)
                kcal_max = sum(tp["nang_luong"] * (gam_max / 100) for _, tp, gam_max in cac_mon)
                if kcal_min <= muc_tieu <= kcal_max and math.isfinite(kcal_max) and kcal_max > kcal_min:
                    ty_le = (muc_tieu - kcal_min) / (kcal_max - kcal_min)
                    return [
                        {"loai": loai, "ma": tp["ma"],
                         "khoi_luong": min(gam_max, math.ceil((20 + (gam_max - 20) * ty_le) * 10 - 1e-9) / 10)}
                        for loai, tp, gam_max in cac_mon
                    ]
        raise ValueError("Chưa tìm được gợi ý gần mục tiêu với danh mục hiện có và giới hạn 20–300 g/món. Hãy kiểm tra mục tiêu hoặc bổ sung thực phẩm.")

    def xuat_csv(self, duong_dan, cac_ngay, du_kien=False):
        """Ghi thống kê năng lượng và chất dinh dưỡng ra file CSV."""
        if Path(duong_dan).resolve().suffix.lower() != ".csv":
            raise ValueError("Hãy chọn tệp có đuôi .csv để xuất báo cáo.")
        cac_ngay = [chuan_hoa_ngay(ngay) for ngay in cac_ngay]
        ket_qua = [(ngay, self.tong_ngay(ngay, du_kien)) for ngay in cac_ngay]
        with open(duong_dan, "w", encoding="utf-8-sig", newline="") as f:
            ghi = csv.writer(f)
            ghi.writerow(["Ngày", "Năng lượng (kcal)", "Protein (g)", "Carbohydrate (g)", "Chất béo (g)"])
            for ngay, tong in ket_qua:
                ghi.writerow([ngay] + [round(tong[k], 2) for k in ("nang_luong", "protein", "carbohydrate", "chat_beo")])

    def nap_danh_muc(self, thuc_pham_nguon):
        """Thêm các mã nguồn mới trong một lần ghi và trả về số món đã thêm."""
        self.yeu_cau_admin()
        da_co = {tp["ma"].casefold() for tp in self.thuc_pham}
        moi = []
        for tp in thuc_pham_nguon:
            tp = ThucPham(**tp).thanh_dict()
            ma = tp["ma"].casefold()
            if ma not in da_co:
                moi.append(tp)
                da_co.add(ma)
        if moi:
            ds = self.thuc_pham + moi
            self.kho.ghi(TEN_DANH_MUC, ds)
            self.thuc_pham = ds
        return len(moi)


# --- Nhập thực phẩm từ bảng dinh dưỡng Chay Việt ---

URL_NGUON = "https://chayviet.net/duong-chat/thuc-pham/"
COT_DINH_DUONG = {
    "nang_luong": "Năng lượng kcal",
    "protein": "Đạm g",
    "carbohydrate": "Bột đường g",
    "chat_beo": "Béo g",
}


def doc_trang_thuc_pham(html):
    """Đọc theo tên cột và chỉ nhận món có đủ bốn giá trị hợp lệ."""
    try:
        from bs4 import BeautifulSoup
    except ModuleNotFoundError as loi:
        raise ValueError("Hãy chạy python -m pip install requests beautifulsoup4 để nạp danh mục.") from loi

    soup = BeautifulSoup(html, "html.parser")
    cot = [o.get_text(" ", strip=True) for o in soup.select("#tc-tp thead th")]
    try:
        chi_so = {k: cot.index(tieu_de) for k, tieu_de in COT_DINH_DUONG.items()}
        cot_ten = cot.index("Tên")
    except ValueError as loi:
        raise ValueError("Trang Chay Việt thiếu cột cần thiết trong bảng dinh dưỡng.") from loi

    thuc_pham = {}
    for dong in soup.select("#tc-tp tbody tr[data-n]"):
        cac_o = dong.find_all(["th", "td"], recursive=False)
        if len(cac_o) != len(cot):
            continue
        ten = cac_o[cot_ten].select_one("button[data-ma]")
        if ten is None or not re.fullmatch(r"[0-9]{1,20}", ten["data-ma"]):
            continue
        try:
            # data-v giữ số gốc, kể cả khi giao diện đã làm tròn.
            gia_tri = {k: float(cac_o[i]["data-v"]) for k, i in chi_so.items()}
            if not all(math.isfinite(so) for so in gia_tri.values()):
                continue
            tp = ThucPham("VDD_" + ten["data-ma"], ten.get_text(" ", strip=True),
                          dong["data-n"], **gia_tri).thanh_dict()
        except (KeyError, ValueError):
            continue
        thuc_pham.setdefault(tp["ma"], tp)

    # Chỉ lấy số trang từ liên kết của bảng, luôn tải từ URL cố định.
    trang_cuoi = 1
    for a in soup.select("a[href]"):
        khop = re.fullmatch(r"(?:https://chayviet\.net)?/duong-chat/thuc-pham/trang/([0-9]{1,3})/?", a["href"])
        if khop:
            trang_cuoi = max(trang_cuoi, int(khop[1]))
    return thuc_pham, trang_cuoi


def tai_bang_thuc_pham(tien_do=None, dung=None):
    """Chỉ trả dữ liệu để lưu sau khi đã tải đủ các trang."""
    try:
        import requests
    except ModuleNotFoundError as loi:
        raise ValueError("Hãy chạy python -m pip install requests beautifulsoup4 để nạp danh mục.") from loi

    danh_muc = {}
    trang = cuoi = 1
    try:
        while trang <= cuoi:
            if dung is not None and dung.is_set():
                return []
            url = URL_NGUON if trang == 1 else f"{URL_NGUON}trang/{trang}/"
            phan_hoi = requests.get(url, timeout=(5, 20))
            phan_hoi.raise_for_status()
            mon, so_trang = doc_trang_thuc_pham(phan_hoi.content)
            cuoi = max(cuoi, so_trang)
            for ma, tp in mon.items():
                danh_muc.setdefault(ma, tp)
            if tien_do:
                tien_do(trang, cuoi)
            trang += 1
    except requests.HTTPError as loi:
        raise ValueError(f"Trang {trang} của Chay Việt trả lỗi HTTP {loi.response.status_code}.") from loi
    except requests.RequestException as loi:
        raise ValueError("Không thể tải bảng Chay Việt. Hãy kiểm tra kết nối và thử lại.") from loi
    if not danh_muc:
        raise ValueError("Bảng Chay Việt không có thực phẩm đủ chỉ số dinh dưỡng.")
    return list(danh_muc.values())
