"""Các lớp dữ liệu và phép tính cơ bản của ứng dụng dinh dưỡng."""


class ThucPham:
    """Lưu thông tin một thực phẩm và dinh dưỡng tính theo 100 gam."""
    def __init__(self, ma, ten, nhom, nang_luong, protein, carbohydrate, chat_beo):
        """Khởi tạo dữ liệu hoặc thành phần cần dùng cho đối tượng."""
        self.ma = ma.strip()
        self.ten = ten.strip()
        self.nhom = nhom.strip()
        self.nang_luong = float(nang_luong)
        self.protein = float(protein)
        self.carbohydrate = float(carbohydrate)
        self.chat_beo = float(chat_beo)
        if not self.ma or not self.ten or not self.nhom:
            raise ValueError("Mã, tên và nhóm thực phẩm không được để trống.")
        for gia_tri in (self.nang_luong, self.protein, self.carbohydrate, self.chat_beo):
            if gia_tri < 0:
                raise ValueError("Chỉ số dinh dưỡng không được âm.")

    def thanh_dict(self):
        """Chuyển thuộc tính thực phẩm thành dictionary để lưu JSON."""
        return vars(self).copy()


class KhauPhan:
    """Lưu thực phẩm và khối lượng của một khẩu phần."""
    def __init__(self, thuc_pham, khoi_luong):
        """Khởi tạo dữ liệu hoặc thành phần cần dùng cho đối tượng."""
        self.thuc_pham = thuc_pham
        self.khoi_luong = float(khoi_luong)
        if self.khoi_luong <= 0:
            raise ValueError("Khối lượng phải lớn hơn 0.")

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
        """Khởi tạo dữ liệu hoặc thành phần cần dùng cho đối tượng."""
        self.ngay = ngay
        self.loai = loai
        self.danh_sach = danh_sach if danh_sach is not None else []

    def tinh_tong(self):
        """Cộng chỉ số dinh dưỡng của các khẩu phần trong bữa."""
        tong = {"nang_luong": 0, "protein": 0, "carbohydrate": 0, "chat_beo": 0}
        for khau_phan in self.danh_sach:
            ket_qua = khau_phan.tinh_dinh_duong()
            for ten in tong:
                tong[ten] += ket_qua[ten]
        return tong


class MucTieu:
    """Lưu mục tiêu năng lượng và tính tỷ lệ đã đạt."""
    def __init__(self, nang_luong):
        """Khởi tạo dữ liệu hoặc thành phần cần dùng cho đối tượng."""
        self.nang_luong = float(nang_luong)
        if self.nang_luong <= 0:
            raise ValueError("Mục tiêu năng lượng phải lớn hơn 0.")

    def tinh_ty_le(self, da_dung):
        """Tính phần trăm năng lượng đã dùng so với mục tiêu."""
        return da_dung / self.nang_luong * 100
