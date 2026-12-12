"""Phần của THẦY (Bill chỉ cần hiểu ý, không cần code lại):
    - tìm khuôn mặt, chọn vùng da (trán + 2 má), lấy màu trung bình
    - đổi chuỗi khung hình có thời gian lộn xộn -> đều 30 khung/giây
    - phương pháp POS (nâng cao, dùng cả 3 màu) và FFT (kiểm tra chéo)
"""
import cv2
import numpy as np

from tim_mach import do_nhip_tim

FPS_CHUAN = 30
_bo_tim_mat = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")


class TheoDoiMat:
    """Tìm khuôn mặt lớn nhất và làm mượt khung (để vùng da không rung)."""

    def __init__(self, do_muot=0.2):
        self.khung = None          # (x, y, w, h) dạng số thực
        self.do_muot = do_muot

    def cap_nhat(self, anh):
        nho = cv2.resize(anh, None, fx=0.5, fy=0.5)
        xam = cv2.equalizeHist(cv2.cvtColor(nho, cv2.COLOR_BGR2GRAY))
        mats = _bo_tim_mat.detectMultiScale(xam, scaleFactor=1.15, minNeighbors=5, minSize=(50, 50))
        if len(mats) == 0:
            return None
        x, y, w, h = max(mats, key=lambda m: m[2] * m[3]) * 2
        moi = np.array([x, y, w, h], dtype=float)
        if self.khung is None or abs(moi[0] - self.khung[0]) > 0.5 * self.khung[2]:
            self.khung = moi                       # mặt mới hoặc nhảy xa -> lấy luôn
        else:
            self.khung = self.khung * (1 - self.do_muot) + moi * self.do_muot
        return tuple(int(v) for v in self.khung)


def vung_da(khung):
    """Trán + má trái + má phải, tính theo tỉ lệ khuôn mặt. Trả về list (x1, y1, x2, y2)."""
    x, y, w, h = khung
    def o(a, b, c, d):
        return (int(x + a * w), int(y + b * h), int(x + c * w), int(y + d * h))
    return [o(0.30, 0.08, 0.70, 0.22),    # trán
            o(0.15, 0.55, 0.35, 0.72),    # má trái
            o(0.65, 0.55, 0.85, 0.72)]    # má phải


def mau_trung_binh(anh, cac_vung):
    """Trung bình (R, G, B) của tất cả điểm ảnh trong các vùng da."""
    tong = np.zeros(3)
    dem = 0
    for x1, y1, x2, y2 in cac_vung:
        manh = anh[max(y1, 0):y2, max(x1, 0):x2].reshape(-1, 3).astype(float)
        tong += manh.sum(axis=0)
        dem += len(manh)
    if dem == 0:
        return None
    b, g, r = tong / dem          # OpenCV lưu theo thứ tự B, G, R
    return (r, g, b)


def lay_mau_deu(thoi_gian, rgb, fps=FPS_CHUAN):
    """Webcam không đều 30 khung/giây -> nội suy thành đúng fps khung/giây."""
    t = np.asarray(thoi_gian, dtype=float)
    rgb = np.asarray(rgb, dtype=float)
    t_deu = np.arange(t[0], t[-1], 1 / fps)
    return np.column_stack([np.interp(t_deu, t, rgb[:, i]) for i in range(3)])


def tin_hieu_pos(rgb, fps=FPS_CHUAN):
    """Phương pháp POS (Wang và cộng sự, 2017): trộn 3 màu để khử ảnh hưởng của ánh sáng và cử động."""
    n = len(rgb)
    l = int(1.6 * fps)
    h_tong = np.zeros(n)
    chieu = np.array([[0, 1, -1], [-2, 1, 1]])
    for cuoi in range(l, n + 1):
        c = rgb[cuoi - l:cuoi].T
        c = c / c.mean(axis=1, keepdims=True)
        s = chieu @ c
        h = s[0] + (s[0].std() / (s[1].std() + 1e-9)) * s[1]
        h_tong[cuoi - l:cuoi] += h - h.mean()
    return h_tong


def chuoi_tin_hieu(rgb_deu, phuong_phap):
    """'xanh' = kênh xanh lá (cách của Bill, đảo dấu cho đỉnh sóng = lúc máu dồn lên). 'pos' = nâng cao."""
    if phuong_phap == "pos":
        return list(tin_hieu_pos(rgb_deu) * 100)
    return list(-rgb_deu[:, 1])


def nhip_fft(song, fps=FPS_CHUAN):
    """Kiểm tra chéo: tìm tần số mạnh nhất trong khoảng 42-180 nhịp/phút bằng FFT."""
    song = np.asarray(song, dtype=float)
    if len(song) < 4 * fps:
        return None
    song = (song - song.mean()) * np.hanning(len(song))
    n = 8 * len(song)
    pho = np.abs(np.fft.rfft(song, n))
    tan_so = np.fft.rfftfreq(n, 1 / fps) * 60
    trong_khoang = (tan_so >= 42) & (tan_so <= 180)
    return float(tan_so[trong_khoang][np.argmax(pho[trong_khoang])])


def phan_tich(thoi_gian, rgb, phuong_phap="xanh"):
    """Trọn gói: thời gian + màu thô -> (nhịp Bill, nhịp FFT, sóng, đỉnh)."""
    rgb_deu = lay_mau_deu(thoi_gian, rgb)
    tin_hieu = chuoi_tin_hieu(rgb_deu, phuong_phap)
    nhip, song, dinh = do_nhip_tim(tin_hieu, FPS_CHUAN)
    return nhip, nhip_fft(song), song, dinh
