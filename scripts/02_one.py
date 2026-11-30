"""手順2: 1 天体 × 1 セクターの解析（取得 → 差分測光 → 暦の補正 → 周期）。
使い方:
  python scripts/02_one.py 354 6            # 番号 セクター
  python scripts/02_one.py 354 6 --plot     # 図も出す（results/plots/）
  オプション: --size 21 --rap 2.0
出力: results/one/<num>_s<sec>.json、光度曲線 results/one/<num>_s<sec>_lc.csv
判定（status）:
  no_cutout       TESScut が切り出しを作れなかった
  too_few_points  使えるコマが 50 未満（テンプレートが作れない時期を含む）
  ok              周期解析まで進んだ（信頼度は quality で別に付ける）
quality（周期の信頼度、基準 v2、2026-11-30 固定。v1 との違いは A に「対照の比 ≤ 0.1」を足したこと）:
  A  S/N≥8、前半・後半の両方で同じ f_lc、対照の比（対照の振幅/目標の振幅）≤0.1、
     自転周期が弧の半分より短い、画素通過の規則に掛からない
  B  S/N≥5、前半・後半の少なくとも片方で一致、画素通過の規則に掛からない（A の他の条件を欠いてよい）
  C  S/N≥4 のピークはあるが B に届かない、または対照の比 >0.5
  N  S/N<4（検出限界より大きな変光なし）
  画素通過の規則（全天体一律）: f_lc が |vx|,|vy| の 0.5・1・2・3 倍と 2/T 以内で一致し、かつ振幅 <0.05 mag なら A・B にしない。
P/2P の曖昧フラグ（品質とは別の列）:
  ambig_half    f_lc の 2 倍の山が f_lc の山の 0.5 倍以上 → 本当の自転周期は報告値の半分かもしれない
  ambig_double  f_lc の半分の山が 0.5 倍以上 → 本当の自転周期は報告値の 2 倍かもしれない
  「確かな周期」と数えるのは quality=A かつ両フラグとも False のものだけ。
"""
import sys, json, argparse, warnings
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lib_ast as L

ROOT = L.ROOT
CACHE = ROOT / "data/cutouts"


