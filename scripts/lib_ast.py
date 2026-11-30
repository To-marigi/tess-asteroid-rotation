"""共通部品: TESScut の追尾切り出しの取得、差分測光、暦の補正、周期解析。

差分測光の考え方:
  - 追尾切り出しは小惑星が [5,6) 画素（21 画素なら [10,11)）の範囲に来るよう、整数画素ずつ CCD 上をずれていく。
    TGT_X/TGT_Y が約 -1 跳んだコマで切り出しの原点が +1 ずれたとみなし、各コマの切り出し原点の（相対）CCD 座標を復元する。
  - 各コマから空の明るさ（目標から 4 画素より遠い画素の中央値）を引く。
  - CCD の同じ画素について、小惑星が R_EXCL 画素より遠い時刻の値の中央値を「動かない空（星）」の画像とし、各コマから引く。
    → 背景星の通過を消す。テンプレートはその画素が切り出しに入っていた時間の中から作るので、
      小惑星がゆっくり動く時期（留の近く）は作れない。作れないコマは使わない（status に残す）。
  - 開口は目標中心の円（端の画素は 5×5 の副画素で面積比を付ける）。

周期解析:
  - 光度は 5 log10(r Δ) を引いた換算等級。位相角の変化などのゆっくりした傾きは、フーリエ級数と同時に
    時間の 2 次式で当てて除く（3 日ハイパスは使わない。遅い自転が消えるため）。
  - 一山のライトカーブ周波数 f_lc を Lomb-Scargle で探し、自転周期の候補は 2/f_lc（二山）を基本にする。
    奇数次の調和（自転周波数の 1, 3 倍）を足して当てはまりが有意に良くなるか（F 検定）を記録する。
  - 再現条件: 弧を前半・後半に分けて、どちらでも同じ f_lc（許容 1/T_half の 0.5 倍以内）が最大ピークに出ること。
  - 画素の通過（px/日）とその倍数に一致する周波数は疑う。
"""
import io, json, zipfile, time
from pathlib import Path
import numpy as np
import requests

ROOT = Path(__file__).resolve().parents[1]
TESSCUT = "https://mast.stsci.edu/tesscut/api/v0.1/moving_target"
R_EXCL = 3.0      # テンプレートを作るとき小惑星から離す距離（画素）
R_BKG = 4.0       # 空の明るさを測るとき目標から離す距離（画素）
MIN_TPL = 5       # テンプレートに使うコマの最小数
R_ANN_IN, R_ANN_OUT = 3.5, 7.0   # 差分画像の局所背景の環（画素）
CTRL_OFFS = [(6, 0), (-6, 0), (0, 6), (0, -6)]   # 対照開口の位置（目標からの画素）


# ---------------------------------------------------------------- 取得
def obj_id(number):
    """番号は必ず 'N;' の形で渡す（素の番号は惑星・衛星に解決されることがある）。"""
    return f"{int(number)};"


def get_sectors(number, timeout=120):
    r = requests.get(f"{TESSCUT}/sector", params={"obj_id": obj_id(number)}, timeout=timeout)
    js = r.json()
    if "results" not in js:
        raise RuntimeError(f"sector query failed: {js}")
    return [dict(sector=int(x["sector"]), camera=int(x["camera"]), ccd=int(x["ccd"])) for x in js["results"]]


