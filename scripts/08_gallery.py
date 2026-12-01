"""提出する天体（カメラ 1 全体で、照合したどのカタログにも周期が無いもの。28 → 59 → 16 と変わった）の図を 1 ページに並べる（目で確かめる用）。

入力: submission/table_s44_cam1_firm_unmeasured.csv、results/one/plots/<num>_s0044.png
出力: submission/gallery_<件数>.html（画像を base64 で埋め込んだ 1 ファイル。どこで開いても表示される）
"""
from pathlib import Path
import base64
import html
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TAB = ROOT / "submission" / "table_s44_cam1_firm_unmeasured.csv"
OUT_DIR = ROOT / "submission"


def main():
    t = pd.read_csv(TAB, dtype={"P_h": str})
    cards = []
    for _, r in t.iterrows():
        n = int(r["number"])
        png = ROOT / "results" / "one" / "plots" / f"{n}_s0044.png"
        img = "data:image/png;base64," + base64.b64encode(png.read_bytes()).decode()
        note = r["note"] if isinstance(r["note"], str) else ""
        cards.append(f"""<figure id="a{n}">
<figcaption><b>({n}) {html.escape(str(r['name']))}</b>
<span>P = {r['P_h']} ± {r['P_err_h']} h</span><span>振幅 {r['amp_pp_mag']} mag</span>
<span>S/N {r["SNR"]}</span><span>CCD {r["ccd"]}</span><span>弧 {r['arc_d']} 日・{r['n_rot']} 回転</span>
{f'<em>{html.escape(note)}</em>' if note else ''}</figcaption>
<img src="{img}" alt="({n}) の図">
</figure>""")
    toc = " ".join(f'<a href="#a{int(n)}">{int(n)}</a>' for n in t["number"])
    page = f"""<!doctype html><html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>提出 {len(t)} 天体の図</title>
<style>
:root{{--bg:#fff;--fg:#1a1a1a;--mute:#666;--line:#ddd;--warn:#a04000}}
@media (prefers-color-scheme:dark){{:root{{--bg:#16181c;--fg:#e8e8e8;--mute:#9a9a9a;--line:#333;--warn:#f0a060}}}}
body{{background:var(--bg);color:var(--fg);font:15px/1.6 system-ui,sans-serif;margin:0 auto;max-width:1150px;padding:16px}}
h1{{font-size:20px;margin:8px 0}} p{{color:var(--mute);margin:4px 0}}
nav{{position:sticky;top:0;background:var(--bg);padding:8px 0;border-bottom:1px solid var(--line);font-size:13px}}
nav a{{margin-right:8px;color:inherit}}
figure{{margin:24px 0;padding-top:12px;border-top:1px solid var(--line)}}
figcaption{{margin-bottom:6px}} figcaption span{{margin-left:14px;color:var(--mute)}}
figcaption em{{display:block;color:var(--warn);font-style:normal;font-size:13px}}
img{{width:100%;height:auto;background:#fff;border-radius:4px}}
</style></head><body>
<h1>提出 {len(t)} 天体の図（TESS S44・カメラ 1 全体、確かな周期で未測定）</h1>
<p>各図：左上＝ライトカーブ（2 次式を引いた後）、右上＝振幅スペクトル（赤線が選んだ周波数）、
左下＝二山の周期で畳んだ位相図（報告している周期）、右下＝一山の周期（その半分）で畳んだ位相図。</p>
<p>見どころ：左下で山と谷が 2 組きれいに重なり、右下では重ならない（二つの山の形が違う）なら、二山という判断を支持する。</p>
<nav>{toc}</nav>
{''.join(cards)}
</body></html>"""
    OUT = OUT_DIR / f"gallery_{len(t)}.html"
    OUT.write_text(page, encoding="utf-8")
    print(f"{len(t)} figures -> {OUT}")


if __name__ == "__main__":
    main()
