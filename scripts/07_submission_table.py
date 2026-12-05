"""提出用の表（英語の列名、桁を丸める）を作る。2026-12-01 にカメラ 1 全体（59 天体）へ広げた。

入力: results/s44_cam1_firm_unmeasured.csv（05_merge.py の出力。中身は変えない）
      results/crossmatch_ext_summary.csv（11_crossmatch.py。LCDB・EDR2 以外のカタログとの照合）
出力: submission/table_s44_cam1_firm_unmeasured.csv（照合したどのカタログにも周期が無いもの）
      submission/table_s44_cam1_firm_other_catalogs.csv（LCDB・EDR2 には無いが、ほかのカタログに周期があるもの）
2026-12-01：「未測定」を、照合したどのカタログにも周期が無いものに狭めた（ユーザーの判断。decisions.md 参照）。

周期の誤差は results/period_err_s44.csv（06_period_err.py、ピリオドグラムの山の半値半幅）から入れる。
"""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "results" / "s44_cam1_firm_unmeasured.csv"
ERR = ROOT / "results" / "period_err_s44.csv"
HALF = ROOT / "results" / "checks" / "half_peaks.csv"   # 10_half_peaks.py（表を一度作った後に走らせる）
OUT = ROOT / "submission" / "table_s44_cam1_firm_unmeasured.csv"
OUT2 = ROOT / "submission" / "table_s44_cam1_firm_other_catalogs.csv"
EXT = ROOT / "results" / "crossmatch_ext_summary.csv"
EXT_EN = {"ext_agree": "agrees with all periods in other catalogues",
          "ext_discordant": "at least one period in another catalogue differs by more than 1%",
          "ext_unknown_src": "a period is listed in SsODNet (Carry+2024 spin solution) whose origin could not be traced"}

NOTE_EN = {
    # 2026-12-01 目視確認の後に追記（decisions.md「提出 28 件の目視確認と 4597 の点検」）
    4597: "lowest amplitude-to-noise ratio of the 47 firm periods absent from LCDB (amp/point error = 2.1) and weakest by eye; both halves show the same double-peaked shape (r=0.90); "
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
        # 有効数字 2 桁を文字列で保つ（0.010 が 0.01 にならないように。2026-12-03 修正）
        "P_err_h": d["sigma_P_h"].map(lambda x: f"{x:#.2g}".rstrip(".")),
        "amp_pp_mag": d["amp_pp"].round(2),
        "SNR": d["snr"].round(0).astype(int),
        "ctrl_ratio": d["ctrl_ratio"].round(3),
        "arc_d": d["arc_days"].round(1),
        "n_rot": d["n_rotations_in_arc"].round(1),
        "sector": 44, "camera": 1,
        # 母集団に入った CCD（"1-1;1-4" → "1;4"）
        "ccd": d["in_ccds"].map(lambda x: ";".join(c.split("-")[1] for c in str(x).split(";"))),
    })
    notes = []
    for _, r in d.iterrows():
        n = []
        if pd.notna(r["lcdb_P"]):   # LCDB にあるが U<2（「既知」の条件に届かない）
            u = r["lcdb_U"] if pd.notna(r["lcdb_U"]) else "none"
            n.append(f"LCDB lists P={r['lcdb_P']:g} h with U={u} (below the U>=2 used for 'known'); ratio {r['P_double_h'] / r['lcdb_P']:.3f}")
        if r["num"] in NOTE_EN:
            n.append(NOTE_EN[r["num"]])
        # 事前に定義した ambig_odd（v3 案の旗、p_odd > 0.01）。v3 は不採用なので格付けには使わず、注記だけ付ける
        if r["p_odd"] > 0.01:
            n.append(f"the two maxima of the double-peaked fold are not significantly different (p_odd={r['p_odd']:.3g}); P/2 cannot be excluded")
        if r["n_rotations_in_arc"] < 4:
            n.append(FEW_ROT)
        if r["dP_halves_over_sigma"] > 1:
            n.append(f"periods from the two halves differ by {r['dP_halves_over_sigma']:.1f} sigma")
        notes.append("; ".join(n))
    t["note"] = notes
    # 前後半の片方だけに出る別の山（10_half_peaks.py。結果を見た後の点検で、格付けは変えない）
    if HALF.exists():
        h = pd.read_csv(HALF).set_index("num")
        for i, r in t.iterrows():
            n = r["number"]
            if n in h.index and n not in NOTE_EN and h.at[n, "other_peak_ratio"] >= 0.8:
                x = (f"in the {h.at[n, 'half']} half of the data alone, an unrelated peak at {h.at[n, 'other_peak_f']:.2f} c/d "
                     f"reaches {h.at[n, 'other_peak_ratio']:.2f}x the main peak")
                t.at[i, "note"] = "; ".join([v for v in (r["note"], x) if v])
    t = t.sort_values("number")
    x = pd.read_csv(EXT).set_index("num")
    assert set(x.index) == set(t["number"])
    t["ext_category"] = t["number"].map(x["category"])
    t["ext_periods"] = t["number"].map(x["sources"]).fillna("")
    OUT.parent.mkdir(exist_ok=True)
    u = t[t["ext_category"] == "unmeasured"].drop(columns=["ext_category", "ext_periods"])
    u.to_csv(OUT, index=False)
    o = t[t["ext_category"] != "unmeasured"].copy()
    o["ext_category"] = o["ext_category"].map(EXT_EN)
    o.to_csv(OUT2, index=False)
    print(f"{len(u)} rows -> {OUT}")
    print(f"{len(o)} rows -> {OUT2}")


if __name__ == "__main__":
    main()