def fetch_cutout(number, sector, size, cache_dir, timeout=600, retries=2):
    """切り出しを取って必要な列だけ npz に保存（FITS と zip は残さない）。戻り値は npz のパス。
    同じ星・セクターで複数のカメラ/CCD をまたぐときは FITS が複数入る。全部つないで保存する。"""
    from astropy.io import fits
    cache_dir = Path(cache_dir); cache_dir.mkdir(parents=True, exist_ok=True)
    out = cache_dir / f"{number}_s{sector:04d}_{size}px.npz"
    if out.exists():
        return out
    params = {"obj_id": obj_id(number), "sector": sector, "x": size, "y": size}
    last = None
    for k in range(retries + 1):
        try:
            r = requests.get(f"{TESSCUT}/astrocut", params=params, timeout=timeout, allow_redirects=True)
            if r.content[:2] != b"PK":
                last = r.text[:300]
                if "could not be performed" in last:
                    raise CutoutUnavailable(last)
                time.sleep(5); continue
            parts = []
            with zipfile.ZipFile(io.BytesIO(r.content)) as z:
                for name in sorted(z.namelist()):
                    if not name.endswith(".fits"):
                        continue
                    with fits.open(io.BytesIO(z.read(name))) as f:
                        d = f[1].data
                        cam = f[0].header.get("CAMERA", -1); ccd = f[0].header.get("CCD", -1)
                        parts.append(dict(
                            time=np.asarray(d["TIME"], float), flux=np.asarray(d["FLUX"], np.float32),
                            flux_err=np.asarray(d["FLUX_ERR"], np.float32), quality=np.asarray(d["QUALITY"], int),
                            tgt_x=np.asarray(d["TGT_X"], float), tgt_y=np.asarray(d["TGT_Y"], float),
                            tgt_ra=np.asarray(d["TGT_RA"], float), tgt_dec=np.asarray(d["TGT_DEC"], float),
                            seg=np.full(len(d), len(parts)), cam=np.full(len(d), cam), ccd=np.full(len(d), ccd)))
            if not parts:
                raise CutoutUnavailable("zip had no fits")
            cat = {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}
            np.savez_compressed(out, **cat)
            return out
        except CutoutUnavailable:
            raise
        except Exception as e:  # 通信エラーなど
            last = repr(e)[:300]; time.sleep(10)
    raise RuntimeError(f"cutout failed: {last}")


class CutoutUnavailable(Exception):
    pass


# ---------------------------------------------------------------- 差分測光
def reconstruct_origin(tx, seg):
    """TGT の跳びから切り出し原点の相対 CCD 座標（整数）を復元。セグメント（FITS ファイル）ごとに独立。"""
    o = np.zeros(len(tx), int)
    for i in range(1, len(tx)):
        if seg[i] != seg[i - 1]:
            o[i] = 0; continue
        d = tx[i] - tx[i - 1]
        o[i] = o[i - 1] + (1 if d < -0.5 else -1 if d > 0.5 else 0)
    return o


def _aperture_weights(ny, nx, cx, cy, r, sub=5):
    yy, xx = np.mgrid[0:ny, 0:nx]
    off = (np.arange(sub) + 0.5) / sub - 0.5
    w = np.zeros((ny, nx))
    for a in off:
        for b in off:
            w += ((xx + a - cx) ** 2 + (yy + b - cy) ** 2) <= r * r
    return w / sub ** 2


