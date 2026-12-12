"""App đo nhịp tim bằng webcam (bản của thầy).

Chạy:   python3 app_nhip_tim.py                      (Windows: python app_nhip_tim.py)
Ghi số liệu thí nghiệm:
        python3 app_nhip_tim.py --ten Bill --dieu-kien chuan

Phím:   R = ghi 30 giây để làm thí nghiệm     M = đổi phương pháp (xanh / pos)     Q = thoát
Mẹo:    ngồi yên, mặt đủ sáng, nhìn thẳng camera; chờ ~10 giây cho số ổn định.
"""
import argparse
import csv
import os
import time
from collections import deque
from datetime import datetime

import cv2
import numpy as np

from xu_ly import FPS_CHUAN, TheoDoiMat, mau_trung_binh, phan_tich, vung_da

DIEU_KIEN = ["chuan", "toi", "van_dong", "cu_dong", "xa"]
THU_MUC = os.path.dirname(os.path.abspath(__file__))
THU_MUC_DO = os.path.join(THU_MUC, "du_lieu_do")
BANG_GHI = os.path.join(THU_MUC, "bang_ghi.csv")

RONG = 640
CAO_BANG = 230
CUA_SO_GIAY = 10          # đo nhịp trên 10 giây gần nhất


def doc_tham_so():
    p = argparse.ArgumentParser(description="Đo nhịp tim bằng webcam")
    p.add_argument("--camera", type=int, default=0, help="số thứ tự webcam (mặc định 0)")
    p.add_argument("--video", help="đọc từ file video thay vì webcam")
    p.add_argument("--ten", default="khach", help="tên người được đo (để ghi thí nghiệm)")
    p.add_argument("--dieu-kien", default="chuan", choices=DIEU_KIEN, help="điều kiện thí nghiệm")
    p.add_argument("--giay-ghi", type=int, default=30, help="số giây mỗi lần ghi")
    p.add_argument("--phuong-phap", default="xanh", choices=["xanh", "pos"])
    p.add_argument("--khong-tim-mat", action="store_true", help="dùng ô giữa hình thay vì tìm mặt")
    p.add_argument("--khong-hien", action="store_true", help="không mở cửa sổ (chỉ dùng với --video)")
    return p.parse_args()


def ve_chu(anh, chu, xy, co=0.6, mau=(255, 255, 255), day=1):
    cv2.putText(anh, chu, xy, cv2.FONT_HERSHEY_SIMPLEX, co, (0, 0, 0), day + 3, cv2.LINE_AA)
    cv2.putText(anh, chu, xy, cv2.FONT_HERSHEY_SIMPLEX, co, mau, day, cv2.LINE_AA)


def ve_bang(song, dinh, nhip, nhip_kiem_tra, trang_thai, phuong_phap, tim_dap):
    """Bảng dưới video: sóng nhịp tim + con số."""
    bang = np.full((CAO_BANG, RONG, 3), 25, np.uint8)
    x0, y0, w, h = 10, 10, 400, 150
    cv2.rectangle(bang, (x0, y0), (x0 + w, y0 + h), (60, 60, 60), 1)
    if song is not None and len(song) > 2:
        s = np.asarray(song)
        bien = max(np.abs(s).max(), 1e-6)
        xs = x0 + np.arange(len(s)) * w / (len(s) - 1)
        ys = y0 + h / 2 - s / bien * (h / 2 - 8)
        cv2.polylines(bang, [np.column_stack([xs, ys]).astype(np.int32)], False, (80, 255, 120), 2, cv2.LINE_AA)
        for i in dinh:
            cv2.circle(bang, (int(xs[i]), int(ys[i])), 5, (60, 60, 255), -1, cv2.LINE_AA)
    ve_chu(bang, f"Song nhip tim ({phuong_phap}) - {CUA_SO_GIAY} giay gan nhat", (x0, y0 + h + 22), 0.5, (180, 180, 180))

    # trái tim đập + con số
    tam = (480, 70)
    cv2.circle(bang, tam, 30 if tim_dap else 22, (60, 60, 255), -1, cv2.LINE_AA)
    if nhip is None:
        ve_chu(bang, "--", (520, 85), 1.4, (255, 255, 255), 3)
    else:
        ve_chu(bang, f"{nhip:.0f}", (520, 85), 1.4, (255, 255, 255), 3)
    ve_chu(bang, "nhip/phut", (520, 112), 0.5, (200, 200, 200))
    if nhip_kiem_tra is not None:
        ve_chu(bang, f"FFT: {nhip_kiem_tra:.0f}", (450, 145), 0.5, (170, 170, 170))
    ve_chu(bang, trang_thai, (x0, CAO_BANG - 12), 0.55, (0, 220, 255))
    ve_chu(bang, "R=ghi  M=doi cach  Q=thoat", (400, CAO_BANG - 12), 0.45, (150, 150, 150))
    return bang


