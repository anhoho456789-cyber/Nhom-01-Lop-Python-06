"""Đọc, ghi JSON an toàn và các chức năng nghiệp vụ của ứng dụng."""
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
import urllib.error
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

# Khi đóng gói, lưu data cạnh file .exe; khi chạy mã nguồn, lưu cạnh file .py.
THU_MUC = (Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent) / "data"
# Dữ liệu khởi tạo khi chưa có file thực phẩm; chỉ dùng làm dữ liệu minh họa.
THUC_PHAM_MAU = [
    {"ma":"TP001", "ten":"Cơm trắng chín", "nhom":"Ngũ cốc", "nang_luong":130, "protein":2.7, "carbohydrate":28.2, "chat_beo":0.3},
    {"ma":"TP002", "ten":"Ức gà chín", "nhom":"Thịt", "nang_luong":165, "protein":31, "carbohydrate":0, "chat_beo":3.6},
    {"ma":"TP003", "ten":"Trứng gà luộc", "nhom":"Trứng", "nang_luong":155, "protein":12.6, "carbohydrate":1.1, "chat_beo":10.6},
    {"ma":"TP004", "ten":"Chuối", "nhom":"Trái cây", "nang_luong":89, "protein":1.1, "carbohydrate":22.8, "chat_beo":0.3},
    {"ma":"TP005", "ten":"Bông cải xanh", "nhom":"Rau", "nang_luong":34, "protein":2.8, "carbohydrate":6.6, "chat_beo":0.4},
]


class KhoJSON:
    """Đọc và ghi file JSON, tạo bản sao lưu và phát hiện thay đổi bên ngoài."""
    def __init__(self, thu_muc=THU_MUC):
        """Khởi tạo dữ liệu hoặc thành phần cần dùng cho đối tượng."""
        self.thu_muc = Path(thu_muc)
        self.thu_muc.mkdir(parents=True, exist_ok=True)
        self.dau_van_ban = {}

    def dau_file(self, duong_dan):
        """Tính mã băm nội dung file để phát hiện thay đổi bên ngoài."""
        if not duong_dan.exists():
            return None
        return hashlib.sha256(duong_dan.read_bytes()).digest()

    def doc(self, ten, mac_dinh):
        """Đọc JSON và kiểm tra cấu trúc dữ liệu cấp ngoài cùng."""
        duong_dan = self.thu_muc / (ten + ".json")
        if not duong_dan.exists():
            self.dau_van_ban[ten] = None
            return mac_dinh
        try:
            noi_dung = duong_dan.read_bytes()
            du_lieu = json.loads(noi_dung.decode("utf-8"))
            self.dau_van_ban[ten] = hashlib.sha256(noi_dung).digest()
            if not isinstance(du_lieu, type(mac_dinh)):
                raise ValueError(f"Cấu trúc file {duong_dan.name} không hợp lệ. Hãy kiểm tra hoặc phục hồi bản sao lưu.")
            return du_lieu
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
                json.dump(du_lieu, f, ensure_ascii=False, indent=2)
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


