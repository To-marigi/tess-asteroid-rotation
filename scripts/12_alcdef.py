"""確かな周期の 182 天体のライトカーブを ALCDEF（標準 v2.3.0）の完全形式で書き出す（2026-12-03 追加）。

仕様の出どころ：別スレッドがまとめた仕様メモ（標準 v2.3.0 と、Landi 2026 の TESS-FFI カタログ
（doi:10.5281/zenodo.21446076）の実ファイルに倣ったもの）。著者の判断（2026-12-03）：
  範囲＝確かな周期の 182 天体、CONTACTINFO＝ORCID、SUBMITPDS=TRUE、DIFFERMAGS=FALSE・STANDARD=INTERNAL。
2026-12-06 修正：アップロードを試しながら別スレッドが直した「第 5 版」（検証ツールで全ブロック OK）に合わせた。
  - SESSIONDATE/SESSIONTIME：ブロックの最初と最後の JD の中点（UTC、秒に丸める）。前は全点の平均だった。
  - CONTACTINFO："ORCID iD: 0009-0003-9256-7089"（URL の形は検証で弾かれた）。
  - OBJECTRA は HH:MM.M、OBJECTDEC は ±DD MM（分は四捨五入、59.95 以上は度に繰り上げ）。
  - 仮符号しかない天体（OBJECTNAME が「1994 UP11」の形）には、OBJECTNAME の直後に同じ値の MPCDESIG を入れる。
  - COMMENT に「@」と DOI の文字列を入れない（"Zenodo record 24752571" と書く）。
  - UCORMAG・LTCDAYS・PHASE などの暦の値は、第 5 版と同じく全点の平均時刻で引いたまま（中点との差は数時間以内で、値の差はごく小さい）。

データについて（仕様メモと違う点を含む）
- 入力は results/one/<num>_s0044_lc.csv（t, m, merr）。m は 5 log10(rΔ) を各点で引いた機器等級（ゼロ点任意）で、
  **二次式のトレンドは引いていない**（周期探索の前に引いたのは解析の中だけ）。ALCDEF にもこの値を出す。
- t は光行時間を引いた BTJD（TDB）：02_one.py で t − Δ·499.004784 s。ALCDEF の JD は UTC にするので、TDB → UTC に直す。
- ブロックは、隣り合う点の間隔が 1 日を超えるところで切る（実際にはほぼ TESS の中間ギャップ 2〜3 日だけ）。
  0.25 日（S-ALCDEF の自動分割の規則）で切ると 814 ブロックになり、10 点未満の切れ端が 23 個できたので、完全形式では 1 日にした。
  S-ALCDEF でなく完全形式で出すので、0.25 日の自動分割はかからない前提（アップロード時の応答で確かめる）。
- REDUCEDMAGS=POINT（各点で距離補正）なので UCORMAG（ブロック中央の −5 log10(rΔ)）を、
  LTCAPP=POINT なので LTCTYPE=LIGHTTIME と LTCDAYS（ブロック中央で実際に引いた光行時間、日、負の値）を書く。
  r・Δ・位相角などは JPL Horizons（TESS 視点 500@-95）をブロック中央で引き直す（results/alcdef/ephem/ にキャッシュ）。
- SESSIONDATE/SESSIONTIME はブロック内のデータの JD（UTC、補正後）の平均。標準の「15 分以内」の照合に合わせる。
- OBJECTNAME は名前、名前が無い天体は仮符号（SkyBoT の名前の欄がそのまま仮符号になっている）。

出力: results/alcdef/alcdef_s44_cam1_firm_partNN.txt（1 ファイル 1 MB 未満。天体の途中では切らない）、results/alcdef/blocks.csv（ブロックの一覧と自前の検証結果）
"""
import json
import re
import sys
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "results" / "s44_cam1_ledger.csv"
ONE = ROOT / "results" / "one"
OUTD = ROOT / "results" / "alcdef"
EPH = OUTD / "ephem"
GAP_D = 1.0
PROV = re.compile(r"^\d{4} [A-Z]{2}\d*$")    # 仮符号の形（例 1994 UP11）
AU_LT_S = 499.004784          # 1 au の光行時間（秒）。02_one.py と同じ値

COMMENTS = [
    "Magnitudes are in the TESS band (T), a broad red bandpass closest to Cousins I; they are therefore reported as MAGBAND=I.",
    "The zero point of the magnitudes is arbitrary (instrumental); only the relative variations are meaningful.",
    "Difference-imaging photometry of TESS FFI cutouts (TESScut, 10-min cadence): per-pixel median template subtraction, local annulus background, 2-px aperture.",
    "Magnitudes were corrected to unit distance point by point (5*log10(r*Delta)) and times for light travel time, using JPL Horizons ephemerides for the TESS vantage point.",
    "No trend removal was applied to these values. Census, periods and method: Osaki, Zenodo record 24752571.",
]

