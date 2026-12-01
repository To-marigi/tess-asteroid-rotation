"""手順1: LCDB（Asteroid Lightcurve Database, Warner et al.）の要約表を CSV にする。
使い方:
  python scripts/01_lcdb.py
入力: data/lcdb/lc_summary_pub.txt（https://minplanobs.org/MPInfo/datazips/LCLIST_PUB_CURRENT.zip を展開したもの）
出力: data/lcdb_summary.csv と .meta.json
メモ:
  - 固定幅。列の位置はヘッダー行の列名の開始位置から決める（名前の間の空白で区切る）。
  - PERIOD は時間単位。U は品質（3=確実, 2=おおむね正しい, 1=怪しい, 0=誤り）。"+"/"-" 付きもある。
  - 2023-10-01 版が最新の公開版（2026-11 時点で minplanobs の CURRENT もこれ）。それ以降の文献は入っていない。
  - 2026-12-01 修正：番号の後ろ（名前の前）に旗の文字（"*" 601 行、"@" 4 行）が付く行がある。列の切り方では
    NUMBER 欄が "1929 *" になって数値にできず、番号が空になっていた（607 行。残り 2 行は番号 0 の彗星）。
    番号は行頭の数字から取り、旗は FLAG 列に分ける。ほかの列の値は変わらない。
"""
import json, datetime, re
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data/lcdb/lc_summary_pub.txt"
OUT = ROOT / "data/lcdb_summary.csv"


def main():
    lines = SRC.read_text(encoding="latin-1").splitlines()
    hi = next(i for i, l in enumerate(lines) if l.startswith("NUMBER"))
    header, dash = lines[hi], lines[hi + 1]
    # 列の開始位置: ヘッダーで空白の後に文字が始まる位置
    starts = [m.start() for m in re.finditer(r"\S+", header)]
    names = [m.group() for m in re.finditer(r"\S+", header)]
    # 同名の列（S, F など）に通し番号を付ける
    seen, cols = {}, []
    for n in names:
        k = seen.get(n, 0); seen[n] = k + 1
        cols.append(n if k == 0 else f"{n}_{k}")
    bounds = list(zip(starts, starts[1:] + [None]))
    rows = []
    for l in lines[hi + 2:]:
        if not l.strip():
            continue
        rows.append([l[a:b].strip() if b else l[a:].strip() for a, b in bounds])
    df = pd.DataFrame(rows, columns=cols)
    # 番号の後ろの旗（"*"・"@"）を分けてから数値にする
    df["FLAG"] = df["NUMBER"].str.extract(r"^\d+\s*(\S*)$")[0].fillna("")
    df["NUMBER"] = pd.to_numeric(df["NUMBER"].str.extract(r"^(\d+)")[0], errors="coerce").astype("Int64")
    assert df["NUMBER"].notna().all(), "番号を読めない行がある"
    df["PERIOD"] = pd.to_numeric(df["PERIOD"], errors="coerce")
    df["U_num"] = pd.to_numeric(df["U"].str.extract(r"(\d)")[0], errors="coerce")
    for c in ["AMIN", "AMAX", "H", "DIA."]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df.to_csv(OUT, index=False)
    meta = dict(source=str(SRC.relative_to(ROOT)), generated_line=lines[1].strip(), n_rows=len(df),
                n_with_period=int(df["PERIOD"].notna().sum()),
                n_U3=int((df["U_num"] == 3).sum()), n_U_ge2=int((df["U_num"] >= 2).sum()),
                columns=cols, created=datetime.datetime.now().isoformat(timespec="seconds"))
    (OUT.with_suffix(".meta.json")).write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in meta.items() if k != "columns"}, ensure_ascii=False, indent=1))
    print(df[df["NUMBER"].isin([1, 354, 433])][["NUMBER", "NAME", "PERIOD", "U", "AMIN", "AMAX"]])


if __name__ == "__main__":
    main()
