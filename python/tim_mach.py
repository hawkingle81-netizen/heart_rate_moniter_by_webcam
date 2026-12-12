"""CORE của dự án: biến chuỗi "độ xanh của da" thành nhịp tim.

Chỉ dùng list + vòng lặp + phép cộng chia (không thư viện) -> đây là phần Bill tự code lại.

Ý tưởng:
    1. Mỗi khung hình, camera cho 1 con số: độ xanh trung bình của da mặt.
       Tim đập -> máu dồn lên mặt -> da hút ánh sáng xanh nhiều hơn -> con số giảm nhẹ.
    2. Con số đó bị nhiễu (rung tay, camera) và bị trôi (ánh sáng thay đổi chậm).
       -> lam_muot() bỏ nhiễu nhanh, bo_troi() bỏ phần trôi chậm.
    3. Còn lại là sóng nhịp tim -> tìm các đỉnh sóng -> đo khoảng cách giữa 2 đỉnh -> ra nhịp/phút.
"""


def trung_binh(ds):
    """Trung bình cộng của một list số."""
    return sum(ds) / len(ds)


def trung_vi(ds):
    """Số ở giữa sau khi sắp xếp (ít bị ảnh hưởng bởi 1 giá trị sai)."""
    s = sorted(ds)
    giua = len(s) // 2
    if len(s) % 2 == 1:
        return s[giua]
    return (s[giua - 1] + s[giua]) / 2


def lam_muot(tin_hieu, k):
    """Trung bình trượt: mỗi điểm thay bằng trung bình của k điểm xung quanh nó.

    Giống SMA ở dự án Robot, nhưng lấy điểm ở CẢ 2 BÊN (trước và sau).
    Ví dụ: lam_muot([1, 5, 3, 7, 5], 3) -> [3.0, 3.0, 5.0, 5.0, 6.0]
    """
    nua = k // 2
    ket_qua = []
    for i in range(len(tin_hieu)):
        dau = max(0, i - nua)
        cuoi = min(len(tin_hieu), i + nua + 1)
        ket_qua.append(trung_binh(tin_hieu[dau:cuoi]))
    return ket_qua


def bo_troi(tin_hieu, k):
    """Bỏ phần thay đổi chậm (ánh sáng, cử động): lấy tín hiệu TRỪ đi bản làm mượt rất mạnh của nó.

    Kết quả dao động quanh 0: dương = cao hơn bình thường, âm = thấp hơn.
    """
    nen = lam_muot(tin_hieu, k)
    return [tin_hieu[i] - nen[i] for i in range(len(tin_hieu))]


def tim_dinh(tin_hieu, cach_it_nhat):
    """Trả về list VỊ TRÍ các đỉnh sóng.

    Đỉnh = điểm dương, cao hơn điểm bên trái và không thấp hơn điểm bên phải.
    Hai đỉnh phải cách nhau ít nhất `cach_it_nhat` điểm (tim không đập nhanh vô hạn);
    nếu 2 đỉnh quá gần nhau thì giữ đỉnh cao hơn.
    """
    dinh = []
    for i in range(1, len(tin_hieu) - 1):
        la_dinh = tin_hieu[i] > 0 and tin_hieu[i] > tin_hieu[i - 1] and tin_hieu[i] >= tin_hieu[i + 1]
        if not la_dinh:
            continue
        if len(dinh) == 0 or i - dinh[-1] >= cach_it_nhat:
            dinh.append(i)
        elif tin_hieu[i] > tin_hieu[dinh[-1]]:
            dinh[-1] = i
    return dinh


def nhip_tu_dinh(dinh, fps):
    """Từ vị trí các đỉnh -> nhịp tim (nhịp/phút).

    Khoảng cách giữa 2 đỉnh liền nhau (tính bằng số khung hình) / fps = số giây của 1 nhịp.
    Nhịp/phút = 60 / số giây của 1 nhịp.
    Chống đỉnh sai: chỉ giữ những khoảng gần trung vị (lệch < 25%), rồi lấy trung bình.
    """
    if len(dinh) < 3:
        return None
    khoang = [dinh[i + 1] - dinh[i] for i in range(len(dinh) - 1)]
    giua = trung_vi(khoang)
    khoang_tot = [x for x in khoang if abs(x - giua) <= 0.25 * giua]
    if len(khoang_tot) == 0:
        khoang_tot = [giua]
    giay_moi_nhip = trung_binh(khoang_tot) / fps
    return 60 / giay_moi_nhip


def do_nhip_tim(do_xanh, fps):
    """Ghép tất cả lại. Trả về (nhịp/phút hoặc None, sóng đã làm sạch, vị trí các đỉnh)."""
    k = max(1, round(fps * 0.23))                         # 7 điểm ở 30 fps
    muot = lam_muot(lam_muot(do_xanh, k), k)              # làm mượt 2 lần: bỏ nhiễu nhanh
    song = bo_troi(muot, round(fps * 1.0))                # 1 giây: bỏ phần trôi chậm
    dinh = tim_dinh(song, round(fps * 60 / 180))          # tim người không đập quá 180 nhịp/phút
    return nhip_tu_dinh(dinh, fps), song, dinh


if __name__ == "__main__":
    # Thử nhanh: tạo "tim giả" đập 72 nhịp/phút, quay 30 khung/giây trong 10 giây
    import math
    import random

    fps = 30
    gia = [120 + 0.02 * i + 0.4 * math.sin(2 * math.pi * 1.2 * i / fps) + random.uniform(-0.3, 0.3)
           for i in range(10 * fps)]
    nhip, _, dinh = do_nhip_tim(gia, fps)
    print(f"Tim giả 72 nhịp/phút -> đo được {nhip:.1f} nhịp/phút ({len(dinh)} đỉnh)")
