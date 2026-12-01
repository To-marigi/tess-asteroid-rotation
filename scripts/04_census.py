"""手順4: 母集団の全件を解析して台帳を作る。
使い方:
  python scripts/04_census.py data/pop_s44_c1_d4_v17.csv 44                # 全件
  python scripts/04_census.py data/pop_s44_c1_d4_v17.csv 44 --only-lcdb-u3  # 練習台: LCDB U=3 の天体だけ
  オプション: --workers 2 --plot --limit N
出力（母集団ファイル名から）:
  results/<pop>_census.csv        1 天体 1 行（status, quality, 周期, LCDB との比較）
  results/<pop>_census_cache.jsonl 天体ごとの結果（途中で止めても再開できる）
  results/<pop>_census.meta.json  件数・条件
LCDB との比較（lcdb_match。2026-11-30 に 3% → 1% に変更、再現と数えるのは same だけ）:
  same      |P/P_LCDB − 1| < 1%
  half      自前の P が LCDB の半分（一山で数えた）
  double    自前の P が LCDB の 2 倍
  other     それ以外
  （LCDB に周期がない天体は空）
"""
import sys, json, argparse, datetime, warnings, traceback
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor, as_completed
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lib_ast as L

ROOT = L.ROOT


def _run(num, sector, plot, outdir):
    warnings.filterwarnings("ignore")
    import importlib.util
    spec = importlib.util.spec_from_file_location("one", str(Path(__file__).resolve().parent / "02_one.py"))
    one = importlib.util.module_from_spec(spec); spec.loader.exec_module(one)
    try:
        return one.analyze(num, sector, plot=plot, outdir=outdir)
    except Exception as e:
        return dict(number=int(num), sector=int(sector), status="error", note=repr(e)[:300],
                    tb=traceback.format_exc()[-600:])


