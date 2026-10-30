"""
FILE THUC_PHAM.PY

Mục đích:
- Khai báo các lớp nghiệp vụ của đề tài quản lý dinh dưỡng.
- Thực hiện CRUD thực phẩm.
- Tạo khẩu phần và thực đơn theo ngày.
- Tính tổng dinh dưỡng, cảnh báo mục tiêu và thống kê tuần.
- Lưu dữ liệu chính bằng file JSON.
"""

import json
import os
import random
from datetime import datetime, timedelta


def kiem_tra_so_khong_am(ten_du_lieu, gia_tri):
    """Hàm dùng chung để kiểm tra một giá trị số không âm."""
    try:
        gia_tri = float(gia_tri)
    except (TypeError, ValueError):
        raise ValueError(ten_du_lieu + " phải là một số.")

    if gia_tri < 0:
        raise ValueError(ten_du_lieu + " không được âm.")
    return gia_tri


class ThucPham:
    """Lớp dữ liệu lưu chỉ số dinh dưỡng của 100 gam thực phẩm."""

    def __init__(
        self,
        ma,
        ten,
        nhom,
        nang_luong,
        chat_dam,
        tinh_bot,
        chat_beo,
    ):
        # Gọi setter để dữ liệu được kiểm tra ngay khi tạo đối tượng.
        self.ma = ma
        self.ten = ten
        self.nhom = nhom
        self.nang_luong = nang_luong
        self.chat_dam = chat_dam
        self.tinh_bot = tinh_bot
        self.chat_beo = chat_beo

    # -------------------- GETTER VÀ SETTER --------------------
    @property
    def ma(self):
        return self.__ma

    @ma.setter
    def ma(self, gia_tri):
        gia_tri = gia_tri.strip().upper()
        if gia_tri == "":
            raise ValueError("Mã thực phẩm không được để trống.")
        self.__ma = gia_tri

    @property
    def ten(self):
        return self.__ten

    @ten.setter
    def ten(self, gia_tri):
        gia_tri = gia_tri.strip()
        if gia_tri == "":
            raise ValueError("Tên thực phẩm không được để trống.")
        self.__ten = gia_tri

    @property
    def nhom(self):
        return self.__nhom

    @nhom.setter
    def nhom(self, gia_tri):
        gia_tri = gia_tri.strip()
        if gia_tri == "":
            raise ValueError("Nhóm thực phẩm không được để trống.")
        self.__nhom = gia_tri

    @property
    def nang_luong(self):
        return self.__nang_luong

    @nang_luong.setter
    def nang_luong(self, gia_tri):
        self.__nang_luong = kiem_tra_so_khong_am("Năng lượng", gia_tri)

    @property
    def chat_dam(self):
        return self.__chat_dam

    @chat_dam.setter
    def chat_dam(self, gia_tri):
        self.__chat_dam = kiem_tra_so_khong_am("Chất đạm", gia_tri)

    @property
    def tinh_bot(self):
        return self.__tinh_bot

    @tinh_bot.setter
    def tinh_bot(self, gia_tri):
        self.__tinh_bot = kiem_tra_so_khong_am("Tinh bột", gia_tri)

    @property
    def chat_beo(self):
        return self.__chat_beo

    @chat_beo.setter
    def chat_beo(self, gia_tri):
        self.__chat_beo = kiem_tra_so_khong_am("Chất béo", gia_tri)

    # -------------------- PHƯƠNG THỨC NGHIỆP VỤ --------------------
    def tinh_dinh_duong(self, khoi_luong):
        """Tính dinh dưỡng theo khối lượng thực tế người dùng ăn."""
        khoi_luong = kiem_tra_so_khong_am("Khối lượng", khoi_luong)
        he_so = khoi_luong / 100

        return {
            "nang_luong": round(self.nang_luong * he_so, 2),
            "chat_dam": round(self.chat_dam * he_so, 2),
            "tinh_bot": round(self.tinh_bot * he_so, 2),
            "chat_beo": round(self.chat_beo * he_so, 2),
        }

    def to_dict(self):
        """Chuyển đối tượng thành dictionary để ghi vào JSON."""
        return {
            "ma": self.ma,
            "ten": self.ten,
            "nhom": self.nhom,
            "nang_luong": self.nang_luong,
            "chat_dam": self.chat_dam,
            "tinh_bot": self.tinh_bot,
            "chat_beo": self.chat_beo,
        }

    @classmethod
    def from_dict(cls, du_lieu):
        return cls(
            du_lieu["ma"],
            du_lieu["ten"],
            du_lieu["nhom"],
            du_lieu["nang_luong"],
            du_lieu["chat_dam"],
            du_lieu["tinh_bot"],
            du_lieu["chat_beo"],
        )