def diff_photometry(npz, r_ap=2.0):
    """差分測光。戻り値: dict（各コマの time, flux, flux_raw, bkg, tpl_ap, ok, x, y など）。
    TGT_X/Y は切り出しの 0 始まり画素座標（画素中心が整数）とみなす（astrocut の慣例、推測）。"""
    D = np.load(npz)
    t, F, q = D["time"], D["flux"].astype(float), D["quality"]
    tx, ty, seg = D["tgt_x"], D["tgt_y"], D["seg"]
    n, ny, nx = F.shape
    yy, xx = np.mgrid[0:ny, 0:nx]
    # 目標の近く（開口 + 1.5 画素）がすべて有限なコマだけ使う（CCD をまたぐと別の CCD の時間帯は NaN になる）
    near_ok = np.array([np.isfinite(F[i][(xx - tx[i]) ** 2 + (yy - ty[i]) ** 2 <= (r_ap + 1.5) ** 2]).all()
                        if np.isfinite(tx[i]) else False for i in range(n)])
    good = (q == 0) & np.isfinite(t) & near_ok
    ox, oy = reconstruct_origin(tx, seg), reconstruct_origin(ty, seg)
    # 空の明るさ
    bkg = np.full(n, np.nan)
    for i in np.where(good)[0]:
        far = (xx - tx[i]) ** 2 + (yy - ty[i]) ** 2 > R_BKG ** 2
        bkg[i] = np.nanmedian(F[i][far])
    S = F - bkg[:, None, None]
    # テンプレート: 絶対画素 (seg, ox+x, oy+y) ごとに、小惑星が遠いコマの中央値
    tpl = np.full_like(S, np.nan)
    for s in np.unique(seg):
        idx = np.where((seg == s) & good)[0]
        if len(idx) == 0:
            continue
        AX = ox[idx, None, None] + xx[None]; AY = oy[idx, None, None] + yy[None]
        dist2 = (xx[None] - tx[idx, None, None]) ** 2 + (yy[None] - ty[idx, None, None]) ** 2
        key = (AX - AX.min()) * 100000 + (AY - AY.min())
        vals = S[idx]
        far = (dist2 > R_EXCL ** 2) & np.isfinite(vals)
        k_far, v_far = key[far], vals[far]
        order = np.argsort(k_far, kind="stable")
        k_sorted, v_sorted = k_far[order], v_far[order]
        uk, start, cnt = np.unique(k_sorted, return_index=True, return_counts=True)
        med = np.full(len(uk), np.nan)
        for j, (a, c) in enumerate(zip(start, cnt)):
            if c >= MIN_TPL:
                med[j] = np.median(v_sorted[a:a + c])
        pos = np.searchsorted(uk, key)
        pos = np.clip(pos, 0, len(uk) - 1)
        hit = uk[pos] == key
        m = np.where(hit, med[pos], np.nan)
        tpl[idx] = m
    out = dict(time=t, x=tx, y=ty, ra=D["tgt_ra"], dec=D["tgt_dec"], good=good, bkg=bkg, seg=seg,
               cam=D["cam"], ccd=D["ccd"])
    # 対照開口: 目標から (±CTRL_OFF, 0), (0, ±CTRL_OFF) の位置で同じ測光（小惑星はいない）。系統誤差の目安。
    ctrl = np.full((len(CTRL_OFFS), n), np.nan)
    for i in np.where(good)[0]:
        D_i = S[i] - tpl[i]
        for k, (dx, dy) in enumerate(CTRL_OFFS):
            cx, cy = tx[i] + dx, ty[i] + dy
            w = _aperture_weights(ny, nx, cx, cy, r_ap); sel = w > 0
            if not np.isfinite(D_i[sel]).all():
                continue
            d2 = (xx - cx) ** 2 + (yy - cy) ** 2
            ann = (d2 > R_ANN_IN ** 2) & (d2 <= R_ANN_OUT ** 2) & np.isfinite(D_i) & \
                  ((xx - tx[i]) ** 2 + (yy - ty[i]) ** 2 > R_EXCL ** 2)
            if ann.sum() < 10:
                continue
            ctrl[k, i] = np.sum(w[sel] * D_i[sel]) - np.median(D_i[ann]) * np.sum(w)
    out["ctrl"] = ctrl
    flux = np.full(n, np.nan); raw = np.full(n, np.nan); tpl_ap = np.full(n, np.nan)
    tpl_cov = np.zeros(n); noise = np.full(n, np.nan); edge = np.zeros(n, bool)
    for i in np.where(good)[0]:
        w = _aperture_weights(ny, nx, tx[i], ty[i], r_ap)
        sel = w > 0
        # CCD の端・科学用の画素の外: 目標の近くに |値|<2 e/s の画素が 3 つ以上（空は通常 100 e/s 以上、推測）
        d2 = (xx - tx[i]) ** 2 + (yy - ty[i]) ** 2
        near = d2 <= (r_ap + 1.5) ** 2
        if np.sum(np.abs(F[i][near]) < 2.0) >= 3:
            edge[i] = True
            continue
        raw[i] = np.sum(w[sel] * S[i][sel])
        D_i = S[i] - tpl[i]
        # 差分画像の局所背景（環 R_ANN_IN〜R_ANN_OUT の中央値）: テンプレートと時刻が違うぶんの空の勾配の変化を消す
        ann = (d2 > R_ANN_IN ** 2) & (d2 <= R_ANN_OUT ** 2) & np.isfinite(D_i)
        loc = np.median(D_i[ann]) if ann.sum() >= 15 else np.nan
        tv = tpl[i][sel]
        tpl_cov[i] = np.mean(np.isfinite(tv))
        if tpl_cov[i] == 1 and np.isfinite(loc):
            tpl_ap[i] = np.sum(w[sel] * tv)
            flux[i] = raw[i] - tpl_ap[i] - loc * np.sum(w)
        resid = D_i[ann]
        if len(resid) > 10:
            mad = 1.4826 * np.median(np.abs(resid - np.median(resid)))
            noise[i] = mad * np.sqrt(np.sum(w))
    out.update(flux=flux, flux_raw=raw, tpl_ap=tpl_ap, tpl_cov=tpl_cov, noise=noise, edge=edge)
    # 速さ（px/日）: 原点込みの連続な座標の差分
    X, Y = ox + tx, oy + ty
    vx = np.gradient(X, t); vy = np.gradient(Y, t)
    out.update(vx=vx, vy=vy)
    return out