def luu_ban_ghi(args, thoi_gian, rgb, phuong_phap):
    """Lưu dữ liệu thô 1 lần ghi + hỏi số trên máy kẹp ngón tay, ghi vào bang_ghi.csv."""
    os.makedirs(THU_MUC_DO, exist_ok=True)
    ten_tep = f"{args.ten}_{args.dieu_kien}_{datetime.now():%Y%m%d_%H%M%S}.csv"
    with open(os.path.join(THU_MUC_DO, ten_tep), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["t", "r", "g", "b"])
        t0 = thoi_gian[0]
        for t, (r, g, b) in zip(thoi_gian, rgb):
            w.writerow([f"{t - t0:.4f}", f"{r:.4f}", f"{g:.4f}", f"{b:.4f}"])

    nhip, nhip_kt, _, _ = phan_tich(thoi_gian, rgb, phuong_phap)
    nhip_txt = "?" if nhip is None else f"{nhip:.1f}"
    print(f"\nĐã lưu du_lieu_do/{ten_tep}  ->  webcam đo được: {nhip_txt} nhịp/phút")

    may_kep = ""
    if not args.khong_hien:
        while True:
            may_kep = input("Số trên MÁY KẸP NGÓN TAY lúc vừa đo (Enter để bỏ qua): ").strip()
            if may_kep == "" or may_kep.isdigit():
                break
            print("  -> chỉ gõ số, ví dụ 76")
    moi = not os.path.exists(BANG_GHI)
    with open(BANG_GHI, "a", newline="") as f:
        w = csv.writer(f)
        if moi:
            w.writerow(["tep", "nguoi", "dieu_kien", "nhip_webcam", "nhip_may_kep"])
        w.writerow([ten_tep, args.ten, args.dieu_kien, nhip_txt, may_kep])
    print("Đã ghi vào bang_ghi.csv. Quay lại cửa sổ camera để đo tiếp.\n")
    return nhip