BASE = [
    ("OBSERVERS", "Osaki, K."),
    ("CONTACTNAME", "K. Osaki"),
    ("CONTACTINFO", "ORCID iD: 0009-0003-9256-7089"),
    ("FACILITY", "NASA Transiting Exoplanet Survey Satellite (TESS)"),
    ("MPCCODE", "C57"),
    ("TELESCOPE", "TESS 10.5-cm f/1.4 camera"),
    ("DETECTOR", "CCD (TESS CCID-80)"),
    ("EXPJD", "MID"),
    ("FILTER", "C"),
    ("MAGBAND", "I"),
    ("DIFFERMAGS", "FALSE"),
    ("STANDARD", "INTERNAL"),
    ("CICORRECTION", "FALSE"),
    ("REDUCEDMAGS", "POINT"),
    ("LTCAPP", "POINT"),
    ("LTCTYPE", "LIGHTTIME"),
    ("DELIMITER", "PIPE"),
    ("REVISEDDATA", "FALSE"),
    ("SUBMITPDS", "TRUE"),
]


def ephem(num, jd_tdb_mid):
    """ブロック中央（TDB の JD）での r, Δ, 位相角, PAB, RA/Dec。キャッシュする。"""
    f = EPH / f"{num}_{jd_tdb_mid:.5f}.json"
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8"))
    from astroquery.jplhorizons import Horizons
    sys.path.insert(0, str(ROOT / "scripts"))
    import lib_ast as LA
    q = Horizons(id=LA.obj_id(num), location="500@-95", epochs=[jd_tdb_mid])
    e = q.ephemerides()   # epochs に数値を渡すと TDB の JD として扱われる
    row = e[0]
    out = {k: float(row[k]) for k in ["r", "delta", "alpha", "RA", "DEC"]}
    for k in ["PABLon", "PABLat"]:
        out[k] = float(row[k]) if k in e.colnames else None
    out["targetname"] = str(row["targetname"])
    EPH.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(out), encoding="utf-8")
    return out


