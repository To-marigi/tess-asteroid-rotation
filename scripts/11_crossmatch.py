"""LCDB・TSSYS-EDR2 の外にある周期カタログと、確かな周期で未測定の天体を照合する（2026-12-01 追加）。

**結果を見た後の作業**（照合先は 2026-12-01 に VizieR の検索で選んだ。notes/decisions.md 参照）。
- VizieR（CfA ミラー）から下の TABLES を丸ごと取り、data/external/vizier/ に置く（2 回目からはそれを使う）。
- SsODNet ssoCard（IMCCE）の spins に周期があるものも見る（DAMIT などの形状モデルを集めたもの）。data/external/ssocard/。
  - Carry+2024 の A-M 解に付いた周期は、Carry+2024 の VizieR 表には周期の列が無く、出どころを辿れていない。別の区分にする。
- DAMIT（https://astro.troja.mff.cuni.cz/projects/damit/）：天体の一覧表（exports/table/asteroids）で DAMIT の ID を引き、
  天体ごとのモデル一覧と各モデルのページから周期・作成日・文献を取る。data/external/damit/。
  - 2026-10 に文献なしで加わったモデルが多い（未出版の可能性）。文献の有無を damit_refs 列に残す。
- Ďurech & Hanuš 2026（arXiv:2610.06082、Zenodo 10.5281/zenodo.22812438）の spin_results と spin_results_partial。
  2026-10 に DAMIT へ文献なしで入ったモデルはこの論文のもの（論文の Data availability に「新しいモデルはすべて DAMIT と Zenodo」）。
  部分解（極が決まらないもの）は DAMIT に入っておらず、Zenodo の表にしか無い。data/external/durech_hanus2026/。
- 一致は |P_ours/P_ext − 1| < 1%（04_census.py の LCDB との比較と同じ幅）。

入力: results/s44_cam1_firm_unmeasured.csv（05_merge.py）
出力: results/crossmatch_ext.csv（天体 × 出典の 1 行）、results/crossmatch_ext_summary.csv（天体ごとの区分）
引数（2026-12-06 追加。照合の中身は変えない）:
  python scripts/11_crossmatch.py                       # 上のカメラ 1 の入出力（公開 v1.0 の根拠）
  python scripts/11_crossmatch.py --src results/s44_cam2_firm_unmeasured.csv --out results/crossmatch_ext_cam2.csv
    → results/crossmatch_ext_cam2.csv と results/crossmatch_ext_cam2_summary.csv
区分:
  unmeasured       どの出典にも周期が無い
  ext_agree        出典に周期があり、どれかが 1% 以内で一致し、食い違う出典が無い
  ext_discordant   1% 以内で一致しない出典がある（一致する出典があっても、ここに入れる）
  ext_unknown_src  出典の分からない周期（Carry+2024 の A-M 解）だけがある
"""
import json, re, sys, time, argparse, urllib.parse, urllib.request
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "results" / "s44_cam1_firm_unmeasured.csv"
VZ = ROOT / "data" / "external" / "vizier"
SC = ROOT / "data" / "external" / "ssocard"
DM = ROOT / "data" / "external" / "damit"
DAMIT = "https://astro.troja.mff.cuni.cz/projects/damit/"
OUT = ROOT / "results" / "crossmatch_ext.csv"
OUTS = ROOT / "results" / "crossmatch_ext_summary.csv"
MIRROR = "https://vizier.cfa.harvard.edu/viz-bin/asu-tsv?"