class QuanLy:
    """Quản lý tài khoản, thực phẩm, bữa ăn, thực đơn và thống kê."""
    def __init__(self, kho=None):
        """Khởi tạo dữ liệu hoặc thành phần cần dùng cho đối tượng."""
        self.kho = kho or KhoJSON()
        self.thuc_pham = self.kho.doc("thuc_pham", THUC_PHAM_MAU.copy())
        self.tai_khoan = self.kho.doc("tai_khoan", [])
        self.bua_an = self.kho.doc("bua_an", [])
        self.muc_tieu = self.kho.doc("muc_tieu", {})
        self.thuc_don = self.kho.doc("thuc_don", [])
        self.nguoi_dung = None

    def dang_ky(self, ten, mat_khau, email, admin=False):
        """Tạo tài khoản mới hoặc tạo cửa sổ đăng ký tùy lớp sử dụng."""
        ten, email = ten.strip(), email.strip()
        if not re.fullmatch(r"[A-Za-z0-9_]{3,30}", ten):
            raise ValueError("Tên đăng nhập gồm 3-30 chữ không dấu, số hoặc dấu gạch dưới.")
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
            raise ValueError("Email không hợp lệ.")
        if len(mat_khau) < 6:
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
        """Kiểm tra tài khoản hoặc tạo màn hình đăng nhập tùy lớp sử dụng."""
        self.nguoi_dung = None
        for tk in self.tai_khoan:
            if tk["ten"] == ten and kiem_tra_mat_khau(mat_khau, tk["mat_khau"]):
                self.nguoi_dung = tk
                return True
        return False

    def doi_mat_khau(self, cu, moi):
        """Kiểm tra mật khẩu cũ rồi lưu mật khẩu mới."""
        if not self.nguoi_dung or not kiem_tra_mat_khau(cu, self.nguoi_dung["mat_khau"]):
            raise ValueError("Mật khẩu hiện tại không đúng.")
        if len(moi) < 6:
            raise ValueError("Mật khẩu mới cần ít nhất 6 ký tự.")
        ds = [dict(x) for x in self.tai_khoan]
        for tk in ds:
            if tk["ten"] == self.nguoi_dung["ten"]:
                tk["mat_khau"] = bam_mat_khau(moi)
                moi_tk = tk
        self.kho.ghi("tai_khoan", ds)
        self.tai_khoan, self.nguoi_dung = ds, moi_tk

    def yeu_cau_admin(self):
        """Từ chối thao tác nếu tài khoản hiện tại không phải quản trị viên."""
        if not self.nguoi_dung or self.nguoi_dung["vai_tro"] != "admin":
            raise PermissionError("Chỉ quản trị viên được thực hiện thao tác này.")

    def luu_thuc_pham(self, du_lieu, sua=False):
        """Kiểm tra mã và chỉ số dinh dưỡng trước khi thêm hoặc cập nhật."""
        self.yeu_cau_admin()
        from mo_hinh import ThucPham
        if not re.fullmatch(r"[A-Za-z0-9_-]{2,30}", du_lieu["ma"].strip()):
            raise ValueError("Mã thực phẩm gồm 2-30 chữ không dấu, số, _ hoặc -.")
        tp = ThucPham(**du_lieu).thanh_dict()
        if not all(math.isfinite(tp[k]) for k in ("nang_luong", "protein", "carbohydrate", "chat_beo")):
            raise ValueError("Chỉ số phải là số hữu hạn.")
        ton_tai = any(x["ma"].casefold() == tp["ma"].casefold() for x in self.thuc_pham)
        if ton_tai and not sua:
            raise ValueError("Mã đã tồn tại.")
        if sua and not ton_tai:
            raise ValueError("Không tìm thấy mã cần sửa.")
        ds = [x for x in self.thuc_pham if x["ma"].casefold() != tp["ma"].casefold()] + [tp]
        self.kho.ghi("thuc_pham", ds)
        self.thuc_pham = ds

    def xoa_thuc_pham(self, ma):
        """Xóa thực phẩm được chọn, sau khi kiểm tra quyền hoặc xác nhận."""
        self.yeu_cau_admin()
        ds = [x for x in self.thuc_pham if x["ma"] != ma]
        self.kho.ghi("thuc_pham", ds)
        self.thuc_pham = ds

    def them_khau_phan(self, ngay, loai, ma, khoi_luong):
        """Lưu khẩu phần của người dùng và giữ ảnh chụp chỉ số thực phẩm."""
        if not self.nguoi_dung:
            raise PermissionError("Hãy đăng nhập.")
        ngay = date.fromisoformat(ngay).isoformat()
        if loai not in ("Sáng", "Trưa", "Tối", "Phụ"):
            raise ValueError("Loại bữa không hợp lệ.")
        tp = next((x for x in self.thuc_pham if x["ma"] == ma), None)
        if not tp:
            raise ValueError("Không tìm thấy thực phẩm.")
        khoi_luong = float(khoi_luong)
        if not math.isfinite(khoi_luong) or khoi_luong <= 0:
            raise ValueError("Khối lượng phải là số hữu hạn lớn hơn 0.")
        # Sao chép chỉ số hiện tại để lịch sử không đổi khi danh mục được chỉnh sửa.
        dong = {"id":secrets.token_hex(8), "nguoi_dung":self.nguoi_dung["ten"], "ngay":ngay, "loai":loai, "thuc_pham":dict(tp), "khoi_luong":khoi_luong}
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
        khoi_luong = float(khoi_luong)
        if not math.isfinite(khoi_luong) or khoi_luong <= 0:
            raise ValueError("Khối lượng phải là số hữu hạn lớn hơn 0.")
        ds = [dict(x) for x in self.bua_an]
        dong = next((x for x in ds if x["id"] == ma and x["nguoi_dung"] == self.nguoi_dung["ten"]), None)
        if dong is None:
            raise ValueError("Không tìm thấy khẩu phần.")
        if loai is not None:
            if loai not in ("Sáng", "Trưa", "Tối", "Phụ"):
                raise ValueError("Loại bữa không hợp lệ.")
            dong["loai"] = loai
        if ngay is not None:
            dong["ngay"] = date.fromisoformat(ngay).isoformat()
        if ma_thuc_pham is not None:
            tp = next((x for x in self.thuc_pham if x["ma"] == ma_thuc_pham), None)
            if tp is None:
                raise ValueError("Không tìm thấy thực phẩm trong danh mục.")
            dong["thuc_pham"] = dict(tp)
        dong["khoi_luong"] = khoi_luong
        self.kho.ghi("bua_an", ds)
        self.bua_an = ds

    def luu_muc_tieu(self, gia_tri):
        """Kiểm tra và lưu mục tiêu năng lượng cho tài khoản hiện tại."""
        gia_tri = float(gia_tri)
        if not math.isfinite(gia_tri) or gia_tri <= 0:
            raise ValueError("Mục tiêu phải là số hữu hạn lớn hơn 0.")
        ds = dict(self.muc_tieu)
        ds[self.nguoi_dung["ten"]] = gia_tri
        self.kho.ghi("muc_tieu", ds)
        self.muc_tieu = ds

    def lay_bua(self, ngay):
        """Lấy các khẩu phần của tài khoản hiện tại trong ngày."""
        return [x for x in self.bua_an if x["nguoi_dung"] == self.nguoi_dung["ten"] and x["ngay"] == ngay]

    def tong_ngay(self, ngay):
        """Cộng năng lượng và chất dinh dưỡng từ các khẩu phần trong ngày."""
        tong = {k:0.0 for k in ("nang_luong", "protein", "carbohydrate", "chat_beo")}
        for dong in self.lay_bua(ngay):
            for k in tong:
                # Chỉ số được lưu theo 100 g, nên nhân với tỷ lệ khẩu phần / 100.
                tong[k] += dong["thuc_pham"][k] * dong["khoi_luong"] / 100
        return tong

    def luu_thuc_don(self, ngay, muc, ghi_de=False):
        """Kiểm tra và lưu thực đơn theo ngày của người dùng."""
        if not self.nguoi_dung:
            raise PermissionError("Hãy đăng nhập.")
        ngay = date.fromisoformat(ngay).isoformat()
        if not muc:
            raise ValueError("Thực đơn phải có ít nhất một khẩu phần.")
        ds_moi = []
        for dong in muc:
            if dong.get("loai") not in ("Sáng", "Trưa", "Tối", "Phụ"):
                raise ValueError("Loại bữa không hợp lệ.")
            khoi_luong = float(dong.get("khoi_luong", 0))
            if not math.isfinite(khoi_luong) or khoi_luong <= 0:
                raise ValueError("Khối lượng phải là số hữu hạn lớn hơn 0.")
            tp = dong.get("thuc_pham")
            if tp is not None:
                from mo_hinh import ThucPham
                if not isinstance(tp, dict):
                    raise ValueError("Thông tin thực phẩm trong thực đơn không hợp lệ.")
                tp = ThucPham(**tp).thanh_dict()
                if not all(math.isfinite(tp[k]) for k in ("nang_luong", "protein", "carbohydrate", "chat_beo")):
                    raise ValueError("Chỉ số thực phẩm phải là số hữu hạn.")
            else:
                tp = next((x for x in self.thuc_pham if x["ma"] == dong.get("ma")), None)
            if tp is None:
                raise ValueError("Không tìm thấy thực phẩm trong danh mục.")
            ds_moi.append({"loai": dong["loai"], "thuc_pham": dict(tp), "khoi_luong": khoi_luong})
        ten = self.nguoi_dung["ten"]
        ton_tai = any(x["ngay"] == ngay and x["nguoi_dung"] == ten for x in self.thuc_don)
        if ton_tai and not ghi_de:
            raise ValueError("Đã có thực đơn cho ngày này. Hãy xác nhận thay thế.")
        ds = [x for x in self.thuc_don if not (x["ngay"] == ngay and x["nguoi_dung"] == ten)]
        ds.append({"ngay": ngay, "nguoi_dung": ten, "muc": ds_moi})
        self.kho.ghi("thuc_don", ds)
        self.thuc_don = ds

    def lay_thuc_don(self, ngay):
        """Tìm thực đơn đã lưu theo ngày của tài khoản hiện tại."""
        ngay = date.fromisoformat(ngay).isoformat()
        ten = self.nguoi_dung["ten"]
        return next((x for x in self.thuc_don if x["ngay"] == ngay and x["nguoi_dung"] == ten), None)

    def xoa_thuc_don(self, ngay):
        """Xóa thực đơn của người dùng theo ngày sau khi xác nhận."""
        ngay = date.fromisoformat(ngay).isoformat()
        ten = self.nguoi_dung["ten"]
        ds = [x for x in self.thuc_don if not (x["ngay"] == ngay and x["nguoi_dung"] == ten)]
        self.kho.ghi("thuc_don", ds)
        self.thuc_don = ds

    def goi_y_thuc_don(self):
        """Tạo gợi ý ngẫu nhiên gần mục tiêu kcal trong giới hạn khối lượng."""
        if not self.nguoi_dung:
            raise PermissionError("Hãy đăng nhập.")
        muc_tieu = self.muc_tieu.get(self.nguoi_dung["ten"])
        if muc_tieu is None:
            raise ValueError("Hãy đặt mục tiêu kcal/ngày trước khi tạo gợi ý.")
        hop_le = [tp for tp in self.thuc_pham if isinstance(tp.get("nang_luong"), (int, float))
                  and math.isfinite(tp["nang_luong"]) and tp["nang_luong"] > 0]
        if not hop_le:
            raise ValueError("Cần thực phẩm có năng lượng lớn hơn 0 để tạo gợi ý.")

        # Đây là gợi ý số học: không đảm bảo cân bằng hoặc phù hợp sức khỏe.
        # Mỗi món giới hạn 20–300 g; thay đổi số món để thử các mục tiêu khác nhau.
        for _ in range(200):
            so_mon = random.randint(1, min(3, len(hop_le)))
            mon = []
            for bua in ("Sáng", "Trưa", "Tối"):
                for tp in random.sample(hop_le, so_mon):
                    mon.append({"loai": bua, "ma": tp["ma"], "khoi_luong": 20.0, "kcal": tp["nang_luong"]})
            tong_min = sum(x["kcal"] * 20 / 100 for x in mon)
            tong_max = sum(x["kcal"] * 300 / 100 for x in mon)
            if not tong_min <= muc_tieu <= tong_max:
                continue
            con_lai = muc_tieu - tong_min
            random.shuffle(mon)
            for item in mon:
                them = min(280.0, con_lai * 100 / item["kcal"])
                item["khoi_luong"] += them
                con_lai -= them * item["kcal"] / 100
                if con_lai <= 1e-8:
                    break
            # Làm tròn lên đến 0,1 g để tổng hiển thị không thấp hơn mục tiêu.
            for item in mon:
                item["khoi_luong"] = min(300.0, math.ceil(item["khoi_luong"] * 10 - 1e-9) / 10)
                del item["kcal"]
            thu_tu = {"Sáng": 0, "Trưa": 1, "Tối": 2}
            return sorted(mon, key=lambda x: thu_tu[x["loai"]])
        raise ValueError("Chưa tìm được gợi ý đạt mục tiêu với danh mục hiện có và giới hạn 20–300 g/món. Hãy thử lại, kiểm tra mục tiêu hoặc bổ sung thực phẩm.")

    def xuat_csv(self, duong_dan, cac_ngay):
        """Ghi thống kê năng lượng và chất dinh dưỡng ra file CSV."""
        with open(duong_dan, "w", encoding="utf-8-sig", newline="") as f:
            ghi = csv.writer(f)
            ghi.writerow(["Ngày", "Năng lượng (kcal)", "Protein (g)", "Carbohydrate (g)", "Chất béo (g)"])
            for ngay in cac_ngay:
                tong = self.tong_ngay(ngay)
                ghi.writerow([ngay] + [round(tong[k], 2) for k in ("nang_luong", "protein", "carbohydrate", "chat_beo")])

    def tim_api(self, tu_khoa):
        """Tìm thực phẩm từ Open Food Facts và kiểm tra dữ liệu trả về."""
        self.yeu_cau_admin()
        if not tu_khoa.strip():
            raise ValueError("Nhập từ khóa tìm kiếm.")
        # Gửi từ khóa tới dịch vụ tìm kiếm; chỉ giữ các sản phẩm đủ bốn chỉ số.
        query = urllib.parse.urlencode({"q":tu_khoa.strip(), "page_size":50})
        req = urllib.request.Request("https://search.openfoodfacts.org/search?" + query, headers={"User-Agent":"DoAnDinhDuong/1.0 (student project)"})
        try:
            with urllib.request.urlopen(req, timeout=10) as f:
                data = json.load(f)
        except urllib.error.HTTPError as loi:
            if loi.code in (429, 503):
                raise ValueError(f"Dịch vụ thực phẩm tạm quá tải hoặc giới hạn truy cập (HTTP {loi.code}). Hãy thử lại sau.") from loi
            raise ValueError(f"Dịch vụ thực phẩm trả lỗi HTTP {loi.code}.") from loi
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as loi:
            raise ValueError("Không thể kết nối hoặc đọc dữ liệu API. Hãy kiểm tra kết nối và thử lại.") from loi
        ket_qua = []
        if not isinstance(data, dict) or not isinstance(data.get("hits"), list):
            raise ValueError("Dữ liệu từ API không đúng định dạng.")
        for sp in data["hits"]:
            if not isinstance(sp, dict):
                continue
            n = sp.get("nutriments", {})
            if not isinstance(n, dict) or not isinstance(sp.get("product_name"), str) or not sp.get("product_name", "").strip() or not re.fullmatch(r"[0-9]{4,25}", str(sp.get("code", ""))) or not all(isinstance(n.get(k), (int,float)) and not isinstance(n.get(k), bool) and math.isfinite(n[k]) and n[k] >= 0 for k in ("energy-kcal_100g", "proteins_100g", "carbohydrates_100g", "fat_100g")):
                continue
            ket_qua.append({"ma":"OFF_" + str(sp.get("code", "")), "ten":sp["product_name"], "nhom":"API", "nang_luong":n["energy-kcal_100g"], "protein":n["proteins_100g"], "carbohydrate":n["carbohydrates_100g"], "chat_beo":n["fat_100g"]})
            if len(ket_qua) >= 15:
                break
        return ket_qua
