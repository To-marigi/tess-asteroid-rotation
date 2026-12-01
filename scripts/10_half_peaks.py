"""前半・後半それぞれの振幅スペクトルで、f_lc（とその 1/2・2 倍）から離れた最大の山が、f_lc の山の何倍かを出す。

2026-12-01 追加。**結果を見た後の点検で、格付けは変えない**（notes/decisions.md 参照）。
4597 の前後半点検（09_check_halves.py）で後半にだけ別の山が見えたので、同じことを提出する全天体で数えておく。
- f_lc から 3/T（T は半分の長さ）以内、f_lc/2 と 2f_lc の周り 3/T 以内は除く。
- 比が 0.8 以上の天体には、07_submission_table.py が表の備考に書く（4597 は 09 での点検に基づく個別の注記があるので除く）。

入力: results/s44_cam1_firm_unmeasured.csv（LCDB・EDR2 に無い確かな周期。2026-12-01 の LCDB 訂正後は 47 件）、results/one/<num>_s0044.json / _lc.csv
出力: results/checks/half_peaks.csv
"""
import sys, json
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import lib_ast as L  # noqa: E402

TAB = ROOT / "results" / "s44_cam1_firm_unmeasured.csv"
OUT = ROOT / "results" / "checks" / "half_peaks.csv"


def main():
    rows = []
    for n in pd.read_csv(TAB, encoding="utf-8-sig")["num"]:
        js = json.loads((ROOT / "results" / "one" / f"{n}_s0044.json").read_text(encoding="utf-8"))
        lc = pd.read_csv(ROOT / "results" / "one" / f"{n}_s0044_lc.csv")
        t, m = lc["t"].values, lc["m"].values
        y = L.detrend_poly(t, m, 2)
        f = js["f_lc"]
        half = np.median(t)
        worst = (0.0, np.nan, "")
        for lab, s in [("first", t < half), ("second", t >= half)]:
            T = np.ptp(t[s])
            fr = np.arange(0.5, 47.0, 1 / (10 * T))
            a = L.amp_spectrum(t[s], y[s], fr)
            k = int(np.argmin(np.abs(fr - f)))
            pk = a[max(0, k - 5):k + 6].max()
            far = (np.abs(fr - f) > 3 / T) & (np.abs(fr - f / 2) > 3 / T) & (np.abs(fr - 2 * f) > 3 / T)
            j = int(np.argmax(np.where(far, a, 0)))
            if a[j] / pk > worst[0]:
                worst = (float(a[j] / pk), float(fr[j]), lab)
        rows.append(dict(num=int(n), f_lc=f, other_peak_ratio=worst[0], other_peak_f=worst[1], half=worst[2]))
    d = pd.DataFrame(rows)
    OUT.parent.mkdir(exist_ok=True)
    d.to_csv(OUT, index=False)
    print(d.sort_values("other_peak_ratio", ascending=False).head(10).to_string(index=False))
    print(f"ratio >= 0.8: {(d.other_peak_ratio >= 0.8).sum()} / {len(d)} -> {OUT}")


if __name__ == "__main__":
    main()