class KhauPhan:
    """Lớp biểu diễn một lượng thực phẩm cụ thể trong thực đơn."""

    def __init__(self, thuc_pham, khoi_luong):
        if not isinstance(thuc_pham, ThucPham):
            raise TypeError("Khẩu phần phải chứa một đối tượng ThucPham.")

        self.thuc_pham = thuc_pham
        self.khoi_luong = kiem_tra_so_khong_am("Khối lượng", khoi_luong)
        if self.khoi_luong == 0:
            raise ValueError("Khối lượng phải lớn hơn 0.")

    def tinh_dinh_duong(self):
        return self.thuc_pham.tinh_dinh_duong(self.khoi_luong)

    def to_dict(self):
        return {
            "ma_thuc_pham": self.thuc_pham.ma,
            "khoi_luong": self.khoi_luong,
        }


class ThucDon:
    """Lớp lưu danh sách khẩu phần của một ngày."""

    def __init__(self, ngay):
        self.ngay = self.kiem_tra_ngay(ngay)
        self.danh_sach_khau_phan = []

    @staticmethod
    def kiem_tra_ngay(ngay):
        try:
            ngay_hop_le = datetime.strptime(ngay.strip(), "%Y-%m-%d")
            return ngay_hop_le.strftime("%Y-%m-%d")
        except (AttributeError, ValueError):
            raise ValueError("Ngày phải có định dạng YYYY-MM-DD.")

    def them_khau_phan(self, khau_phan):
        if not isinstance(khau_phan, KhauPhan):
            raise TypeError("Dữ liệu thêm vào phải là đối tượng KhauPhan.")
        self.danh_sach_khau_phan.append(khau_phan)

    def xoa_khau_phan(self, vi_tri):
        if vi_tri < 0 or vi_tri >= len(self.danh_sach_khau_phan):
            raise IndexError("Vị trí khẩu phần không hợp lệ.")
        self.danh_sach_khau_phan.pop(vi_tri)

    def tong_dinh_duong(self):
        """Cộng dinh dưỡng của tất cả khẩu phần trong ngày."""
        tong = {
            "nang_luong": 0,
            "chat_dam": 0,
            "tinh_bot": 0,
            "chat_beo": 0,
        }

        for khau_phan in self.danh_sach_khau_phan:
            dinh_duong = khau_phan.tinh_dinh_duong()
            tong["nang_luong"] += dinh_duong["nang_luong"]
            tong["chat_dam"] += dinh_duong["chat_dam"]
            tong["tinh_bot"] += dinh_duong["tinh_bot"]
            tong["chat_beo"] += dinh_duong["chat_beo"]

        for ten_chat in tong:
            tong[ten_chat] = round(tong[ten_chat], 2)
        return tong

    def to_dict(self):
        danh_sach = []
        for khau_phan in self.danh_sach_khau_phan:
            danh_sach.append(khau_phan.to_dict())

        return {
            "ngay": self.ngay,
            "khau_phan": danh_sach,
        }

    @classmethod
    def from_dict(cls, du_lieu, danh_muc_thuc_pham):
        thuc_don = cls(du_lieu["ngay"])

        for item in du_lieu.get("khau_phan", []):
            ma = item["ma_thuc_pham"]
            if ma in danh_muc_thuc_pham:
                khau_phan = KhauPhan(
                    danh_muc_thuc_pham[ma], item["khoi_luong"]
                )
                thuc_don.them_khau_phan(khau_phan)
        return thuc_don


