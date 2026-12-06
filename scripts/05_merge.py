"""手順5: 複数の CCD の母集団・台帳を統合する（小惑星は CCD をまたぐので番号で重複を除く）。
使い方:
  python scripts/05_merge.py pop  data/pop_s44_c1_d1_v17.csv data/pop_s44_c1_d2_v17.csv data/pop_s44_c1_d3_v17.csv \
         --out data/pop_s44_c1_d123_v17.csv
      → 和集合の母集団（in_ccds 列にどの CCD の母集団に入ったか）。04_census.py にそのまま渡せる。
      --exclude-pops <csv...> を付けると、そこに入っている番号を除く（S44 カメラ 2〜4 の帰属規則、2026-12-06：
      1 天体は最初に列挙されたカメラで 1 回だけ数える）。除いた番号は .meta.json の excluded に残す。
  python scripts/05_merge.py ledger results/pop_s44_c1_d4_v17_census.csv results/pop_s44_c1_d123_v17_census.csv \
         --pops data/pop_s44_c1_d1_v17.csv data/pop_s44_c1_d2_v17.csv data/pop_s44_c1_d3_v17.csv data/pop_s44_c1_d4_v17.csv \
         --out results/s44_cam1_ledger.csv
      → カメラ全体の台帳（1 天体 1 行）と、確かな周期で既知でない天体の一覧 results/s44_cam1_firm_unmeasured.csv。
  解析はセクター単位の同じ切り出しなので、同じ番号の結果は CCD が違っても同じ（後に渡した台帳の行を使う）。
"""
import sys, json, argparse, datetime, re
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def ccd_of(path):
    m = re.search(r"_c(\d)_d(\d)_", Path(path).name)
    return f"{m.group(1)}-{m.group(2)}" if m else Path(path).stem