# 表、番号の列、周期の列（時間）、短い出典名
TABLES = [
    ("J/A+A/693/A66/tess", "MPC", "Per", "Vavilov+2025 (TESS)"),
    ("J/AJ/166/152/final", "Object", "Prot", "McNeill+2023 (TESS)"),
    ("J/AJ/166/152/gt200pts", "Object", "Prot", "McNeill+2023 (TESS)"),
    ("J/AJ/168/181/table5", "MPC", "Prot", "Gowanlock+2024 (TESS)"),
    ("J/A+A/675/A24/table3", "Number", "P", "Durech&Hanus2023 (Gaia DR3)"),
    ("J/A+A/687/A277/tablea1", "Name", "Prot", "Cellino+2024 (Gaia DR3)"),
    ("J/A+A/707/A131/tableb1", "Number", "Prot", "MacLennan+2026 (Gaia DR3, ellipsoid)"),
    ("J/A+A/707/A131/tableb2", "Number", "Prot", "MacLennan+2026 (Gaia DR3, convex)"),
    ("J/A+A/649/A98/table4", "Asteroid", "Period", "Martikainen+2021 (Gaia DR2)"),
    ("J/A+A/643/A59/tablea1", "Number", "P", "Durech+2020 (ATLAS)"),
    ("J/A+A/643/A59/tablea2", "Number", "P", "Durech+2020 (ATLAS)"),
    ("J/A+A/643/A59/tablea3", "Number", "P", "Durech+2020 (ATLAS, partial)"),
    ("J/A+A/643/A59/tablea4", "Number", "P", "Durech+2020 (ATLAS, partial)"),
    ("J/A+A/620/A91/tablea1", "No", "P", "Durech+2018 (models)"),
    ("J/A+A/654/A48/tablea2", "Number", "P", "Hanus+2021 (ASAS-SN)"),
    ("J/A+A/654/A48/tablea4", "Number", "Period", "Hanus+2021 (ASAS-SN)"),
    ("J/A+A/703/A302/kepler", "Number", "Per", "Sergeyev+2025 (K2)"),
    ("J/ApJS/255/4/table2", "ID", "Per", "Podlewska-Gaca+2021 (K2)"),
    ("J/ApJS/255/4/table3", "ID", "Per", "Podlewska-Gaca+2021 (K2)"),
    ("J/A+A/710/A27/tablea2", "Name", "P1h", "Irureta-Goyena+2026 (Euclid)"),
    ("J/AJ/150/75/table4", "Ast", "Per1", "Waszczak+2015 (PTF)"),
    ("J/ApJS/219/27/table2", "ID", "Per", "Chang+2015 (iPTF)"),
    ("J/ApJS/227/20/table2", "ID", "Per", "Chang+2016 (iPTF)"),
    ("J/ApJS/241/6/table3", "ID", "Per", "Chang+2019 (PS1)"),
    ("J/AJ/159/25/table4", "ID", "Per", "Lo+2020 (PS1)"),
    ("J/AJ/160/73/asteroids", "Planet", "Per", "Yeh+2020 (CNEOST)"),
    ("J/A+A/610/A7/table2", "Name", "Per", "Marciniak+2018"),
    ("J/A+A/679/A60/table1", "Asteroid", "P", "Marciniak+2023"),
]


def fetch(tab):
    f = VZ / (tab.replace("/", "_").replace("+", "") + ".tsv")
    if not f.exists():
        VZ.mkdir(parents=True, exist_ok=True)
        u = MIRROR + urllib.parse.urlencode({"-source": tab, "-out.max": "unlimited", "-out.all": "", "-out.form": "tsv"})
        f.write_bytes(urllib.request.urlopen(u, timeout=600).read())
    L = [l for l in f.read_text(encoding="utf-8", errors="replace").splitlines() if l and not l.startswith("#")]
    hdr = L[0].split("\t")
    return pd.DataFrame([r.split("\t") for r in L[3:]], columns=hdr)


def get(url, f):
    if not f.exists():
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(urllib.request.urlopen(url, timeout=120).read())
        time.sleep(0.5)
    return f.read_text(encoding="utf-8", errors="replace")


def text(h):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]*>", " ", h))


def damit(nums):
    get(DAMIT + "exports/table/asteroids", DM / "asteroids.csv")
    A = pd.read_csv(DM / "asteroids.csv", encoding="utf-8-sig")
    A = A[A["number"].isin(nums)]
    out = []
    for _, a in A.iterrows():
        rel = get(DAMIT + f"asteroid_models/related?showAsteroidColumn=0&showStoredFileColumn=1&asteroidId={a['id']}",
                  DM / "related" / f"{a['id']}.html")
        for mid in sorted(set(re.findall(r"asteroid_models/view/(\d+)", rel))):
            t = text(get(DAMIT + f"asteroid_models/view/{mid}", DM / "models" / f"{mid}.html"))
            P = float(re.search(r"P&thinsp; ([\d.]+)", t).group(1))
            created = re.search(r"Created (\S+)", t).group(1)
            t = t.split(" Details ", 1)[-1]          # 先頭のメニューにも "References" があるので、詳細欄から後だけ見る
            ref = re.search(r" References (.*?) (Light curves|Model fit|©)", t)
            ref = ref.group(1).strip() if ref else ""
            out.append(dict(num=int(a["number"]), source=f"DAMIT model {mid}", table="damit", P_ext_h=P,
                            method=f"created {created}", damit_refs=ref))
    return out


def key(v):
    return re.sub(r"[^0-9a-z]", "", str(v).lower())