# ---------------------------------------------------------------- 暦
def horizons_ephem(number, t_btjd, step_h=2):
    """TESS 視点（@-95）の r, Δ, 位相角, V を、t_btjd の範囲で取って補間する。"""
    from astroquery.jplhorizons import Horizons
    from astropy.time import Time
    t0, t1 = np.nanmin(t_btjd) - 0.2, np.nanmax(t_btjd) + 0.2
    jd0, jd1 = t0 + 2457000.0, t1 + 2457000.0
    o = Horizons(id=obj_id(number), location="500@-95",
                 epochs={"start": Time(jd0, format="jd").iso[:16], "stop": Time(jd1, format="jd").iso[:16],
                         "step": f"{step_h}h"})
    e = o.ephemerides(quantities="1,9,19,20,24")
    jd = np.asarray(Time(np.asarray(e["datetime_jd"]), format="jd", scale="utc").tdb.jd)
    tb = jd - 2457000.0
    res = {}
    for k in ["r", "delta", "alpha", "V", "RA", "DEC"]:
        try:
            res[k] = np.interp(t_btjd, tb, np.asarray(e[k], float))
        except Exception:
            res[k] = np.full(len(t_btjd), np.nan)
    res["name"] = str(e["targetname"][0])
    return res


# ---------------------------------------------------------------- 周期解析
def _fourier_design(t, f, order, poly=2, tmid=None):
    tmid = np.mean(t) if tmid is None else tmid
    tt = (t - tmid) / max(np.ptp(t), 1e-6)
    cols = [tt ** k for k in range(poly + 1)]
    for k in range(1, order + 1):
        cols += [np.sin(2 * np.pi * k * f * t), np.cos(2 * np.pi * k * f * t)]
    return np.vstack(cols).T


def fit_chi2(t, m, w, f, order, poly=2, harmonics=None):
    """harmonics を与えたら、その次数だけの調和を使う。"""
    tt = (t - np.mean(t)) / max(np.ptp(t), 1e-6)
    cols = [tt ** k for k in range(poly + 1)]
    hs = harmonics if harmonics is not None else range(1, order + 1)
    for k in hs:
        cols += [np.sin(2 * np.pi * k * f * t), np.cos(2 * np.pi * k * f * t)]
    A = np.vstack(cols).T
    coef, *_ = np.linalg.lstsq(A * w[:, None], m * w, rcond=None)
    model = A @ coef
    chi2 = float(np.sum(((m - model) * w) ** 2))
    return chi2, model, A.shape[1]


def detrend_poly(t, m, poly=2):
    tt = (t - np.mean(t)) / max(np.ptp(t), 1e-6)
    A = np.vstack([tt ** k for k in range(poly + 1)]).T
    c, *_ = np.linalg.lstsq(A, m, rcond=None)
    return m - A @ c


def ls_spectrum(t, y, fmin, fmax, oversample=10):
    from astropy.timeseries import LombScargle
    T = np.ptp(t)
    df = 1.0 / (oversample * T)
    freq = np.arange(fmin, fmax, df)
    p = LombScargle(t, y, fit_mean=True, center_data=True).power(freq, method="fast")
    return freq, p


def amp_spectrum(t, y, freq):
    from astropy.timeseries import LombScargle
    p = LombScargle(t, y, fit_mean=False, center_data=True, normalization="psd").power(freq, method="fast")
    return np.sqrt(4 * np.clip(p, 0, None) / len(t))