def analyze(number, sector, size=21, r_ap=2.0, plot=False, outdir=None, ephem=True):
    outdir = Path(outdir or ROOT / "results/one"); outdir.mkdir(parents=True, exist_ok=True)
    res = dict(number=int(number), sector=int(sector), size=size, r_ap=r_ap)
    try:
        npz = L.fetch_cutout(number, sector, size, CACHE)
    except L.CutoutUnavailable as e:
        res.update(status="no_cutout", note=str(e)[:200]); return res
    P = L.diff_photometry(npz, r_ap=r_ap)
    t = P["time"]
    ok = P["good"] & np.isfinite(P["flux"]) & (P["flux"] > 0)
    res.update(n_frames=int(len(t)), n_good=int(P["good"].sum()), n_tplok=int(np.isfinite(P["flux"]).sum()),
               n_pos=int(ok.sum()), t_start=float(np.nanmin(t)), t_end=float(np.nanmax(t)),
               cams=sorted(set(int(c) for c in np.unique(P["cam"]))), ccds=sorted(set(int(c) for c in np.unique(P["ccd"]))),
               speed_px_d=float(np.nanmedian(np.hypot(P["vx"], P["vy"]))))
    # 星の混入: テンプレートの開口内の値が小惑星の 30 倍を超えるコマだけ捨てる。
    # それ以外は、テンプレートの 2% を引き残し（系統誤差）として誤差に足して重みを下げる（2% は仮定）
    med_flux = np.nanmedian(P["flux"][ok]) if ok.any() else np.nan
    contam = np.abs(P["tpl_ap"]) > 30 * med_flux
    ok &= ~contam
    res["n_contam_cut"] = int(contam.sum())
    res["flux_med"] = float(med_flux)
    if ok.sum() < 50:
        res.update(status="too_few_points"); return res
    m = -2.5 * np.log10(P["flux"])
    sig = np.sqrt(P["noise"] ** 2 + (0.02 * np.abs(P["tpl_ap"])) ** 2)
    merr = 1.0857 * sig / P["flux"]
    t_use = t.copy()
    if ephem:
        try:
            E = L.horizons_ephem(number, t)
            m = m - 5 * np.log10(E["r"] * E["delta"])
            t_use = t - E["delta"] * 499.004784 / 86400.0   # 光の時間を引く（小惑星を出た時刻）
            res.update(name=E["name"], V_pred_med=float(np.nanmedian(E["V"])), alpha_range=[float(np.nanmin(E["alpha"])), float(np.nanmax(E["alpha"]))])
        except Exception as e:
            res["ephem_error"] = repr(e)[:200]
    sel = ok & np.isfinite(m) & np.isfinite(merr) & (merr > 0)
    if sel.sum() > 0:   # 誤差の大きい点（明るい星の上など）は周期探索に入れない（振幅スペクトルは重みなしのため）
        sel &= merr < 3 * np.nanmedian(merr[sel])
    tt, mm, ee = t_use[sel], m[sel], merr[sel]
    # 外れ値: 2 次式を引いた残差で 5σ（MAD）
    keep = np.ones(len(tt), bool)
    for _ in range(5):   # 繰り返し（外れ値が 2 次式を引っぱるので）
        r = L.detrend_poly(tt[keep], mm[keep], 2)
        c = np.polyfit(tt[keep] - tt.mean(), mm[keep], 2)
        rr = mm - np.polyval(c, tt - tt.mean())
        mad = 1.4826 * np.median(np.abs(rr[keep] - np.median(rr[keep])))
        new = np.abs(rr - np.median(rr[keep])) < 5 * mad
        if (new == keep).all():
            break
        keep = new
    res["n_edge"] = int(P["edge"].sum())
    tt, mm, ee = tt[keep], mm[keep], ee[keep]
    idx_use = np.where(sel)[0][keep]
    # 対照開口（等級相当: 1.0857 × 対照の流量 / 目標の流量の中央値）
    ctrl_series = []
    for k in range(P["ctrl"].shape[0]):
        c = P["ctrl"][k][idx_use]; mk = np.isfinite(c)
        if mk.sum() > 30:
            cm = 1.0857 * c[mk] / med_flux
            cmad = 1.4826 * np.median(np.abs(cm - np.median(cm)))
            cl = np.abs(cm - np.median(cm)) < 8 * max(cmad, 1e-6)   # 対照に星の残りがかかったコマは除く
            ctrl_series.append((tt[mk][cl], cm[cl]))
    res["ctrl_mad_mag"] = [float(1.4826 * np.median(np.abs(y - np.median(y)))) for _, y in ctrl_series]
    res["n_used"] = int(len(tt))
    res["arc_days"] = float(np.ptp(tt))
    res["mag_err_med"] = float(np.median(ee))
    res["inst_mag_med"] = float(np.median(-2.5 * np.log10(P["flux"][sel][keep])))
    if len(tt) < 50:
        res.update(status="too_few_points"); return res
    dt = np.median(np.diff(np.sort(tt)))
    nyq = 0.5 / dt
    fmax = min(0.95 * nyq, 48.0)   # 一山の周波数の上限（自転 1 時間まで）
    S = L.period_search(tt, mm, ee, fmax, ctrl=ctrl_series)
    R = L.rotation_model(tt, mm, ee, S["f_lc"])
    res.update(status="ok", cadence_min=float(dt * 1440), f_lc=S["f_lc"], snr=S["snr"], amp_peak=S["amp_peak"],
               second_f=S["second_f"], second_ratio=S["second_ratio"],
               ctrl_ratio=S["ctrl_ratio"], n_rejected_by_ctrl=S["n_rejected_by_ctrl"], rejected_f=S["rejected_f"], **R)
    # 前半・後半
    half = np.median(tt)
    agree = []
    for part in [tt < half, tt >= half]:
        if part.sum() < 30 or np.ptp(tt[part]) < 1.0:
            agree.append(None); continue
        th0, th1 = tt[part].min(), tt[part].max()
        cpart = [(a_, b_) for a_, b_ in ((a2[(a2 >= th0) & (a2 <= th1)], b2[(a2 >= th0) & (a2 <= th1)]) for a2, b2 in ctrl_series)]
        Sh = L.period_search(tt[part], mm[part], ee[part], fmax, fmin_lc=min(S["f_lc"] * 0.5, 2.0 / np.ptp(tt[part])), ctrl=cpart)
        Th = np.ptp(tt[part])
        agree.append(bool(abs(Sh["f_lc"] - S["f_lc"]) < 0.5 / Th))
        res.setdefault("half_f_lc", []).append(Sh["f_lc"])
    res["halves_agree"] = agree
    # 画素の通過: |vx|, |vy| とその 2 倍・3 倍、半分
    vx, vy = np.nanmedian(np.abs(P["vx"])), np.nanmedian(np.abs(P["vy"]))
    T = np.ptp(tt)
    pix = [k * v for v in (vx, vy) for k in (0.5, 1, 2, 3) if v > 0]
    res["pixel_alias"] = bool(any(abs(S["f_lc"] - p) < 2.0 / T for p in pix))
    res["v_px_d"] = [float(vx), float(vy)]
    # 周期の上限: 自転周期（二山）が弧の半分を超えたら下限扱い
    res["period_limited"] = bool(R["P_double_h"] / 24 > T / 2)
    n_agree = sum(1 for a in agree if a)
    # 画素の通過で出る見かけの変動は数 % 程度と仮定（推測）。振幅 0.05 mag 以上なら格下げの理由にしない
    alias_bad = res["pixel_alias"] and R["amp_pp"] < 0.05
    res["alias_bad"] = bool(alias_bad)
    ctrl_bad = S["ctrl_ratio"] is not None and S["ctrl_ratio"] > 0.5
    res["ctrl_bad"] = bool(ctrl_bad)
    ctrl_clean = S["ctrl_ratio"] is not None and S["ctrl_ratio"] <= 0.1   # v2: A の条件
    # P/2P の曖昧フラグ（v2、2026-11-30 固定）: 振幅スペクトルで f_lc の 2 倍・半分に、f_lc の山の 0.5 倍以上の山があるか
    y = L.detrend_poly(tt, mm, 2)
    def _peak(fc):
        if fc < 1.0 / T or fc > nyq:
            return np.nan
        fr = np.linspace(fc - 0.5 / T, fc + 0.5 / T, 51)
        return float(L.amp_spectrum(tt, y, fr).max())
    a1 = _peak(S["f_lc"])
    res["ratio_2f"] = _peak(2 * S["f_lc"]) / a1      # 大きい → 自転は 1/f_lc（報告値の半分）かもしれない
    res["ratio_halff"] = _peak(0.5 * S["f_lc"]) / a1  # 大きい → 自転は 4/f_lc（報告値の 2 倍）かもしれない
    res["ambig_half"] = bool(np.isfinite(res["ratio_2f"]) and res["ratio_2f"] >= 0.5)
    res["ambig_double"] = bool(np.isfinite(res["ratio_halff"]) and res["ratio_halff"] >= 0.5)
    if S["snr"] < 4:
        q = "N"
    elif ctrl_bad:
        q = "C"
    elif S["snr"] >= 8 and n_agree == 2 and not alias_bad and not res["period_limited"] and ctrl_clean:
        q = "A"
    elif S["snr"] >= 5 and n_agree >= 1 and not alias_bad:
        q = "B"
    else:
        q = "C"
    res["quality"] = q
    tag = f"{number}_s{sector:04d}"
    pd.DataFrame(dict(t=tt, m=mm, merr=ee)).to_csv(outdir / f"{tag}_lc.csv", index=False)
    (outdir / f"{tag}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
    if plot:
        make_plot(tag, tt, mm, ee, S, R, P, res, outdir / "plots")
    return res


def make_plot(tag, t, m, e, S, R, P, res, pdir):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    pdir.mkdir(parents=True, exist_ok=True)
    plt.rcParams["font.family"] = ["Yu Gothic", "Meiryo", "sans-serif"]
    fig, ax = plt.subplots(2, 2, figsize=(12, 7.5))
    y = L.detrend_poly(t, m, 2)
    ax[0, 0].plot(t, y, ".", ms=2); ax[0, 0].invert_yaxis(); ax[0, 0].set_xlabel("BTJD (光時間補正後)"); ax[0, 0].set_ylabel("換算等級 − 2次式")
    ax[0, 1].plot(S["freq"], S["amp"], lw=0.7); ax[0, 1].axvline(S["f_lc"], color="r", alpha=0.3)
    ax[0, 1].set_xlabel("周波数 (c/d)"); ax[0, 1].set_ylabel("振幅 (mag)")
    for a, Pd, lab in [(ax[1, 0], R["P_double_h"], "二山 P"), (ax[1, 1], R["P_single_h"], "一山 P")]:
        ph = ((t - t[0]) / (Pd / 24)) % 1
        a.plot(ph, y, ".", ms=2); a.plot(ph + 1, y, ".", ms=2, color="C0", alpha=0.3)
        a.invert_yaxis(); a.set_xlabel(f"位相（{lab}={Pd:.4f} h）")
    fig.suptitle(f"{tag} {res.get('name','')}  S/N={res['snr']:.1f} q={res['quality']} amp={R['amp_pp']:.3f} p_odd={R['p_odd']:.1e}")
    plt.rcParams["font.family"] = ["Yu Gothic", "Meiryo", "sans-serif"]
    fig.tight_layout(); fig.savefig(pdir / f"{tag}.png", dpi=90); plt.close(fig)


if __name__ == "__main__":
    warnings.filterwarnings("ignore")
    ap = argparse.ArgumentParser()
    ap.add_argument("number", type=int); ap.add_argument("sector", type=int)
    ap.add_argument("--size", type=int, default=21); ap.add_argument("--rap", type=float, default=2.0)
    ap.add_argument("--plot", action="store_true")
    a = ap.parse_args()
    r = analyze(a.number, a.sector, a.size, a.rap, a.plot)
    print(json.dumps({k: v for k, v in r.items()}, ensure_ascii=False, indent=1, default=float))
