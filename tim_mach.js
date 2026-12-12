// CORE – chuyển nguyên từ tim_mach.py (code của Bill) sang JavaScript, cùng thuật toán, cùng con số.
// Thêm: lấy mẫu đều 30 khung/giây, phương pháp POS và FFT kiểm tra chéo (giống xu_ly.py).
(function (goc) {
  "use strict";
  const FPS = 30;

  function trungBinh(ds) { let s = 0; for (const x of ds) s += x; return s / ds.length; }

  function trungVi(ds) {
    const s = [...ds].sort((a, b) => a - b);
    const giua = Math.floor(s.length / 2);
    return s.length % 2 === 1 ? s[giua] : (s[giua - 1] + s[giua]) / 2;
  }

  function lamMuot(tinHieu, k) {
    const nua = Math.floor(k / 2), ketQua = [];
    for (let i = 0; i < tinHieu.length; i++) {
      const dau = Math.max(0, i - nua), cuoi = Math.min(tinHieu.length, i + nua + 1);
      let s = 0;
      for (let j = dau; j < cuoi; j++) s += tinHieu[j];
      ketQua.push(s / (cuoi - dau));
    }
    return ketQua;
  }

  function boTroi(tinHieu, k) {
    const nen = lamMuot(tinHieu, k);
    return tinHieu.map((x, i) => x - nen[i]);
  }

  function timDinh(tinHieu, cachItNhat) {
    const dinh = [];
    for (let i = 1; i < tinHieu.length - 1; i++) {
      const laDinh = tinHieu[i] > 0 && tinHieu[i] > tinHieu[i - 1] && tinHieu[i] >= tinHieu[i + 1];
      if (!laDinh) continue;
      if (dinh.length === 0 || i - dinh[dinh.length - 1] >= cachItNhat) dinh.push(i);
      else if (tinHieu[i] > tinHieu[dinh[dinh.length - 1]]) dinh[dinh.length - 1] = i;
    }
    return dinh;
  }

  function nhipTuDinh(dinh, fps) {
    if (dinh.length < 3) return null;
    const khoang = [];
    for (let i = 0; i < dinh.length - 1; i++) khoang.push(dinh[i + 1] - dinh[i]);
    const giua = trungVi(khoang);
    let khoangTot = khoang.filter((x) => Math.abs(x - giua) <= 0.25 * giua);
    if (khoangTot.length === 0) khoangTot = [giua];
    return 60 / (trungBinh(khoangTot) / fps);
  }

  function doNhipTim(doXanh, fps) {
    const k = Math.max(1, Math.round(fps * 0.23));
    const muot = lamMuot(lamMuot(doXanh, k), k);
    const song = boTroi(muot, Math.round(fps * 1.0));
    const dinh = timDinh(song, Math.round((fps * 60) / 180));
    return { nhip: nhipTuDinh(dinh, fps), song, dinh };
  }

  // ---- phần của thầy (xu_ly.py) ----
  function layMauDeu(thoiGian, rgb, fps = FPS) {
    const ra = [];
    let j = 0;
    for (let t = thoiGian[0]; t < thoiGian[thoiGian.length - 1]; t += 1 / fps) {
      while (j < thoiGian.length - 2 && thoiGian[j + 1] < t) j++;
      const t0 = thoiGian[j], t1 = thoiGian[j + 1];
      const a = t1 > t0 ? (t - t0) / (t1 - t0) : 0;
      ra.push([0, 1, 2].map((c) => rgb[j][c] * (1 - a) + rgb[j + 1][c] * a));
    }
    return ra;
  }

  function tinHieuPos(rgb, fps = FPS) {
    const n = rgb.length, l = Math.floor(1.6 * fps), h = new Array(n).fill(0);
    for (let cuoi = l; cuoi <= n; cuoi++) {
      const tb = [0, 1, 2].map((c) => { let s = 0; for (let i = cuoi - l; i < cuoi; i++) s += rgb[i][c]; return s / l; });
      const s0 = [], s1 = [];
      for (let i = cuoi - l; i < cuoi; i++) {
        const r = rgb[i][0] / tb[0], g = rgb[i][1] / tb[1], b = rgb[i][2] / tb[2];
        s0.push(g - b); s1.push(-2 * r + g + b);
      }
      const lech = (a) => { const m = trungBinh(a); return Math.sqrt(trungBinh(a.map((x) => (x - m) ** 2))); };
      const alpha = lech(s0) / (lech(s1) + 1e-9);
      const hh = s0.map((x, i) => x + alpha * s1[i]);
      const m = trungBinh(hh);
      for (let i = 0; i < l; i++) h[cuoi - l + i] += hh[i] - m;
    }
    return h.map((x) => x * 100);
  }

  function nhipFFT(song, fps = FPS) {
    const n = song.length;
    if (n < 4 * fps) return null;
    const m = trungBinh(song);
    const x = song.map((v, i) => (v - m) * (0.5 - 0.5 * Math.cos((2 * Math.PI * i) / (n - 1))));
    let tot = null, manhNhat = -1;
    for (let bpm = 42; bpm <= 180; bpm += 0.25) {
      const w = (2 * Math.PI * bpm) / 60 / fps;
      let re = 0, im = 0;
      for (let i = 0; i < n; i++) { re += x[i] * Math.cos(w * i); im -= x[i] * Math.sin(w * i); }
      const p = re * re + im * im;
      if (p > manhNhat) { manhNhat = p; tot = bpm; }
    }
    return tot;
  }

  function phanTich(thoiGian, rgb, phuongPhap = "xanh") {
    const deu = layMauDeu(thoiGian, rgb);
    const tin = phuongPhap === "pos" ? tinHieuPos(deu) : deu.map((p) => -p[1]);
    const kq = doNhipTim(tin, FPS);
    return { nhip: kq.nhip, nhipFFT: nhipFFT(kq.song), song: kq.song, dinh: kq.dinh };
  }

  goc.TimMach = { FPS, trungBinh, trungVi, lamMuot, boTroi, timDinh, nhipTuDinh, doNhipTim, layMauDeu, tinHieuPos, nhipFFT, phanTich };
})(typeof window !== "undefined" ? window : globalThis);
