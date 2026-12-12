"""Tổng hợp thí nghiệm: webcam đo nhịp tim chính xác đến đâu trong 5 điều kiện?

Đọc bang_ghi.csv (do app_nhip_tim.py ghi) + dữ liệu thô trong du_lieu_do/,
tính lại nhịp tim bằng 2 cách (đếm đỉnh của Bill và FFT), so với máy kẹp ngón tay.

Chạy:   python3 thi_nghiem.py
Kết quả: in bảng ra màn hình, lưu ket_qua.md và 2 biểu đồ trong ket_qua/
"""
import csv
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from xu_ly import phan_tich  # noqa: E402

THU_MUC = os.path.dirname(os.path.abspath(__file__))
TEN_DIEU_KIEN = {
    "chuan": "1. Sáng đủ, ngồi yên",
    "toi": "2. Phòng tối",
    "van_dong": "3. Sau khi vận động",
    "cu_dong": "4. Vừa nói vừa cử động",
    "xa": "5. Ngồi xa 1,5 m",
}


def doc_ban_ghi(ten_tep):
    thoi_gian, rgb = [], []
    with open(os.path.join(THU_MUC, "du_lieu_do", ten_tep)) as f:
        for dong in csv.DictReader(f):
            thoi_gian.append(float(dong["t"]))
            rgb.append((float(dong["r"]), float(dong["g"]), float(dong["b"])))
    return thoi_gian, rgb


def doc_ket_qua(phuong_phap="xanh"):
    """Mỗi lần đo -> dict: điều kiện, người, máy kẹp, webcam (đếm đỉnh), webcam (FFT)."""
    ket_qua = []
    with open(os.path.join(THU_MUC, "bang_ghi.csv")) as f:
        for dong in csv.DictReader(f):
            if not dong["nhip_may_kep"]:
                continue                       # lần đo không có số máy kẹp -> bỏ
            thoi_gian, rgb = doc_ban_ghi(dong["tep"])
            nhip, nhip_fft, _, _ = phan_tich(thoi_gian, rgb, phuong_phap)
            ket_qua.append({
                "dieu_kien": dong["dieu_kien"],
                "nguoi": dong["nguoi"],
                "may_kep": float(dong["nhip_may_kep"]),
                "dem_dinh": nhip,
                "fft": nhip_fft,
            })
    return ket_qua


def sai_so(lan_do, cach):
    """Sai lệch tuyệt đối so với máy kẹp; đo không ra số thì tính là trượt hẳn (None)."""
    if lan_do[cach] is None:
        return None
    return abs(lan_do[cach] - lan_do["may_kep"])


def tong_hop(ket_qua, cach):
    """Theo từng điều kiện: số lần đo, sai số trung bình, % lần đo lệch không quá 5 nhịp/phút."""
    bang = {}
    for ma in TEN_DIEU_KIEN:
        cac_lan = [lan for lan in ket_qua if lan["dieu_kien"] == ma]
        if not cac_lan:
            continue
        cac_sai_so = [sai_so(lan, cach) for lan in cac_lan]
        co_so = [s for s in cac_sai_so if s is not None]
        bang[ma] = {
            "so_lan": len(cac_lan),
            "sai_so_tb": sum(co_so) / len(co_so) if co_so else None,
            "dat_pt": 100 * sum(1 for s in co_so if s <= 5) / len(cac_lan),
        }
    return bang


