"""手順3: 母集団を決める（あるセクター・カメラ・CCD を通過した番号付き小惑星の全件）。
使い方:
  python scripts/03_population.py 44 1 4 --vmax 17
定義（結果を見る前に固定する）:
  「TESS セクター S・カメラ C・CCD D について、セクター期間を step 日ごとに区切った各時刻で、SkyBoT（IMCCE、地心）の予報位置を
   tess-point で CCD に写したとき、少なくとも 1 時刻で CCD 上にあり、そのとき予報 V≤vmax だった番号付き小惑星の全件」
  さらに TESScut の moving_target/sector（JPL Horizons、TESS 視点）がその (S, C, D) を返したものを「確定」とする。
  返さなかったものも台帳に残す（tesscut_confirmed=False）。
出力:
  data/pop_s<S>_c<C>_d<D>_v<vmax>.csv と .meta.json
  SkyBoT の生の応答は data/skybot/ にキャッシュ（取り直さない）。
限界:
  - SkyBoT は地心の位置。TESS（地球から最大約 0.0025 au）との視差は小惑星で最大 0.1° 程度で、CCD の端で出入りの判定がずれうる。
  - 時刻の間隔（既定 1 日）より短い時間だけ CCD の角をかすめた天体は落ちうる。
  - 番号付きのみ（仮符号だけの天体は入れない）。
"""
import sys, json, argparse, datetime, time
from pathlib import Path
import numpy as np
import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lib_ast as L

ROOT = L.ROOT
SKYBOT = "https://ssp.imcce.fr/webservices/skybot/api/conesearch.php"
# セクターの期間（BTJD）。S44: 2021-10-12 〜 2021-11-06（TESS 公式の観測日程）
SECTOR_DATES = {44: ("2021-10-12", "2021-11-06")}


def ccd_footprint(sector, cam, ccd):
    from tess_stars2px import tess_stars2px_function_entry as t2p
    ra, dec = np.meshgrid(np.arange(0, 360, 0.5), np.arange(-70, 70.01, 0.5))
    ra, dec = ra.ravel(), dec.ravel()
    r = t2p(np.arange(len(ra)), ra, dec, trySector=sector)
    m = (r[3] == sector) & (r[4] == cam) & (r[5] == ccd)
    R, D = ra[r[0][m]], dec[r[0][m]]
    from astropy.coordinates import SkyCoord
    import astropy.units as u
    c = SkyCoord(R * u.deg, D * u.deg)
    # 中心と半径（全点を含む円）
    cen = SkyCoord(np.degrees(np.arctan2(np.mean(np.sin(np.radians(R))), np.mean(np.cos(np.radians(R))))) * u.deg,
                   np.mean(D) * u.deg)
    rad = float(c.separation(cen).deg.max()) + 0.7
    return float(cen.ra.deg), float(cen.dec.deg), rad