class MucTieuDinhDuong:
    """Lớp lưu mục tiêu năng lượng và chất dinh dưỡng mỗi ngày."""

    def __init__(
        self,
        nang_luong=2000,
        chat_dam=60,
        tinh_bot=250,
        chat_beo=65,
    ):
        self.nang_luong = kiem_tra_so_khong_am(
            "Mục tiêu năng lượng", nang_luong
        )
        self.chat_dam = kiem_tra_so_khong_am("Mục tiêu chất đạm", chat_dam)
        self.tinh_bot = kiem_tra_so_khong_am("Mục tiêu tinh bột", tinh_bot)
        self.chat_beo = kiem_tra_so_khong_am("Mục tiêu chất béo", chat_beo)

    def danh_gia(self, tong_dinh_duong):
        """Đánh giá từng chỉ số là Thiếu, Đạt hay Vượt mục tiêu."""
        ket_qua = {}
        cac_chat = ["nang_luong", "chat_dam", "tinh_bot", "chat_beo"]

        for ten_chat in cac_chat:
            gia_tri = tong_dinh_duong.get(ten_chat, 0)
            muc_tieu = getattr(self, ten_chat)

            if gia_tri < muc_tieu * 0.9:
                ket_qua[ten_chat] = "Thiếu"
            elif gia_tri > muc_tieu * 1.1:
                ket_qua[ten_chat] = "Vượt"
            else:
                ket_qua[ten_chat] = "Đạt"
        return ket_qua

    def to_dict(self):
        return {
            "nang_luong": self.nang_luong,
            "chat_dam": self.chat_dam,
            "tinh_bot": self.tinh_bot,
            "chat_beo": self.chat_beo,
        }


