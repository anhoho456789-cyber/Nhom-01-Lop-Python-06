"""Kiểm thử nghiệp vụ và giao diện bằng thư viện chuẩn Python."""
import sys
# Hạn chế tạo file bộ nhớ đệm khi chạy trực tiếp file kiểm thử.
sys.dont_write_bytecode = True
import tempfile
import tkinter as tk
import unittest
import json
import urllib.error
from io import BytesIO
from unittest.mock import patch
from pathlib import Path
from tkinter import ttk

from du_lieu import KhoJSON, QuanLy
from main import UngDung


class KiemThuDinhDuong(unittest.TestCase):
    """Kiểm tra các chức năng nghiệp vụ bằng dữ liệu tạm."""
    def setUp(self):
        """Tạo dữ liệu tạm và tài khoản thử trước mỗi bài kiểm thử."""
        self.tam = tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent)
        self.ql = QuanLy(KhoJSON(self.tam.name))
        self.ql.dang_ky("admin", "123456", "admin@example.com", True)
        self.assertTrue(self.ql.dang_nhap("admin", "123456"))

    def tearDown(self):
        """Dọn thư mục dữ liệu tạm sau bài kiểm thử."""
        self.tam.cleanup()

    def test_dang_nhap_sai(self):
        """Kiểm thử trường hợp dang nhap sai."""
        self.assertFalse(self.ql.dang_nhap("admin", "sai"))
        self.assertIsNone(self.ql.nguoi_dung)

    def test_email_sai(self):
        """Kiểm thử trường hợp email sai."""
        with self.assertRaises(ValueError): self.ql.dang_ky("nguoimoi", "123456", "email-sai")

    def test_tai_khoan_trung(self):
        """Kiểm thử trường hợp tai khoan trung."""
        with self.assertRaises(ValueError): self.ql.dang_ky("admin", "123456", "a@b.com")

    def test_them_thuc_pham(self):
        """Kiểm thử trường hợp them thuc pham."""
        self.ql.luu_thuc_pham(dict(ma="TP99", ten="Táo", nhom="Quả", nang_luong=50, protein=1, carbohydrate=12, chat_beo=0))
        self.assertEqual(QuanLy(self.ql.kho).thuc_pham[-1]["ten"], "Táo")

    def test_ma_trung(self):
        """Kiểm thử trường hợp ma trung."""
        with self.assertRaises(ValueError): self.ql.luu_thuc_pham(self.ql.thuc_pham[0])

    def test_gia_tri_am(self):
        """Kiểm thử trường hợp gia tri am."""
        tp = dict(self.ql.thuc_pham[0], ma="NEW", nang_luong=-1)
        with self.assertRaises(ValueError): self.ql.luu_thuc_pham(tp)

    def test_khau_phan_tinh_va_sua(self):
        """Kiểm thử trường hợp khau phan tinh va sua."""
        self.ql.them_khau_phan("2026-01-01", "Trưa", "TP002", 150)
        self.assertEqual(self.ql.tong_ngay("2026-01-01")["nang_luong"], 247.5)
        self.ql.sua_khau_phan(self.ql.bua_an[0]["id"], 100)
        self.assertEqual(self.ql.tong_ngay("2026-01-01")["nang_luong"], 165)

    def test_sua_day_du_khau_phan_va_giu_lich_su(self):
        """Kiểm thử trường hợp sua day du khau phan va giu lich su."""
        self.ql.them_khau_phan("2026-01-01", "Sáng", "TP001", 100)
        ma = self.ql.bua_an[0]["id"]
        tp_moi = dict(self.ql.thuc_pham[0], nang_luong=200)
        self.ql.luu_thuc_pham(tp_moi, sua=True)
        self.ql.sua_khau_phan(ma, 150, loai="Tối", ngay="2026-01-02")
        self.assertEqual(self.ql.tong_ngay("2026-01-02")["nang_luong"], 195)
        self.ql.sua_khau_phan(ma, 100, ma_thuc_pham="TP002")
        dong = QuanLy(KhoJSON(self.tam.name)).bua_an[0]
        self.assertEqual((dong["ngay"], dong["loai"], dong["thuc_pham"]["ma"]), ("2026-01-02", "Tối", "TP002"))
        self.assertEqual(dong["thuc_pham"]["nang_luong"], 165)

    def test_sua_khau_phan_khong_hop_le_khong_thay_doi(self):
        """Kiểm thử trường hợp sua khau phan khong hop le khong thay doi."""
        self.ql.them_khau_phan("2026-01-01", "Sáng", "TP001", 100)
        ma = self.ql.bua_an[0]["id"]
        for tham_so in ({"loai":"Sai"}, {"ngay":"2026-02-30"}, {"ma_thuc_pham":"KHONGCO"}):
            with self.assertRaises(ValueError):
                self.ql.sua_khau_phan(ma, 150, **tham_so)
        self.assertEqual(self.ql.bua_an[0]["khoi_luong"], 100)

    def test_khoi_luong_khong_hop_le(self):
        """Kiểm thử trường hợp khoi luong khong hop le."""
        for gia_tri in (0, -1, "nan"):
            with self.assertRaises(ValueError): self.ql.them_khau_phan("2026-01-01", "Sáng", "TP001", gia_tri)

    def test_ngay_khong_hop_le(self):
        """Kiểm thử trường hợp ngay khong hop le."""
        with self.assertRaises(ValueError): self.ql.them_khau_phan("2026-02-30", "Sáng", "TP001", 100)

    def test_muc_tieu_khong(self):
        """Kiểm thử trường hợp muc tieu khong."""
        with self.assertRaises(ValueError): self.ql.luu_muc_tieu(0)

    def test_xoa_bua(self):
        """Kiểm thử trường hợp xoa bua."""
        self.ql.them_khau_phan("2026-01-01", "Sáng", "TP001", 100)
        self.ql.xoa_khau_phan(self.ql.bua_an[0]["id"])
        self.assertEqual(QuanLy(self.ql.kho).bua_an, [])

    def test_xoa_nhieu_chi_cua_nguoi_dung(self):
        """Kiểm thử trường hợp xoa nhieu chi cua nguoi dung."""
        for _ in range(3):
            self.ql.them_khau_phan("2026-01-01", "Sáng", "TP001", 100)
        ma_admin = [x["id"] for x in self.ql.bua_an]
        self.ql.dang_ky("user1", "123456", "user@example.com")
        self.ql.dang_nhap("user1", "123456")
        self.ql.them_khau_phan("2026-01-01", "Trưa", "TP002", 100)
        ma_user = self.ql.bua_an[-1]["id"]
        self.ql.dang_nhap("admin", "123456")
        self.ql.xoa_nhieu_khau_phan([ma_admin[0], ma_admin[1], ma_user])
        con_lai = QuanLy(self.ql.kho).bua_an
        self.assertEqual({x["id"] for x in con_lai}, {ma_admin[2], ma_user})
        self.assertEqual(self.ql.tong_ngay("2026-01-01")["nang_luong"], 130)

    def test_phan_quyen(self):
        """Kiểm thử trường hợp phan quyen."""
        self.ql.dang_ky("user1", "123456", "user@example.com")
        self.ql.dang_nhap("user1", "123456")
        with self.assertRaises(PermissionError): self.ql.xoa_thuc_pham("TP001")

    def test_file_sai(self):
        """Kiểm thử trường hợp file sai."""
        Path(self.tam.name, "bua_an.json").write_text("{", encoding="utf-8")
        with self.assertRaises(ValueError): QuanLy(self.ql.kho)

    def test_file_dung_json_sai_cau_truc(self):
        """Kiểm thử trường hợp file dung json sai cau truc."""
        Path(self.tam.name, "bua_an.json").write_text('{}', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Cấu trúc"): QuanLy(self.ql.kho)

    def test_hai_phien_khong_ghi_de_du_lieu(self):
        """Kiểm thử trường hợp hai phien khong ghi de du lieu."""
        phien_khac = QuanLy(KhoJSON(self.tam.name))
        phien_khac.dang_nhap("admin", "123456")
        self.ql.them_khau_phan("2026-01-01", "Sáng", "TP001", 100)
        with self.assertRaisesRegex(ValueError, "thay đổi bên ngoài"):
            phien_khac.them_khau_phan("2026-01-01", "Trưa", "TP002", 100)
        self.assertEqual(len(QuanLy(KhoJSON(self.tam.name)).bua_an), 1)

    def test_xuat_csv(self):
        """Kiểm thử trường hợp xuat csv."""
        duong_dan = Path(self.tam.name, "bao_cao.csv")
        self.ql.xuat_csv(duong_dan, ["2026-01-01"])
        self.assertIn("2026-01-01", duong_dan.read_text(encoding="utf-8-sig"))

    def test_thuc_don_luu_doc_xoa(self):
        """Kiểm thử trường hợp thuc don luu doc xoa."""
        muc = [{"loai":"Sáng", "ma":"TP001", "khoi_luong":150}]
        self.ql.luu_thuc_don("2026-01-01", muc)
        self.assertEqual(QuanLy(self.ql.kho).thuc_don[0]["muc"][0]["khoi_luong"], 150)
        with self.assertRaises(ValueError): self.ql.luu_thuc_don("2026-01-01", muc)
        self.ql.xoa_thuc_don("2026-01-01")
        self.assertIsNone(self.ql.lay_thuc_don("2026-01-01"))

    def test_thuc_don_rieng_tung_nguoi(self):
        """Kiểm thử trường hợp thuc don rieng tung nguoi."""
        self.ql.luu_thuc_don("2026-01-01", [{"loai":"Sáng", "ma":"TP001", "khoi_luong":100}])
        self.ql.dang_ky("user1", "123456", "user@example.com")
        self.ql.dang_nhap("user1", "123456")
        self.assertIsNone(self.ql.lay_thuc_don("2026-01-01"))

    def test_thuc_don_giu_anh_chup_khi_xoa_thuc_pham(self):
        """Kiểm thử trường hợp thuc don giu anh chup khi xoa thuc pham."""
        self.ql.luu_thuc_don("2026-01-01", [{"loai":"Sáng", "ma":"TP001", "khoi_luong":100}])
        muc = self.ql.lay_thuc_don("2026-01-01")["muc"]
        self.ql.xoa_thuc_pham("TP001")
        self.ql.luu_thuc_don("2026-01-01", muc, ghi_de=True)
        self.assertEqual(self.ql.lay_thuc_don("2026-01-01")["muc"][0]["thuc_pham"]["nang_luong"], 130)

    def test_api_http_503(self):
        """Kiểm thử trường hợp api http 503."""
        loi = urllib.error.HTTPError("https://example.com", 503, "Unavailable", {}, None)
        with patch("du_lieu.urllib.request.urlopen", side_effect=loi):
            with self.assertRaisesRegex(ValueError, "503"): self.ql.tim_api("milk")

    def test_api_du_lieu_thieu_va_hop_le(self):
        """Kiểm thử trường hợp api du lieu thieu va hop le."""
        data = {"hits": [{"code":"12345678", "product_name":"Milk", "nutriments":{"energy-kcal_100g":60,"proteins_100g":3,"carbohydrates_100g":5,"fat_100g":3}}, {"code":"1234", "product_name":"Empty", "nutriments": None}]}
        with patch("du_lieu.urllib.request.urlopen", return_value=BytesIO(json.dumps(data).encode())):
            ket_qua = self.ql.tim_api("milk")
            self.assertEqual(ket_qua[0]["ma"], "OFF_12345678")
            self.ql.luu_thuc_pham(ket_qua[0])
            self.assertEqual(QuanLy(KhoJSON(self.tam.name)).thuc_pham[-1]["ten"], "Milk")

    def test_goi_y(self):
        """Kiểm thử trường hợp goi y."""
        self.ql.luu_muc_tieu(2000)
        for _ in range(30):
            ds = self.ql.goi_y_thuc_don()
            self.assertEqual(set(x["loai"] for x in ds), {"Sáng", "Trưa", "Tối"})
            self.assertTrue(all(20 <= x["khoi_luong"] <= 300 for x in ds))
            tong = sum(next(tp["nang_luong"] for tp in self.ql.thuc_pham if tp["ma"] == x["ma"]) * x["khoi_luong"] / 100 for x in ds)
            self.assertGreaterEqual(tong + 1e-7, 2000)
            self.assertLess(tong, 2002)

    def test_goi_y_chua_co_muc_tieu(self):
        """Kiểm thử trường hợp goi y chua co muc tieu."""
        with self.assertRaisesRegex(ValueError, "mục tiêu"): self.ql.goi_y_thuc_don()

    def test_goi_y_muc_tieu_khong_kha_thi(self):
        """Kiểm thử trường hợp goi y muc tieu khong kha thi."""
        self.ql.luu_muc_tieu(100000)
        with self.assertRaisesRegex(ValueError, "Chưa tìm được"): self.ql.goi_y_thuc_don()


class KiemThuGiaoDien(unittest.TestCase):
    """Kiểm tra những thao tác chính của giao diện Tkinter."""

    def test_chuyen_tai_khoan_va_thuc_don(self):
        """Kiểm tra lọc, sửa món, xóa khẩu phần và chuyển màn hình."""
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent) as thu_muc:
            quan_ly = QuanLy(KhoJSON(thu_muc))
            quan_ly.dang_ky("admin", "123456", "a@example.com", True)
            quan_ly.dang_nhap("admin", "123456")
            root = tk.Tk()
            root.withdraw()
            try:
                with patch("main.QuanLy", return_value=quan_ly):
                    app = UngDung(root)
                app.giao_dien()
                root.update()
                ma_tren_bang = [app.bang_tp.item(i)["values"][0] for i in app.bang_tp.get_children()]
                self.assertEqual(ma_tren_bang, sorted(ma_tren_bang, key=str.casefold))
                self.assertEqual(list(app.chon_tp["values"]), sorted(app.chon_tp["values"], key=str.casefold))
                self.assertEqual(app.loc_nhom_bua.get(), "Tất cả nhóm")
                self.assertEqual(len(app.chon_tp["values"]), len(quan_ly.thuc_pham))
                self.assertEqual(app.loc_nhom_td.get(), "Tất cả nhóm")
                app.chon_tp_td.set("TP001 | Cơm trắng chín")
                app.loc_nhom_td.set("Trứng")
                app.cap_nhat_nhom_thuc_don()
                self.assertEqual(list(app.chon_tp_td["values"]), ["TP003 | Trứng gà luộc"])
                self.assertEqual(app.chon_tp_td.get(), "")
                app.chon_tp_td.set("TP003 | Trứng gà luộc")
                app.them_mon_td()
                self.assertEqual(app.muc_thuc_don[-1]["thuc_pham"]["ma"], "TP003")
                app.bang_td.selection_set("0")
                with patch.object(app, "mo_form_sua_mon") as form:
                    app.sua_mon_td()
                form.call_args.args[1]("Tối", "TP001", "150", None)
                self.assertEqual((app.muc_thuc_don[0]["loai"], app.muc_thuc_don[0]["khoi_luong"]), ("Tối", 150))
                self.assertEqual(app.muc_thuc_don[0]["thuc_pham"]["ma"], "TP001")
                self.assertIn("195.0 kcal", app.tong_thuc_don.cget("text"))
                self.assertTrue(app.thuc_don_chua_luu)
                app.bang_td.selection_set("0")
                app.sua_mon_td()
                cua_so = next(w for w in root.winfo_children() if isinstance(w, tk.Toplevel))
                combobox = [w for w in cua_so.winfo_children() if isinstance(w, ttk.Combobox)]
                combobox[0].set("Trưa")
                combobox[1].set("TP003 | Trứng gà luộc")
                o_luong = next(w for w in cua_so.winfo_children() if isinstance(w, ttk.Entry) and not isinstance(w, ttk.Combobox))
                o_luong.delete(0, "end")
                o_luong.insert(0, "120")
                next(w for w in cua_so.winfo_children() if isinstance(w, ttk.Button)).invoke()
                self.assertEqual((app.muc_thuc_don[0]["loai"], app.muc_thuc_don[0]["thuc_pham"]["ma"], app.muc_thuc_don[0]["khoi_luong"]), ("Trưa", "TP003", 120))
                app.muc_thuc_don.clear()
                app.thuc_don_chua_luu = False
                app.hien_thuc_don()
                app.loc_nhom_td.set("Tất cả nhóm")
                app.cap_nhat_nhom_thuc_don()
                self.assertEqual(len(app.chon_tp_td["values"]), len(quan_ly.thuc_pham))
                app.chon_tp.set("TP001 | Cơm trắng chín")
                app.loc_nhom_bua.set("Trứng")
                app.cap_nhat_nhom_bua_an()
                self.assertEqual(list(app.chon_tp["values"]), ["TP003 | Trứng gà luộc"])
                self.assertEqual(app.chon_tp.get(), "")
                app.loc_nhom_bua.set("Tất cả nhóm")
                app.cap_nhat_nhom_bua_an()
                self.assertEqual(len(app.chon_tp["values"]), len(quan_ly.thuc_pham))
                quan_ly.luu_thuc_pham(dict(ma="TEST1", ten="Món mới", nhom="Nhóm mới", nang_luong=1, protein=1, carbohydrate=1, chat_beo=1))
                app.tai_thuc_pham()
                self.assertIn("Nhóm mới", app.loc_nhom_bua["values"])
                self.assertIn("Nhóm mới", app.loc_nhom_td["values"])
                app.loc_nhom_bua.set("Nhóm mới")
                app.cap_nhat_nhom_bua_an()
                quan_ly.xoa_thuc_pham("TEST1")
                app.tai_thuc_pham()
                self.assertEqual(app.loc_nhom_bua.get(), "Tất cả nhóm")
                ngay = app.ngay.get()
                for _ in range(3):
                    quan_ly.them_khau_phan(ngay, "Sáng", "TP001", 100)
                app.tai_bua()
                self.assertIn("hãy đặt mục tiêu", app.tien_do.nhan.cget("text"))
                cac_dong = app.bang_bua.get_children()
                app.bang_bua.selection_set(cac_dong[:2])
                with patch("main.messagebox.askyesno", return_value=True):
                    app.xoa_bua()
                self.assertEqual(len(quan_ly.lay_bua(ngay)), 1)
                self.assertEqual(len(app.bang_bua.get_children()), 1)
                app.ngay.delete(0, "end")
                app.ngay.insert(0, "2025-01-01")
                app.bang_bua.selection_set(app.bang_bua.get_children())
                with patch("main.messagebox.showwarning") as canh_bao, patch("main.messagebox.askyesno", return_value=True):
                    app.xoa_bua()
                canh_bao.assert_called_once()
                self.assertEqual(len(quan_ly.lay_bua(ngay)), 1)
                quan_ly.luu_muc_tieu(2000)
                app.goi_y_td()
                self.assertGreaterEqual(len(app.muc_thuc_don), 3)
                self.assertIn("2000.0 kcal", app.tien_do_thuc_don.nhan.cget("text"))
                app.dang_nhap()
                app.giao_dien()
                root.update()
                self.assertTrue(app.bang_td.winfo_exists())
            finally:
                root.destroy()


if __name__ == "__main__":
    unittest.main(verbosity=2)