def period_search(t, m, merr, fmax_lc, fmin_lc=None, ctrl=None, ctrl_max_ratio=0.5):
    """一山の周波数 f_lc を探す。戻り値は dict。t は日、m は等級。
    ctrl: 対照開口の [(t, y_mag相当), ...]。与えたら、対照の振幅（中央値）が目標の ctrl_max_ratio 倍を超える
    ピークは系統誤差とみなして選ばない（上位 15 個の山から、条件を満たす最大のものを採る）。"""
    T = np.ptp(t)
    fmin = fmin_lc if fmin_lc is not None else 2.0 / T     # 弧の半分より長い一山周期は探さない
    y = detrend_poly(t, m, 2)
    freq = np.arange(fmin, fmax_lc, 1.0 / (10 * T))
    amp = amp_spectrum(t, y, freq)
    C = None
    if ctrl:
        cs = []
        for tc, yc in ctrl:
            if len(tc) > 30:
                cs.append(amp_spectrum(tc, detrend_poly(tc, yc, 2), freq))
        if cs:
            C = np.median(np.vstack(cs), axis=0)
    # 山（局所最大）を大きい順に
    pk = np.where((amp[1:-1] > amp[:-2]) & (amp[1:-1] >= amp[2:]))[0] + 1
    if len(pk) == 0:
        pk = np.array([int(np.argmax(amp))])
    pk = pk[np.argsort(amp[pk])[::-1]][:15]
    i = int(pk[0]); rejected = []
    if C is not None:
        for j in pk:
            if C[j] <= ctrl_max_ratio * amp[j]:
                i = int(j); break
            rejected.append(float(freq[j]))
        else:
            i = int(pk[0])
    f_lc = float(freq[i])
    # 細かく詰める
    fine = np.linspace(f_lc - 1 / (5 * T), f_lc + 1 / (5 * T), 401)
    a2 = amp_spectrum(t, y, fine); f_lc = float(fine[np.argmax(a2)])
    noise = float(np.median(amp))  # スペクトル全体の中央値を雑音の目安にする
    snr = float(amp[i] / noise) if noise > 0 else np.nan
    mask = np.abs(freq - f_lc) > 2.0 / T
    second = float(freq[mask][np.argmax(amp[mask])]) if mask.any() else np.nan
    second_ratio = float(amp[mask].max() / amp[i]) if mask.any() else np.nan
    return dict(f_lc=f_lc, amp_peak=float(amp[i]), noise=noise, snr=snr, second_f=second,
                second_ratio=second_ratio, freq=freq, amp=amp, ctrl_amp=C,
                ctrl_ratio=(float(C[i] / amp[i]) if C is not None else None),
                n_rejected_by_ctrl=len(rejected), rejected_f=rejected[:5])


def rotation_model(t, m, merr, f_lc):
    """自転周期 P=2/f_lc（二山）と P=1/f_lc（一山）を比べる。
    二山: 自転周波数 f=f_lc/2 の 1..4 次。一山: f_lc の 1..2 次（= 自転周波数の偶数次だけ）。F 検定で奇数次の有意性を見る。"""
    from scipy.stats import f as fdist
    w = 1.0 / np.clip(merr, 1e-4, None)
    f_rot = f_lc / 2
    chi_even, _, k_even = fit_chi2(t, m, w, f_rot, 4, harmonics=[2, 4])
    chi_full, model, k_full = fit_chi2(t, m, w, f_rot, 4, harmonics=[1, 2, 3, 4])
    n = len(t)
    dfn, dfd = k_full - k_even, n - k_full
    F = ((chi_even - chi_full) / dfn) / (chi_full / dfd) if chi_full > 0 else np.nan
    p_odd = float(fdist.sf(F, dfn, dfd)) if np.isfinite(F) else np.nan
    # 振幅（モデルの山谷、傾きの多項式は除く）
    tt = (t - np.mean(t)) / max(np.ptp(t), 1e-6)
    ph = np.linspace(0, 1, 400)
    _, _, _ = fit_chi2(t, m, w, f_rot, 4, harmonics=[1, 2, 3, 4])
    A = np.vstack([tt ** k for k in range(3)] +
                  sum([[np.sin(2 * np.pi * k * f_rot * t), np.cos(2 * np.pi * k * f_rot * t)] for k in [1, 2, 3, 4]], [])).T
    coef, *_ = np.linalg.lstsq(A * w[:, None], m * w, rcond=None)
    harm = coef[3:]
    curve = np.zeros_like(ph)
    for j, k in enumerate([1, 2, 3, 4]):
        curve += harm[2 * j] * np.sin(2 * np.pi * k * ph) + harm[2 * j + 1] * np.cos(2 * np.pi * k * ph)
    amp_pp = float(np.ptp(curve))
    rms = float(np.sqrt(chi_full / n) * np.median(merr))
    resid_rms = float(np.std(m - A @ coef))
    return dict(P_double_h=24.0 / f_rot, P_single_h=24.0 / f_lc, p_odd=p_odd, amp_pp=amp_pp,
                resid_rms=resid_rms, chi2_red=chi_full / dfd)