class QuanLyDinhDuong:
    """Lớp quản lý thực phẩm, thực đơn và việc lưu dữ liệu."""

    def __init__(self):
        # Dictionary giúp tìm nhanh theo mã thực phẩm hoặc ngày.
        self.thuc_pham = {}
        self.thuc_don = {}
        self.muc_tieu = MucTieuDinhDuong()

    # -------------------- CRUD THỰC PHẨM --------------------
    def them_thuc_pham(self, thuc_pham):
        if thuc_pham.ma in self.thuc_pham:
            raise ValueError("Mã thực phẩm đã tồn tại.")
        self.thuc_pham[thuc_pham.ma] = thuc_pham

    def cap_nhat_thuc_pham(
        self,
        ma,
        ten,
        nhom,
        nang_luong,
        chat_dam,
        tinh_bot,
        chat_beo,
    ):
        ma = ma.strip().upper()
        if ma not in self.thuc_pham:
            raise KeyError("Không tìm thấy thực phẩm.")

        thuc_pham_moi = ThucPham(
            ma,
            ten,
            nhom,
            nang_luong,
            chat_dam,
            tinh_bot,
            chat_beo,
        )
        self.thuc_pham[ma] = thuc_pham_moi

        # Cập nhật tham chiếu ở các khẩu phần đã tạo trước đó.
        for thuc_don in self.thuc_don.values():
            for khau_phan in thuc_don.danh_sach_khau_phan:
                if khau_phan.thuc_pham.ma == ma:
                    khau_phan.thuc_pham = thuc_pham_moi
        return thuc_pham_moi

    def xoa_thuc_pham(self, ma):
        ma = ma.strip().upper()
        if ma not in self.thuc_pham:
            raise KeyError("Không tìm thấy thực phẩm.")

        # Không xóa nếu thực phẩm đang được dùng trong một thực đơn.
        for thuc_don in self.thuc_don.values():
            for khau_phan in thuc_don.danh_sach_khau_phan:
                if khau_phan.thuc_pham.ma == ma:
                    raise ValueError("Thực phẩm đang được dùng trong thực đơn.")

        del self.thuc_pham[ma]

    def tim_thuc_pham(self, tu_khoa="", nhom=""):
        """Tìm theo mã/tên và có thể lọc thêm theo nhóm."""
        tu_khoa = tu_khoa.strip().lower()
        nhom = nhom.strip().lower()
        ket_qua = []

        for thuc_pham in self.thuc_pham.values():
            khop_tu_khoa = (
                tu_khoa == ""
                or tu_khoa in thuc_pham.ma.lower()
                or tu_khoa in thuc_pham.ten.lower()
            )
            khop_nhom = nhom == "" or thuc_pham.nhom.lower() == nhom

            if khop_tu_khoa and khop_nhom:
                ket_qua.append(thuc_pham)

        ket_qua.sort(key=lambda item: item.ten)
        return ket_qua

    # -------------------- THỰC ĐƠN VÀ THỐNG KÊ --------------------
    def lay_hoac_tao_thuc_don(self, ngay):
        ngay = ThucDon.kiem_tra_ngay(ngay)
        if ngay not in self.thuc_don:
            self.thuc_don[ngay] = ThucDon(ngay)
        return self.thuc_don[ngay]

    def goi_y_ngau_nhien(self, so_mon=3):
        """Dùng module random để gợi ý một số thực phẩm."""
        if so_mon <= 0:
            return []

        danh_sach = list(self.thuc_pham.values())
        so_mon = min(so_mon, len(danh_sach))
        return random.sample(danh_sach, so_mon)

    def thong_ke_tuan(self, ngay_bat_dau):
        """Trả về tổng dinh dưỡng của bảy ngày liên tiếp."""
        try:
            ngay_dau = datetime.strptime(ngay_bat_dau, "%Y-%m-%d")
        except ValueError:
            raise ValueError("Ngày bắt đầu phải có định dạng YYYY-MM-DD.")

        ket_qua = []
        for so_ngay in range(7):
            ngay = (ngay_dau + timedelta(days=so_ngay)).strftime("%Y-%m-%d")

            if ngay in self.thuc_don:
                tong = self.thuc_don[ngay].tong_dinh_duong()
            else:
                tong = {
                    "nang_luong": 0,
                    "chat_dam": 0,
                    "tinh_bot": 0,
                    "chat_beo": 0,
                }

            dong_thong_ke = {"ngay": ngay}
            dong_thong_ke.update(tong)
            ket_qua.append(dong_thong_ke)
        return ket_qua

    # -------------------- ĐỌC VÀ GHI JSON --------------------
    def luu_json(self, duong_dan):
        danh_sach_thuc_pham = []
        for thuc_pham in self.thuc_pham.values():
            danh_sach_thuc_pham.append(thuc_pham.to_dict())

        danh_sach_thuc_don = []
        for thuc_don in self.thuc_don.values():
            danh_sach_thuc_don.append(thuc_don.to_dict())

        du_lieu = {
            "thuc_pham": danh_sach_thuc_pham,
            "thuc_don": danh_sach_thuc_don,
            "muc_tieu": self.muc_tieu.to_dict(),
        }

        thu_muc = os.path.dirname(duong_dan)
        if thu_muc != "":
            os.makedirs(thu_muc, exist_ok=True)

        with open(duong_dan, "w", encoding="utf-8") as tep:
            json.dump(du_lieu, tep, ensure_ascii=False, indent=4)

    def doc_json(self, duong_dan):
        if not os.path.exists(duong_dan) or os.path.getsize(duong_dan) == 0:
            return

        try:
            with open(duong_dan, "r", encoding="utf-8") as tep:
                du_lieu = json.load(tep)
        except (OSError, json.JSONDecodeError) as loi:
            raise ValueError("Không thể đọc file dinh dưỡng: " + str(loi))

        self.thuc_pham = {}
        for item in du_lieu.get("thuc_pham", []):
            thuc_pham = ThucPham.from_dict(item)
            self.thuc_pham[thuc_pham.ma] = thuc_pham

        self.thuc_don = {}
        for item in du_lieu.get("thuc_don", []):
            thuc_don = ThucDon.from_dict(item, self.thuc_pham)
            self.thuc_don[thuc_don.ngay] = thuc_don

        self.muc_tieu = MucTieuDinhDuong(**du_lieu.get("muc_tieu", {}))