def main():
    args = doc_tham_so()
    nguon = args.video if args.video else args.camera
    cap = cv2.VideoCapture(nguon)
    if not cap.isOpened():
        print("Không mở được camera/video.")
        print("Mac: System Settings > Privacy & Security > Camera > bật cho Terminal, rồi chạy lại.")
        return
    fps_video = cap.get(cv2.CAP_PROP_FPS) or FPS_CHUAN

    mat = TheoDoiMat()
    thoi_gian, mau = deque(), deque()
    nhip_gan_day = deque(maxlen=15)
    dang_ghi, ghi_t, ghi_rgb, ghi_bat_dau = False, [], [], 0
    phuong_phap = args.phuong_phap
    mat_mat = 0
    so_khung = 0
    ket_qua_video = []
    song, dinh, nhip_kt, tim_dap = None, [], None, False

    while True:
        ok, anh = cap.read()
        if not ok:
            break
        so_khung += 1
        t = so_khung / fps_video if args.video else time.time()
        anh = cv2.resize(anh, (RONG, int(anh.shape[0] * RONG / anh.shape[1])))
        if not args.video:
            anh = cv2.flip(anh, 1)        # như soi gương

        if args.khong_tim_mat:
            cao, rong = anh.shape[:2]
            khung = (rong // 2 - 100, cao // 2 - 120, 200, 240)
        else:
            khung = mat.cap_nhat(anh)

        if khung is None:
            mat_mat += 1
            if mat_mat > 15:              # mất mặt hơn nửa giây -> đo lại từ đầu
                thoi_gian.clear(); mau.clear(); nhip_gan_day.clear()
                song, dinh, nhip_kt = None, [], None
            trang_thai = "Khong thay khuon mat - nhin thang camera"
        else:
            mat_mat = 0
            cac_vung = vung_da(khung)
            rgb = mau_trung_binh(anh, cac_vung)
            x, y, w, h = khung
            cv2.rectangle(anh, (x, y), (x + w, y + h), (200, 200, 200), 1)
            for x1, y1, x2, y2 in cac_vung:
                cv2.rectangle(anh, (x1, y1), (x2, y2), (80, 255, 120), 2)
            thoi_gian.append(t); mau.append(rgb)
            while thoi_gian and t - thoi_gian[0] > CUA_SO_GIAY:
                thoi_gian.popleft(); mau.popleft()
            if dang_ghi:
                ghi_t.append(t); ghi_rgb.append(rgb)

            da_co = t - thoi_gian[0]
            if da_co >= 5:
                nhip, nhip_kt, song, dinh = phan_tich(list(thoi_gian), list(mau), phuong_phap)
                if nhip is not None:
                    nhip_gan_day.append(nhip)
                tim_dap = len(dinh) > 0 and len(song) - 1 - dinh[-1] < 0.2 * FPS_CHUAN
                trang_thai = "Dang do - ngoi yen nhe"
            else:
                trang_thai = f"Dang lay du lieu... {da_co:.0f}/5 giay"

        nhip_hien = float(np.median(nhip_gan_day)) if nhip_gan_day else None
        if args.video and nhip_hien is not None and so_khung % int(fps_video) == 0:
            ket_qua_video.append(nhip_hien)

        if dang_ghi:
            con = args.giay_ghi - (t - ghi_bat_dau)
            ve_chu(anh, f"DANG GHI {args.ten}/{args.dieu_kien}: con {con:.0f} giay", (10, 30), 0.7, (60, 60, 255), 2)
            if con <= 0:
                dang_ghi = False
                if len(ghi_t) > 5 * FPS_CHUAN:
                    luu_ban_ghi(args, ghi_t, ghi_rgb, phuong_phap)
                else:
                    print("Bản ghi quá ngắn (mất mặt nhiều quá) - ghi lại nhé.")

        if args.khong_hien:
            continue
        cv2.imshow("Do nhip tim bang webcam", np.vstack([anh, ve_bang(song, dinh, nhip_hien, nhip_kt,
                                                                        trang_thai, phuong_phap, tim_dap)]))
        phim = cv2.waitKey(1) & 0xFF
        if phim in (ord("q"), 27):
            break
        if phim == ord("m"):
            phuong_phap = "pos" if phuong_phap == "xanh" else "xanh"
            nhip_gan_day.clear()
        if phim == ord("r") and not dang_ghi:
            dang_ghi, ghi_t, ghi_rgb, ghi_bat_dau = True, [], [], t
            print(f"Bắt đầu ghi {args.giay_ghi} giây: {args.ten} / {args.dieu_kien}")

    cap.release()
    cv2.destroyAllWindows()
    if args.video:
        print("Nhịp đo được mỗi giây:", [round(v) for v in ket_qua_video])
        if ket_qua_video:
            print(f"Cuối cùng: {ket_qua_video[-1]:.1f} nhịp/phút")


if __name__ == "__main__":
    main()
