"""提出用の 28 天体の表（英語の列名、桁を丸める）を作る。

入力: results/s44_c1_d4_firm_unmeasured.csv（04_census.py の出力。中身は変えない）
出力: submission/table_s44_c1_d4_firm_unmeasured.csv

周期の誤差は results/period_err_s44.csv（06_period_err.py、ピリオドグラムの山の半値半幅）から入れる。
"""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "results" / "s44_c1_d4_firm_unmeasured.csv"
ERR = ROOT / "results" / "period_err_s44.csv"
OUT = ROOT / "submission" / "table_s44_c1_d4_firm_unmeasured.csv"

NOTE_EN = {
    1907: "LCDB lists P=44.0 h with U=1+ (below the U>=2 used for 'known'); ratio 0.968",
    3158: "LCDB lists P=8.0 h with no U; ratio 1.290 (not a simple harmonic)",
    # 2026-12-01 目視確認の後に追記（decisions.md「提出 28 件の目視確認と 4597 の点検」）
    4597: "lowest amplitude-to-noise ratio of the 28 (amp/point error = 2.1) and weakest by eye; both halves show the same double-peaked shape (r=0.90); "
          "second half has an unexplained peak at 2.9 c/d (0.85x the main peak)",
}
FEW_ROT = "fewer than 4 rotations in the arc; possible alias with the mid-sector gap"


def main():
    d = pd.read_csv(SRC, encoding="utf-8-sig")
    e = pd.read_csv(ERR).set_index("num")
    d["sigma_P_h"] = d["num"].map(e["sigma_P_h"])
    d["dP_halves_over_sigma"] = d["num"].map(e["dP_halves_over_sigma"])
    assert d["sigma_P_h"].notna().all()
    t = pd.DataFrame({
        "number": d["num"],
        "name": d["name"],
        "class": d["cls"],
        "V_min_pred": d["V_min"].round(1),
        # 周期の桁は誤差の有効数字 2 桁に合わせる
        "P_h": [f"{p:.{max(0, 1 - int(np.floor(np.log10(s))))}f}" for p, s in zip(d["P_double_h"], d["sigma_P_h"])],
        "P_err_h": d["sigma_P_h"].map(lambda x: float(f"{x:.2g}")),   # 有効数字 2 桁
        "amp_pp_mag": d["amp_pp"].round(2),
        "SNR": d["snr"].round(0).astype(int),
        "ctrl_ratio": d["ctrl_ratio"].round(3),
        "arc_d": d["arc_days"].round(1),
        "n_rot": d["n_rotations_in_arc"].round(1),
        "sector": 44, "camera": 1, "ccd": 4,
    })
    notes = []
    for _, r in d.iterrows():
        n = [NOTE_EN[r["num"]]] if r["num"] in NOTE_EN else []
        if r["n_rotations_in_arc"] < 4:
            n.append(FEW_ROT)
        if r["dP_halves_over_sigma"] > 1:
            n.append(f"periods from the two halves differ by {r['dP_halves_over_sigma']:.1f} sigma")
        notes.append("; ".join(n))
    t["note"] = notes
    t = t.sort_values("number")
    OUT.parent.mkdir(exist_ok=True)
    t.to_csv(OUT, index=False)
    print(f"{len(t)} rows -> {OUT}")


if __name__ == "__main__":
    main()