def skybot(jd, ra, dec, rad, cache):
    f = cache / f"sb_{jd:.2f}_{ra:.2f}_{dec:.2f}_{rad:.2f}.txt"
    if f.exists() and f.stat().st_size > 1000:
        txt = f.read_text(encoding="utf-8")
    else:
        for k in range(4):
            try:
                r = requests.get(SKYBOT, params={"-ep": jd, "-ra": ra, "-dec": dec, "-rd": rad, "-mime": "text",
                                                 "-output": "basic", "-loc": "500", "-filter": 0, "-objFilter": 100,
                                                 "-refsys": "EQJ2000"}, timeout=600)
                txt = r.text
                if txt.startswith("# Flag: 1"):
                    break
            except Exception as e:
                txt = repr(e)
            time.sleep(20)
        if not txt.startswith("# Flag: 1"):
            raise RuntimeError(f"skybot failed at {jd}: {txt[:200]}")
        f.write_text(txt, encoding="utf-8")
    rows = []
    for l in txt.splitlines():
        if l.startswith("#") or not l.strip():
            continue
        p = [x.strip() for x in l.split("|")]
        if len(p) < 12:
            continue
        rows.append(p[:12])
    df = pd.DataFrame(rows, columns=["num", "name", "ra_h", "dec_d", "cls", "V", "err", "d", "dra", "ddec", "dg", "dh"])
    df["num"] = pd.to_numeric(df["num"], errors="coerce")
    df["V"] = pd.to_numeric(df["V"], errors="coerce")
    from astropy.coordinates import Angle
    import astropy.units as u
    df["ra"] = Angle(df["ra_h"].values, unit=u.hourangle).deg
    df["dec"] = Angle(df["dec_d"].values, unit=u.deg).deg
    df["jd"] = jd
    return df


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sector", type=int); ap.add_argument("cam", type=int); ap.add_argument("ccd", type=int)
    ap.add_argument("--vmax", type=float, default=17.0); ap.add_argument("--step", type=float, default=1.0)
    ap.add_argument("--no-confirm", action="store_true")
    a = ap.parse_args()
    from astropy.time import Time
    from tess_stars2px import tess_stars2px_function_entry as t2p
    cache = ROOT / "data/skybot"; cache.mkdir(parents=True, exist_ok=True)
    ra0, dec0, rad = ccd_footprint(a.sector, a.cam, a.ccd)
    print(f"CCD 中心 RA={ra0:.2f} Dec={dec0:.2f} 半径={rad:.2f}°", flush=True)
    d0, d1 = SECTOR_DATES[a.sector]
    jd0, jd1 = Time(d0).jd, Time(d1).jd + 1
    epochs = np.arange(jd0, jd1 + 1e-6, a.step)
    hits = []
    for jd in epochs:
        df = skybot(float(jd), ra0, dec0, rad, cache)
        df = df[df["num"].notna() & (df["V"] <= a.vmax)].reset_index(drop=True)
        if len(df):
            r = t2p(np.arange(len(df)), df["ra"].values, df["dec"].values, trySector=a.sector)
            on = (r[3] == a.sector) & (r[4] == a.cam) & (r[5] == a.ccd)
            sub = df.iloc[r[0][on]].copy()
            sub["col"], sub["row"] = r[6][on], r[7][on]
            hits.append(sub)
        print(f"  JD {jd:.1f}: V≤{a.vmax} の番号付き {len(df)}、CCD 上 {0 if not len(df) else on.sum()}", flush=True)
    H = pd.concat(hits, ignore_index=True)
    g = H.groupby("num")
    pop = pd.DataFrame(dict(name=g["name"].first(), cls=g["cls"].first(), V_min=g["V"].min(), V_med=g["V"].median(),
                            n_epochs_on=g.size(), jd_first=g["jd"].min(), jd_last=g["jd"].max(),
                            dh=g["dh"].first(), dg=g["dg"].first())).reset_index()
    pop["num"] = pop["num"].astype(int)
    pop = pop.sort_values("V_min").reset_index(drop=True)
    tag = f"pop_s{a.sector}_c{a.cam}_d{a.ccd}_v{a.vmax:g}"
    out = ROOT / f"data/{tag}.csv"
    # TESScut での確定（中断しても続きから）
    conf_cache = ROOT / f"data/{tag}_tesscut_sectors.jsonl"
    done = {}
    if conf_cache.exists():
        for l in conf_cache.read_text(encoding="utf-8").splitlines():
            j = json.loads(l); done[j["num"]] = j
    if not a.no_confirm:
        with conf_cache.open("a", encoding="utf-8") as fh:
            for i, n in enumerate(pop["num"]):
                if int(n) in done:
                    continue
                try:
                    secs = L.get_sectors(int(n)); err = None
                except Exception as e:
                    secs, err = [], repr(e)[:200]
                j = dict(num=int(n), sectors=secs, error=err)
                done[int(n)] = j; fh.write(json.dumps(j) + "\n"); fh.flush()
                if i % 25 == 0:
                    print(f"  TESScut 確認 {i}/{len(pop)}", flush=True)
        pop["tesscut_confirmed"] = [any(s["sector"] == a.sector and s["camera"] == a.cam and s["ccd"] == a.ccd
                                        for s in done.get(int(n), {}).get("sectors", [])) for n in pop["num"]]
        pop["tesscut_same_sector_other_ccd"] = [";".join(f"{s['camera']}-{s['ccd']}" for s in done.get(int(n), {}).get("sectors", [])
                                                         if s["sector"] == a.sector) for n in pop["num"]]
        pop["tesscut_error"] = [done.get(int(n), {}).get("error") for n in pop["num"]]
    pop.to_csv(out, index=False)
    meta = dict(definition=__doc__.split("定義")[1].split("出力")[0].strip(), sector=a.sector, cam=a.cam, ccd=a.ccd,
                vmax=a.vmax, step_days=a.step, epochs_jd=[float(x) for x in epochs], center=[ra0, dec0], radius_deg=rad,
                n_population=len(pop), n_confirmed=int(pop.get("tesscut_confirmed", pd.Series(dtype=bool)).sum()),
                skybot_url=SKYBOT, skybot_location="500 (geocenter)",
                created=datetime.datetime.now().isoformat(timespec="seconds"))
    out.with_suffix(".meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in meta.items() if k not in ("epochs_jd", "definition")}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