def ve_bieu_do(ket_qua, bang_dinh, bang_fft):
    os.makedirs(os.path.join(THU_MUC, "ket_qua"), exist_ok=True)

    # 1) sai số theo điều kiện
    cac_ma = list(bang_dinh)
    nhan = [TEN_DIEU_KIEN[m].split(". ")[1] for m in cac_ma]
    x = range(len(cac_ma))
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.bar([i - 0.2 for i in x], [bang_dinh[m]["sai_so_tb"] or 0 for m in cac_ma], 0.4, label="Đếm đỉnh (code của Bill)")
    ax.bar([i + 0.2 for i in x], [bang_fft[m]["sai_so_tb"] or 0 for m in cac_ma], 0.4, label="FFT (kiểm tra chéo)")
    cao_nhat = max([b[m]["sai_so_tb"] or 0 for b in (bang_dinh, bang_fft) for m in cac_ma])
    ax.set_ylim(0, max(7, cao_nhat * 1.15))
    ax.axhline(5, color="gray", linestyle="--", linewidth=1)
    ax.text(len(cac_ma) - 0.6, 5.2, "mức tốt: lệch ≤ 5", ha="right", color="gray")
    ax.set_xticks(list(x))
    ax.set_xticklabels(nhan)
    ax.set_ylabel("Sai số trung bình (nhịp/phút)")
    ax.set_title("Webcam đo nhịp tim lệch bao nhiêu so với máy kẹp ngón tay?")
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(THU_MUC, "ket_qua", "sai_so_theo_dieu_kien.png"), dpi=150)
    plt.close(fig)

    # 2) webcam vs máy kẹp
    fig, ax = plt.subplots(figsize=(6, 6))
    for ma in cac_ma:
        diem = [lan for lan in ket_qua if lan["dieu_kien"] == ma and lan["dem_dinh"] is not None]
        ax.scatter([d["may_kep"] for d in diem], [d["dem_dinh"] for d in diem], label=TEN_DIEU_KIEN[ma], s=50)
    tat_ca = [lan["may_kep"] for lan in ket_qua] + [lan["dem_dinh"] for lan in ket_qua if lan["dem_dinh"]]
    thap, cao = min(tat_ca) - 10, max(tat_ca) + 10
    ax.plot([thap, cao], [thap, cao], "k--", linewidth=1, label="đo đúng tuyệt đối")
    ax.set_xlim(thap, cao)
    ax.set_ylim(thap, cao)
    ax.set_xlabel("Máy kẹp ngón tay (nhịp/phút)")
    ax.set_ylabel("Webcam (nhịp/phút)")
    ax.set_title("Mỗi chấm = 1 lần đo")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(THU_MUC, "ket_qua", "webcam_vs_may_kep.png"), dpi=150)
    plt.close(fig)


def so(v):
    return "–" if v is None else f"{v:.1f}"


def main():
    ket_qua = doc_ket_qua()
    if not ket_qua:
        print("Chưa có lần đo nào có số máy kẹp trong bang_ghi.csv.")
        return
    bang_dinh = tong_hop(ket_qua, "dem_dinh")
    bang_fft = tong_hop(ket_qua, "fft")

    dong = ["| Điều kiện | Số lần đo | Sai số TB – đếm đỉnh | Đạt (lệch ≤ 5) | Sai số TB – FFT | Đạt – FFT |",
            "|---|---|---|---|---|---|"]
    for ma in bang_dinh:
        d, f = bang_dinh[ma], bang_fft[ma]
        dong.append(f"| {TEN_DIEU_KIEN[ma]} | {d['so_lan']} | {so(d['sai_so_tb'])} | {d['dat_pt']:.0f}% "
                    f"| {so(f['sai_so_tb'])} | {f['dat_pt']:.0f}% |")
    bang_md = "\n".join(dong)
    print(bang_md)

    chi_tiet = ["| Người | Điều kiện | Máy kẹp | Webcam (đếm đỉnh) | Webcam (FFT) |", "|---|---|---|---|---|"]
    for lan in ket_qua:
        chi_tiet.append(f"| {lan['nguoi']} | {TEN_DIEU_KIEN[lan['dieu_kien']]} | {lan['may_kep']:.0f} "
                        f"| {so(lan['dem_dinh'])} | {so(lan['fft'])} |")

    with open(os.path.join(THU_MUC, "ket_qua.md"), "w") as f:
        f.write("# Kết quả thí nghiệm: Webcam đo nhịp tim\n\n")
        f.write("Sai số = |webcam − máy kẹp ngón tay| (nhịp/phút). Đạt = lệch không quá 5 nhịp/phút.\n\n")
        f.write(bang_md + "\n\n## Từng lần đo\n\n" + "\n".join(chi_tiet) + "\n\n")
        f.write("![](ket_qua/sai_so_theo_dieu_kien.png)\n\n![](ket_qua/webcam_vs_may_kep.png)\n")
    ve_bieu_do(ket_qua, bang_dinh, bang_fft)
    print("\nĐã lưu ket_qua.md và ket_qua/*.png")


if __name__ == "__main__":
    main()