def lcdb_compare(P, Pl):
    if not (np.isfinite(P) and np.isfinite(Pl)) or Pl <= 0:
        return None
    for lab, fac in [("same", 1), ("half", 0.5), ("double", 2)]:
        if abs(P / (Pl * fac) - 1) < 0.01:
            return lab
    return "other"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pop"); ap.add_argument("sector", type=int)
    ap.add_argument("--workers", type=int, default=2); ap.add_argument("--plot", action="store_true")
    ap.add_argument("--only-lcdb-u3", action="store_true"); ap.add_argument("--limit", type=int)
    ap.add_argument("--heldout-exclude", nargs="+", help="除外する番号の CSV（num 列、複数可）。どれにも無い LCDB U=3 を検証組として再現率を数える")
    ap.add_argument("--heldout-prereg", help="事前に数えた検証組（num 列）。与えると heldout はこの顔ぶれに固定し、"
                    "規則には当たるがこの顔ぶれに無い天体を heldout_missed とする（2026-12-01、LCDB の読み漏れの訂正用）")
    a = ap.parse_args()
    pop = pd.read_csv(a.pop)
    lc = pd.read_csv(ROOT / "data/lcdb_summary.csv", low_memory=False)
    lc = lc[lc["NUMBER"].notna()].drop_duplicates("NUMBER").set_index("NUMBER")
    pop["lcdb_P"] = pop["num"].map(lc["PERIOD"]); pop["lcdb_U"] = pop["num"].map(lc["U"])
    pop["lcdb_Unum"] = pop["num"].map(lc["U_num"]); pop["lcdb_amax"] = pop["num"].map(lc["AMAX"])
    stem = Path(a.pop).stem + ("_practice" if a.only_lcdb_u3 else "")
    todo = pop.copy()
    if a.only_lcdb_u3:
        todo = todo[todo["lcdb_Unum"] == 3]
    if a.limit:
        todo = todo.head(a.limit)
    outdir = ROOT / "results/one"
    cache = ROOT / f"results/{stem}_census_cache.jsonl"
    done = {}
    if cache.exists():
        for l in cache.read_text(encoding="utf-8").splitlines():
            j = json.loads(l); done[j["number"]] = j
    rest = [int(n) for n in todo["num"] if int(n) not in done]
    print(f"対象 {len(todo)}、済み {len(todo) - len(rest)}、残り {len(rest)}", flush=True)
    with cache.open("a", encoding="utf-8") as fh, ProcessPoolExecutor(a.workers) as ex:
        futs = {ex.submit(_run, n, a.sector, a.plot, str(outdir)): n for n in rest}
        for k, f in enumerate(as_completed(futs)):
            r = f.result(); done[r["number"]] = r
            fh.write(json.dumps(r, ensure_ascii=False, default=float) + "\n"); fh.flush()
            print(f"  [{k + 1}/{len(rest)}] {r['number']} {r.get('status')} q={r.get('quality')} "
                  f"P={r.get('P_double_h', float('nan')):.4f} snr={r.get('snr', float('nan')):.1f}", flush=True)
    rows = []
    for _, p in todo.iterrows():
        r = done.get(int(p["num"]), {})
        row = dict(p)
        for k in ["status", "quality", "P_double_h", "P_single_h", "f_lc", "snr", "amp_pp", "p_odd", "halves_agree",
                  "ctrl_ratio", "pixel_alias", "period_limited", "arc_days", "n_used", "cadence_min", "V_pred_med",
                  "mag_err_med", "flux_med", "cams", "ccds", "note", "ratio_2f", "ratio_halff", "ambig_half",
                  "ambig_double", "p_odd"]:
            row[k] = r.get(k)
        row["lcdb_match"] = lcdb_compare(row["P_double_h"] if row["P_double_h"] is not None else np.nan,
                                         row["lcdb_P"]) if row.get("status") == "ok" else None
        rows.append(row)
    C = pd.DataFrame(rows)
    edr2 = set(pd.read_csv(ROOT / "data/tssys_edr2_table2.csv")["number"].astype(int))
    C["in_tssys_edr2"] = C["num"].astype(int).isin(edr2)
    C["lcdb_known"] = C["lcdb_P"].notna() & (C["lcdb_Unum"] >= 2)
    C["known"] = C["lcdb_known"] | C["in_tssys_edr2"]
    C["firm"] = (C["quality"] == "A") & (C["ambig_half"] == False) & (C["ambig_double"] == False)
    # v3 候補（検証のみ）: 奇数次の調和に根拠がない（p_odd > 0.01）ものを曖昧とする
    C["ambig_odd"] = pd.to_numeric(C["p_odd"], errors="coerce") > 0.01
    C["firm_v3"] = C["firm"] & ~C["ambig_odd"]
    if a.heldout_exclude:
        prac = set()
        for f_ in a.heldout_exclude:
            prac |= set(pd.read_csv(f_)["num"].astype(int))
        C["heldout"] = (C["lcdb_Unum"] == 3) & ~C["num"].astype(int).isin(prac)
    else:
        C["heldout"] = False
    C["heldout_missed"] = False
    if a.heldout_prereg:
        pre = set(pd.read_csv(a.heldout_prereg)["num"].astype(int))
        rule = C["heldout"].copy()
        C["heldout"] = rule & C["num"].astype(int).isin(pre)
        C["heldout_missed"] = rule & ~C["num"].astype(int).isin(pre)
    out = ROOT / f"results/{stem}_census.csv"
    C.to_csv(out, index=False)
    ok = C["status"] == "ok"
    breakdown = dict(
        n_enumerated=len(C),
        n_tesscut_confirmed=int(C["tesscut_confirmed"].sum()) if "tesscut_confirmed" in C else None,
        n_no_cutout=int((C["status"] == "no_cutout").sum()), n_too_few_points=int((C["status"] == "too_few_points").sum()),
        n_error=int((C["status"] == "error").sum()), n_analyzed=int(ok.sum()),
        n_by_quality=C.loc[ok, "quality"].value_counts().to_dict(),
        n_firm=int(C["firm"].sum()), n_firm_unknown=int((C["firm"] & ~C["known"]).sum()),
        n_firm_v3=int(C["firm_v3"].sum()), n_firm_v3_unknown=int((C["firm_v3"] & ~C["known"]).sum()),
        n_AB_unknown=int((C["quality"].isin(["A", "B"]) & ~C["known"]).sum()),
        n_known=int(C["known"].sum()))
    H = C[C["heldout"] & ok]
    heldout = None
    if a.heldout_exclude:
        heldout = dict(n_heldout_enumerated=int(C["heldout"].sum()), n_heldout_analyzed=len(H),
                       reproduced_same_1pct=int((H["lcdb_match"] == "same").sum()),
                       harmonic=int(H["lcdb_match"].isin(["half", "double"]).sum()),
                       other=int((H["lcdb_match"] == "other").sum()),
                       by_quality={q: dict(n=int((H["quality"] == q).sum()),
                                           same=int(((H["quality"] == q) & (H["lcdb_match"] == "same")).sum()))
                                   for q in ["A", "B", "C", "N"]},
                       firm=dict(n=int(H["firm"].sum()), same=int((H["firm"] & (H["lcdb_match"] == "same")).sum())),
                       firm_v3=dict(n=int(H["firm_v3"].sum()), same=int((H["firm_v3"] & (H["lcdb_match"] == "same")).sum())),
                       removed_by_odd=dict(n=int((H["firm"] & H["ambig_odd"]).sum()),
                                           same=int((H["firm"] & H["ambig_odd"] & (H["lcdb_match"] == "same")).sum()),
                                           not_same=int((H["firm"] & H["ambig_odd"] & (H["lcdb_match"] != "same")).sum())))
        M = C[C["heldout_missed"] & ok]
        heldout["missed_by_lcdb_parse"] = dict(n_enumerated=int(C["heldout_missed"].sum()), n_analyzed=len(M),
                                               nums=[int(x) for x in C.loc[C["heldout_missed"], "num"]],
                                               reproduced_same_1pct=int((M["lcdb_match"] == "same").sum()),
                                               firm=dict(n=int(M["firm"].sum()), same=int((M["firm"] & (M["lcdb_match"] == "same")).sum())))
    meta = dict(pop=a.pop, sector=a.sector, breakdown=breakdown, heldout=heldout, n=len(C), status=C["status"].value_counts(dropna=False).to_dict(),
                quality=C["quality"].value_counts(dropna=False).to_dict(),
                lcdb_match_by_quality=C.groupby(["quality", "lcdb_match"]).size().reset_index().values.tolist(),
                created=datetime.datetime.now().isoformat(timespec="seconds"))
    out.with_suffix(".meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(json.dumps(meta, ensure_ascii=False, indent=1, default=str))


if __name__ == "__main__":
    main()
