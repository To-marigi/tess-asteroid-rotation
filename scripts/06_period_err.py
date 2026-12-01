"""周期の誤差を、ピリオドグラムの山の幅（FWHM）から出す（2026-11-30 追加。結果を見た後の決定。notes/decisions.md 参照）。

定義
- 入力は 02_one.py が保存したライトカーブ（results/one/<num>_s0044_lc.csv）。これは周期探索に使ったのと同じ点。
- 2 次式を引き、f_lc の周りの細かい格子でパワー（振幅の 2 乗）を計算する。山の頂点から両側へ、パワーが半分になる
  周波数を線形補間で求め、その差を FWHM とする。
- σ_f = FWHM / 2（半値半幅）。自転周期 P = 2/f_lc なので σ_P = P · σ_f / f_lc。
- これは周波数分解能（≈1/T）に当たり、S/N の高い天体では保守的な（大きめの）値になる。
- 独立な点検として、前半と後半の f_lc（02_one.py の half_f_lc）から出した周期の差 |P1 − P2| を並べる。
- 検証組の確かな周期では、|P − P_LCDB| / σ_P も出して、誤差の大きさが妥当かを見る（LCDB 側の誤差は無視）。

出力: results/period_err_s44.csv（解析できた全天体）

2026-12-01: 入力を CCD 4 の台帳からカメラ 1 全体の台帳（05_merge.py、351 天体）に広げた。計算方法は変えていない。
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import lib_ast as L  # noqa: E402

CENSUS = ROOT / "results" / "s44_cam1_ledger.csv"   # カメラ 1 全体（CCD 1〜4）
ONE = ROOT / "results" / "one"
OUT = ROOT / "results" / "period_err_s44.csv"


def half_width(f, p, i0, level):
    """p[i0] が頂点。両側で p が level を下回る位置を線形補間。見つからなければ NaN。"""
    lo = hi = np.nan
    for j in range(i0, 0, -1):
        if p[j - 1] < level <= p[j]:
            lo = f[j - 1] + (level - p[j - 1]) / (p[j] - p[j - 1]) * (f[j] - f[j - 1]); break
    for j in range(i0, len(p) - 1):
        if p[j + 1] < level <= p[j]:
            hi = f[j] + (p[j] - level) / (p[j] - p[j + 1]) * (f[j + 1] - f[j]); break
    return lo, hi


def fwhm(t, m, f_lc):
    T = np.ptp(t)
    y = L.detrend_poly(t, m, 2)
    for w in (2.0, 5.0):   # まず ±2/T、半値に届かなければ ±5/T
        fr = np.linspace(max(f_lc - w / T, 1e-3), f_lc + w / T, 4001)   # 遅い自転で負にならないように
        p = L.amp_spectrum(t, y, fr) ** 2
        # 窓の最大ではなく、f_lc に最も近い局所最大を山とする（窓に別の山が入る天体がある）
        i0 = int(np.argmin(np.abs(fr - f_lc)))
        while 0 < i0 < len(p) - 1 and max(p[i0 - 1], p[i0 + 1]) > p[i0]:
            i0 += 1 if p[i0 + 1] > p[i0 - 1] else -1
        lo, hi = half_width(fr, p, i0, 0.5 * p[i0])
        if np.isfinite(lo) and np.isfinite(hi):
            return float(fr[i0]), float(hi - lo), T
    return float(fr[i0]), np.nan, T


def main():
    c = pd.read_csv(CENSUS, encoding="utf-8-sig")
    rows = []
    for _, r in c[c["status"] == "ok"].iterrows():
        n = int(r["num"])
        js = json.loads((ONE / f"{n}_s0044.json").read_text(encoding="utf-8"))
        lc = pd.read_csv(ONE / f"{n}_s0044_lc.csv")
        f_lc = js["f_lc"]
        f_pk, fw, T = fwhm(lc["t"].values, lc["m"].values, f_lc)
        P = 2.0 / f_lc * 24
        sig_f = fw / 2
        sig_P = P * sig_f / f_lc
        hf = js.get("half_f_lc") or []
        dP_half = abs(48 / hf[0] - 48 / hf[1]) if len(hf) == 2 else np.nan
        lP = r["lcdb_P"]
        rows.append(dict(
            num=n, name=r["name"], quality=r["quality"], firm=bool(r["firm"]), known=bool(r["known"]),
            heldout=str(r["heldout"]) == "True", arc_d=T, f_lc=f_lc, f_peak_refit=f_pk,
            fwhm_f=fw, fwhm_x_T=fw * T, P_h=P, sigma_P_h=sig_P,
            dP_halves_h=dP_half, dP_halves_over_sigma=dP_half / sig_P if sig_P else np.nan,
            lcdb_P=lP, lcdb_match=r["lcdb_match"],
            dP_lcdb_over_sigma=abs(P - lP) / sig_P if (np.isfinite(lP) and sig_P) else np.nan,
        ))
    d = pd.DataFrame(rows)
    d.to_csv(OUT, index=False)
    print(f"{len(d)} rows -> {OUT}")
    print("refit peak vs json f_lc, max |df|*T:", float((abs(d.f_peak_refit - d.f_lc) * d.arc_d).max()))
    print("FWHM not found:", int(d.fwhm_f.isna().sum()))
    print("FWHM*T  median / range:", d.fwhm_x_T.median(), d.fwhm_x_T.min(), d.fwhm_x_T.max())
    fu = d[d.firm & ~d.known]
    print(f"\n--- firm & unknown ({len(fu)}) ---")
    print(fu[["num", "name", "P_h", "sigma_P_h", "dP_halves_h", "dP_halves_over_sigma"]].to_string(index=False))
    print("dP_halves/sigma > 1:", int((fu.dP_halves_over_sigma > 1).sum()))
    for lab, sub in [("held-out firm", d[d.firm & d.heldout]), ("all firm & LCDB 'same'", d[d.firm & (d.lcdb_match == "same")])]:
        print(f"\n--- {lab} ({len(sub)}) ---")
        print(sub[["num", "P_h", "sigma_P_h", "lcdb_P", "lcdb_match", "dP_lcdb_over_sigma"]].to_string(index=False))


if __name__ == "__main__":
    main()