def main():
    from astropy.time import Time
    L = pd.read_csv(LEDGER, encoding="utf-8-sig")
    F = L[(L["status"] == "ok") & (L["firm"].astype(str) == "True")].sort_values("num")
    assert len(F) == 182, len(F)
    blocks, block_obj, rows = [], [], []
    for _, r in F.iterrows():
        n = int(r["num"])
        lc = pd.read_csv(ONE / f"{n}_s0044_lc.csv")
        lc = lc[np.isfinite(lc["t"]) & np.isfinite(lc["m"]) & np.isfinite(lc["merr"])].sort_values("t")
        t_tdb = lc["t"].to_numpy() + 2457000.0
        jd_utc = Time(t_tdb, format="jd", scale="tdb").utc.jd
        cut = np.where(np.diff(jd_utc) > GAP_D)[0] + 1
        for k, idx in enumerate(np.split(np.arange(len(lc)), cut)):
            if len(idx) == 0:
                continue
            jd = jd_utc[idx]
            mag = lc["m"].to_numpy()[idx]
            err = lc["merr"].to_numpy()[idx]
            jd_mean = float(jd.mean())
            tdb_mean = float(t_tdb[idx].mean())
            E = ephem(n, round(tdb_mean, 5))
            ucor = -5.0 * np.log10(E["r"] * E["delta"])
            ltc = -E["delta"] * AU_LT_S / 86400.0
            jd_mid = float((jd[0] + jd[-1]) / 2)               # 最初と最後の中点（第 5 版の定義）
            t_mid = Time(jd_mid, format="jd", scale="utc")
            iso = Time(round(t_mid.unix), format="unix", scale="utc").iso   # 秒に丸める
            sdate, stime = iso[:10], iso[11:19]
            # 15 分の照合（SESSIONDATE/TIME から作った JD と、ブロックの最初と最後の中点）
            jd_sess = Time(f"{sdate} {stime}", scale="utc").jd
            ok15 = abs(jd_sess - jd_mid) * 1440 < 15     # 第 5 版の定義（中点）との照合。検証ツールはこの形で通った
            name = str(r["name"])
            blk = ["STARTMETADATA", f"OBJECTNUMBER={n}", f"OBJECTNAME={name}"]
            if PROV.match(name):
                blk += [f"MPCDESIG={name}"]
            blk += [f"SESSIONDATE={sdate}", f"SESSIONTIME={stime}"]
            blk += [f"{a}={b}" for a, b in BASE]
            blk += [f"UCORMAG={ucor:+.3f}", f"LTCDAYS={ltc:+.6f}", f"PHASE={E['alpha']:+.2f}"]
            if E.get("PABLon") is not None and E.get("PABLat") is not None:
                blk += [f"PABL={E['PABLon']:.1f}", f"PABB={E['PABLat']:+.1f}"]
            blk += [f"OBJECTRA={ra_hm(E['RA'])}"]
            blk += [f"OBJECTDEC={dec_dm(E['DEC'])}"]
            blk += [f"COMMENT={c}" for c in COMMENTS]
            blk += ["ENDMETADATA"]
            blk += [f"DATA={j:.6f}|{m_:.4f}|{e_:.4f}" for j, m_, e_ in zip(jd, mag, err)]
            blk += ["ENDDATA"]
            assert all(len(x) <= 255 for x in blk), n
            assert not any("@" in x for x in blk), n
            assert sum(len(c) for c in COMMENTS) < 2048
            blocks.append(blk); block_obj.append(n)
            rows.append(dict(num=n, name=name, block=k + 1, n_points=len(idx), jd_first=float(jd[0]), jd_last=float(jd[-1]),
                             session=f"{sdate} {stime}", minutes_off=abs(jd_sess - jd_mid) * 1440, within_15min=ok15, minutes_from_mean=abs(jd_sess - jd_mean) * 1440,
                             UCORMAG=round(ucor, 3), LTCDAYS=round(ltc, 6), max_gap_d=float(np.diff(jd).max()) if len(jd) > 1 else 0.0))
    OUTD.mkdir(parents=True, exist_ok=True)
    for old in OUTD.glob("alcdef_s44_cam1_firm*.txt"):
        old.unlink()
    # 1 ファイル 1 MB 未満（仕様メモの目安）に分ける。天体の途中では切らない
    LIMIT = 950_000
    by_obj = {}
    for blk_lines, n in zip(blocks, block_obj):
        by_obj.setdefault(n, []).extend(blk_lines)
    parts, cur, cur_size = [], [], 0
    for n, bl in by_obj.items():
        sz = sum(len(x) + 1 for x in bl)
        if cur and cur_size + sz > LIMIT:
            parts.append(cur); cur, cur_size = [], 0
        cur += bl; cur_size += sz
    parts.append(cur)
    sizes = []
    for i, pl in enumerate(parts, 1):
        f = OUTD / f"alcdef_s44_cam1_firm_part{i:02d}.txt"
        f.write_text("\n".join(pl) + "\n", encoding="utf-8", newline="\n")
        sizes.append(f.stat().st_size)
    B = pd.DataFrame(rows)
    B.to_csv(OUTD / "blocks.csv", index=False)
    print(f"{B['num'].nunique()} objects, {len(B)} blocks, {int(B['n_points'].sum())} points -> {len(parts)} files, "
          f"max {max(sizes)/1e6:.2f} MB (files over 1 MB: {sum(s >= 1_000_000 for s in sizes)})")
    print("all blocks within 15 min:", bool(B["within_15min"].all()), " max gap inside a block (d):", round(B["max_gap_d"].max(), 3))


def ra_hm(deg):
    """HH:MM.M（第 5 版の形）。秒→分の小数 1 桁。"""
    h = deg / 15.0
    hh = int(h); mins = round((h - hh) * 60, 1)
    if mins >= 60.0:
        hh, mins = (hh + 1) % 24, 0.0
    return f"{hh:02d}:{mins:04.1f}"


def dec_dm(deg):
    """±DD MM（第 5 版の形）。分は四捨五入、59.95 以上は度に繰り上げ。"""
    s = "+" if deg >= 0 else "-"
    a = abs(deg); dd = int(a); mins = (a - dd) * 60
    if mins >= 59.95:
        dd += 1; mins = 0.0
    m = int(round(mins))
    if m == 60:
        dd += 1; m = 0
    return f"{s}{dd:02d} {m:02d}"


def ra_hms(deg):
    h = deg / 15.0
    hh = int(h); mm = int((h - hh) * 60); ss = (h - hh - mm / 60) * 3600
    return f"{hh:02d} {mm:02d} {ss:04.1f}"


def dec_dms(deg):
    s = "+" if deg >= 0 else "-"
    a = abs(deg); dd = int(a); mm = int((a - dd) * 60); ss = (a - dd - mm / 60) * 3600
    return f"{s}{dd:02d} {mm:02d} {ss:04.1f}"


if __name__ == "__main__":
    main()