def merge_pop(files, out, exclude_pops=()):
    parts = []
    for f in files:
        d = pd.read_csv(f); d["in_ccds"] = ccd_of(f); parts.append(d)
    A = pd.concat(parts, ignore_index=True)
    g = A.groupby("num")
    U = A.sort_values("V_min").drop_duplicates("num").set_index("num")
    U["in_ccds"] = g["in_ccds"].apply(lambda s: ";".join(sorted(set(s))))
    U["V_min"] = g["V_min"].min()
    if "tesscut_confirmed" in A:
        U["tesscut_confirmed"] = g["tesscut_confirmed"].any()
    U = U.reset_index().sort_values("V_min")
    excl = set()
    for f in exclude_pops:
        excl |= set(pd.read_csv(f)["num"].astype(int))
    dropped = sorted(int(n) for n in U["num"] if int(n) in excl)
    n_before = len(U)
    U = U[~U["num"].astype(int).isin(excl)]
    U.to_csv(out, index=False)
    meta = dict(inputs=[str(f) for f in files], n_each={ccd_of(f): int(len(pd.read_csv(f))) for f in files},
                n_union_before_exclude=n_before, exclude_pops=[str(f) for f in exclude_pops], excluded=dropped,
                n_union=len(U), n_multi_ccd=int(U["in_ccds"].str.contains(";").sum()),
                created=datetime.datetime.now().isoformat(timespec="seconds"))
    Path(out).with_suffix(".meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(meta, ensure_ascii=False, indent=1))


def merge_ledger(censuses, pops, out):
    L = pd.concat([pd.read_csv(c) for c in censuses], ignore_index=True)
    # 検証組の列は台帳ごとに定義が違う（CCD 1〜3 では CCD 4 の母集団を除く）。どれかで検証組なら True にする
    held_any = L.groupby("num")["heldout"].apply(lambda s: s.astype(str).eq("True").any()) if "heldout" in L else None
    # 読み漏れで検証組から抜けていた天体（04 の --heldout-prereg、2026-12-01）も同じ扱い
    miss_any = L.groupby("num")["heldout_missed"].apply(lambda s: s.astype(str).eq("True").any()) if "heldout_missed" in L else None
    L = L.drop_duplicates("num", keep="last").set_index("num")
    if held_any is not None:
        L["heldout"] = held_any.reindex(L.index).fillna(False)
    if miss_any is not None:
        L["heldout_missed"] = miss_any.reindex(L.index).fillna(False)
    # TESScut が「このセクターを通っていない」と返したものは解析の失敗ではないので、独立の区分にする（ラベルの付け替えのみ）
    nc = (L["status"] == "error") & L["note"].astype(str).str.contains("does not cross requested sectors")
    L.loc[nc, "status"] = "tesscut_not_crossing"
    mem = {}
    for f in pops:
        for n in pd.read_csv(f)["num"]:
            mem.setdefault(int(n), set()).add(ccd_of(f))
    L["in_ccds"] = [";".join(sorted(mem.get(int(n), set()))) for n in L.index]
    L = L.reset_index().sort_values("V_min")
    L.to_csv(out, index=False, encoding="utf-8-sig")
    ok = L["status"] == "ok"
    U = L[L["firm"] & ~L["known"]].copy()
    U["n_rotations_in_arc"] = (U["arc_days"] * 24 / U["P_double_h"]).round(1)

    def note(r):
        n = []
        if pd.notna(r["lcdb_P"]):
            ratio = r["P_double_h"] / r["lcdb_P"]
            tag = ("1%以内で一致" if abs(ratio - 1) < 0.01 else "2倍" if abs(ratio / 2 - 1) < 0.01
                   else "半分" if abs(ratio * 2 - 1) < 0.01 else f"比 {ratio:.3f}（一致せず、2倍・半分でもない）")
            n.append(f"LCDB に U={r['lcdb_U'] if pd.notna(r['lcdb_U']) else 'なし'} の周期 {r['lcdb_P']} h: 自前との{tag}")
        if r["n_rotations_in_arc"] < 4:
            n.append("観測の弧に 4 回転未満（遅い自転。ギャップとのエイリアスに注意）")
        if r.get("ambig_odd") is True or r.get("ambig_odd") == "True":
            n.append("v3 候補の曖昧フラグ（奇数次の調和に根拠なし、p_odd>0.01）")
        return "; ".join(n)
    U["note"] = U.apply(note, axis=1)
    cols = ["num", "name", "cls", "in_ccds", "V_min", "P_double_h", "amp_pp", "snr", "ctrl_ratio", "p_odd", "arc_days",
            "n_rotations_in_arc", "lcdb_P", "lcdb_U", "note"]
    fu = Path(out).with_name(Path(out).stem.replace("_ledger", "") + "_firm_unmeasured.csv")
    U[cols].to_csv(fu, index=False, encoding="utf-8-sig")
    meta = dict(censuses=censuses, pops=pops, n_enumerated_union=len(L),
                n_tesscut_confirmed=int(L["tesscut_confirmed"].astype(str).eq("True").sum()),
                n_tesscut_not_crossing=int((L["status"] == "tesscut_not_crossing").sum()),
                n_no_cutout=int((L["status"] == "no_cutout").sum()), n_too_few=int((L["status"] == "too_few_points").sum()),
                n_error=int((L["status"] == "error").sum()), n_analyzed=int(ok.sum()),
                n_by_quality=L.loc[ok, "quality"].value_counts().to_dict(), n_firm=int(L["firm"].sum()),
                n_known=int(L["known"].sum()), n_firm_unknown=len(U),
                n_firm_v3_unknown=int((L["firm_v3"] & ~L["known"]).sum()) if "firm_v3" in L else None,
                firm_unmeasured_file=str(fu), created=datetime.datetime.now().isoformat(timespec="seconds"))
    Path(out).with_suffix(".meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(json.dumps(meta, ensure_ascii=False, indent=1, default=str))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["pop", "ledger"]); ap.add_argument("files", nargs="+")
    ap.add_argument("--pops", nargs="*", default=[]); ap.add_argument("--out", required=True)
    ap.add_argument("--exclude-pops", nargs="*", default=[], help="pop モードで、これらの母集団にいる番号を除く")
    a = ap.parse_args()
    if a.mode == "pop":
        merge_pop(a.files, a.out, a.exclude_pops)
    else:
        merge_ledger(a.files, a.pops, a.out)
