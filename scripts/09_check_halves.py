"""前半と後半で別々に位相を畳み、同じ波形が両方に出ているかを見る（目視の不安を検査に置き換えるための点検）。

使い方: python scripts/09_check_halves.py 4597 [5225 ...]
入力: results/one/<num>_s0044.json, _lc.csv
出力: results/checks/<num>_halves.png、標準出力に数値

- 周期は 02_one.py の全データの f_lc（P = 2/f_lc）に固定し、半分ごとに周期を探し直すことはしない。
- 前後半の境目は 02_one.py と同じ観測時刻の中央値。
- 各半分で、20 ビンの平均（±標準誤差）を重ねる。一方の半分のビン平均曲線と、他方の半分の点との相関も出す。
- これは点検で、品質や「確かな周期」の判定は変えない。
"""
import json
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import lib_ast as L  # noqa: E402

plt.rcParams["font.family"] = ["Yu Gothic", "Meiryo", "sans-serif"]
NB = 20


def binned(ph, y, nb=NB):
    idx = np.minimum((ph * nb).astype(int), nb - 1)
    m = np.array([y[idx == k].mean() if (idx == k).sum() > 2 else np.nan for k in range(nb)])
    e = np.array([y[idx == k].std(ddof=1) / np.sqrt((idx == k).sum()) if (idx == k).sum() > 2 else np.nan for k in range(nb)])
    return (np.arange(nb) + 0.5) / nb, m, e


def one(num):
    js = json.loads((ROOT / "results" / "one" / f"{num}_s0044.json").read_text(encoding="utf-8"))
    lc = pd.read_csv(ROOT / "results" / "one" / f"{num}_s0044_lc.csv")
    t, m = lc["t"].values, lc["m"].values
    y = L.detrend_poly(t, m, 2)
    f = js["f_lc"]; P_d = 2.0 / f
    t0 = t.min()
    half = np.median(t)
    parts = {"前半": t < half, "後半": t >= half}
    fig, ax = plt.subplots(2, 3, figsize=(15, 8))
    curves = {}
    for row, (lab, sel) in enumerate(parts.items()):
        ph = ((t[sel] - t0) / P_d) % 1.0
        c, mb, eb = binned(ph, y[sel])
        curves[lab] = (ph, y[sel], mb)
        a = ax[row, 0]
        a.plot(ph, y[sel], ".", ms=1.5, alpha=0.25, color="C0")
        a.errorbar(c, mb, eb, fmt="o-", color="C3", ms=4, lw=1.5)
        a.invert_yaxis(); a.set_ylim(0.45, -0.45)
        a.set_title(f"{lab}：P = {P_d*24:.4f} h（二山）で畳む、点 {sel.sum()}")
        # 一山の周期で畳む（比較用）
        ph1 = ((t[sel] - t0) / (P_d / 2)) % 1.0
        c1, mb1, eb1 = binned(ph1, y[sel])
        a = ax[row, 1]
        a.plot(ph1, y[sel], ".", ms=1.5, alpha=0.25, color="C0")
        a.errorbar(c1, mb1, eb1, fmt="o-", color="C2", ms=4, lw=1.5)
        a.invert_yaxis(); a.set_ylim(0.45, -0.45)
        a.set_title(f"{lab}：一山（P/2 = {P_d*12:.4f} h）で畳む")
        fr = np.linspace(0.5, max(12, 1.25 * f), 6000)   # f_lc が 12 c/d を超える天体でも枠に入るように
        amp = L.amp_spectrum(t[sel], y[sel], fr)
        a = ax[row, 2]
        a.plot(fr, amp, lw=0.7); a.axvline(f, color="r", alpha=0.4)
        a.set_title(f"{lab}：振幅スペクトル（赤 = 全データの f_lc）"); a.set_xlabel("周波数 (c/d)")
    for a in ax[:, :2].ravel():
        a.set_xlabel("位相")
    fig.suptitle(f"({num}) {js.get('name','')}  前半・後半の点検  S/N={js['snr']:.1f}  p_odd={js['p_odd']:.1e}")
    fig.tight_layout()
    out = ROOT / "results" / "checks"; out.mkdir(exist_ok=True)
    png = out / f"{num}_halves.png"
    fig.savefig(png, dpi=90); plt.close(fig)
    # 数値：前半のビン曲線と後半のビン曲線の相関、各半分の山の S/N
    (_, _, m1), (_, _, m2) = curves["前半"], curves["後半"]
    ok = np.isfinite(m1) & np.isfinite(m2)
    r = float(np.corrcoef(m1[ok], m2[ok])[0, 1])
    print(f"({num}) P={P_d*24:.4f} h  前半と後半のビン平均曲線の相関 r = {r:.3f}")
    for lab, sel in parts.items():
        fr = np.arange(0.5, 47.0, 1 / (10 * np.ptp(t[sel])))
        amp = L.amp_spectrum(t[sel], y[sel], fr)
        k = np.argmin(np.abs(fr - f))
        pk = amp[max(0, k - 5):k + 6].max()
        print(f"   {lab}: f_lc での振幅 {pk:.4f} mag、スペクトル中央値との比 {pk/np.median(amp):.1f}、"
              f"ビン曲線の振れ幅 {np.nanmax(curves[lab][2]) - np.nanmin(curves[lab][2]):.3f} mag")
    print(f"   -> {png}")


if __name__ == "__main__":
    for a in sys.argv[1:]:
        one(int(a))