def durech_hanus2026(nums):
    base = "https://zenodo.org/api/records/22812438/files/{}/content"
    out = []
    for f, lab in [("spin_results", "Durech&Hanus2026 (full)"), ("spin_results_partial", "Durech&Hanus2026 (partial)")]:
        t = get(base.format(f), ROOT / "data" / "external" / "durech_hanus2026" / f"{f}.txt")
        for l in t.splitlines()[1:]:
            w = l.split()
            # 1 行目が天体、続く行は同じ天体の別の極（番号の欄が空白）
            if l[:6].strip() and w[0].isdigit() and int(w[0]) in nums:
                out.append(dict(num=int(w[0]), source=lab, table="zenodo:22812438", P_ext_h=float(w[1]), method="convex inversion"))
    return out


def num_of(v):
    m = re.match(r"^\s*\(?(\d+)\)?(\s|$)", str(v))
    return int(m.group(1)) if m else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=str(SRC)); ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args()
    out = Path(a.out)
    outs = OUTS if out == OUT else out.with_name(out.stem + "_summary.csv")
    U = pd.read_csv(a.src, encoding="utf-8-sig")
    nums = set(U["num"].astype(int))
    by_name = {key(nm): int(n) for n, nm in zip(U["num"], U["name"])}
    rows = []
    for tab, ncol, pcol, label in TABLES:
        d = fetch(tab)
        n_parsed = 0
        for _, r in d.iterrows():
            n = num_of(r[ncol])
            n_parsed += n is not None
            if n not in nums:   # 名前・仮符号の列でも引く（番号が無い表や、名前だけの表のため）
                for c in ("Name", "Object", "Planet", "Asteroid", "SSOname"):
                    if c in d.columns and key(r[c]) in by_name:
                        n = by_name[key(r[c])]; break
            if n in nums:
                try:
                    P = abs(float(r[pcol]))    # Cellino+2024 は負の値で逆行を表す
                except ValueError:
                    continue
                rows.append(dict(num=n, source=label, table=tab, P_ext_h=P, method=""))
        print(f"{tab:28s} {len(d):6d} 行、番号を読めた行 {n_parsed}")   # 番号の列を正しく読めているかの確認
    SC.mkdir(parents=True, exist_ok=True)
    for n in sorted(nums):
        f = SC / f"{n}.json"
        if not f.exists():
            f.write_bytes(urllib.request.urlopen(f"https://ssp.imcce.fr/webservices/ssodnet/api/ssocard.php?q={n}", timeout=60).read())
            time.sleep(0.5)
        c = json.loads(f.read_text(encoding="utf-8"))
        assert c.get("number") == n, (n, c.get("number"))
        seen = set()
        for s in c["parameters"]["physical"].get("spins") or []:
            p = s.get("period") or {}
            pv = p.get("value") if isinstance(p, dict) else p
            bib = (s.get("bibref") or [{}])[0].get("shortbib")
            if pv and (bib, round(pv, 5)) not in seen:
                seen.add((bib, round(pv, 5)))
                rows.append(dict(num=n, source=f"{bib} (SsODNet)", table="ssocard", P_ext_h=float(pv), method=s.get("technique")))
    rows += damit(nums)
    rows += durech_hanus2026(nums)
    X = pd.DataFrame(rows)
    P = U.set_index("num")["P_double_h"]
    X["P_h"] = X["num"].map(P)
    X["ratio"] = X["P_h"] / X["P_ext_h"]
    X["agree_1pct"] = (X["ratio"] - 1).abs() < 0.01
    X["unknown_src"] = X["source"].str.startswith("Carry+2024")
    X = X.sort_values(["num", "source"])
    X.to_csv(out, index=False)
    S = []
    for n in sorted(nums):
        x = X[X["num"] == n]
        k = x[~x["unknown_src"]]
        if len(x) == 0:
            cat = "unmeasured"
        elif len(k) == 0:
            cat = "ext_unknown_src"
        elif (~k["agree_1pct"]).any():
            cat = "ext_discordant"
        else:
            cat = "ext_agree"
        S.append(dict(num=n, category=cat, n_sources=len(k),
                      sources="; ".join(f"{r.source} {r.P_ext_h:.5g} h ({r.ratio:.3f})" for r in x.itertuples())))
    S = pd.DataFrame(S)
    S.to_csv(outs, index=False)
    print(S["category"].value_counts().to_string())
    print(S[S["category"] != "unmeasured"].to_string(index=False))


if __name__ == "__main__":
    main()
