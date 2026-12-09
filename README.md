# tess-asteroid-rotation

TESS の視野を横切った小惑星のライトカーブから自転周期を出すプロジェクト。
gaia-dr4-cluster と同じ流儀で、母集団を結果を見る前に決め、その全件を見切った台帳を作る。新発見はゴールにしない。

天文の素人が、公開データと AI（Claude）を使って遊びで進めているもの。

## 母集団（固定済み）
「TESS セクター 44・カメラ 1（CCD 1〜4。2021-10-12〜11-06、10 分ケイデンス、黄道沿い、衝に近い RA 40〜65°付近）について、
CCD ごとに、1 日ごとの各時刻で SkyBoT の予報位置が CCD 上にあり、そのとき予報 V≤17 だった番号付き小惑星の全件」の和集合＝ **367 天体**
（TESScut で確定 361）。CCD 4 を先に決めて解析し、CCD 1〜3 は結果を見る前に同じ定義で追加した。定義と経緯は `notes/decisions.md`。

## 手順
| スクリプト | 中身 |
|---|---|
| `01_lcdb.py` | LCDB（2023-10-01 版）の要約表を CSV に |
| `lib_ast.py` | TESScut 追尾切り出しの取得、差分測光（CCD 画素ごとのテンプレート＋局所背景）、対照開口、Horizons（TESS 視点）、周期解析 |
| `02_one.py` | 1 天体 × 1 セクターの解析。品質 A/B/C/N と P/2P の曖昧フラグ（基準 v2） |
| `03_population.py` | 母集団の列挙（SkyBoT × tess-point、TESScut で確定） |
| `04_census.py` | 全件の解析と台帳。LCDB との比較、検証組の再現率、列挙数からの内訳 |
| `05_merge.py` | CCD ごとの母集団・台帳の統合（番号で重複を除く） |
| `06_period_err.py` 〜 `10_half_peaks.py` | 周期の誤差、提出用の表・図の一覧、前後半の点検 |
| `11_crossmatch.py` | LCDB 以外のカタログ（DAMIT、Ďurech & Hanuš 2026、SsODNet、VizieR の 28 表）との照合 |
| `12_alcdef.py` | 確かな周期の 182 天体のライトカーブを ALCDEF 形式で書き出す（`results/alcdef/`）。2026-12-03 のコミット `4208f51` の ALCDEF ファイルは検証前の古い版で、2026-12-06 に作り直した |

```
python scripts/01_lcdb.py
python scripts/03_population.py 44 1 4 --vmax 17                     # CCD 1〜3 も同じ
python scripts/04_census.py data/practice_s44_u3.csv 44 --plot        # 練習台
python scripts/04_census.py data/pop_s44_c1_d4_v17.csv 44 --plot --heldout-exclude data/practice_s44_u3.csv --heldout-prereg data/heldout_prereg_s44.csv
python scripts/05_merge.py pop data/pop_s44_c1_d1_v17.csv data/pop_s44_c1_d2_v17.csv data/pop_s44_c1_d3_v17.csv --out data/pop_s44_c1_d123_v17.csv
python scripts/04_census.py data/pop_s44_c1_d123_v17.csv 44 --plot --heldout-exclude data/practice_s44_u3.csv data/pop_s44_c1_d4_v17.csv --heldout-prereg data/heldout_prereg_s44.csv
python scripts/05_merge.py ledger results/pop_s44_c1_d4_v17_census.csv results/pop_s44_c1_d123_v17_census.csv --pops data/pop_s44_c1_d?_v17.csv --out results/s44_cam1_ledger.csv
python scripts/11_crossmatch.py
python scripts/10_half_peaks.py; python scripts/07_submission_table.py
```
- `--heldout-prereg` は、事前に数えた検証組の顔ぶれ（`data/heldout_prereg_s44.csv`）に固定する指定。2026-12-01 に LCDB の読み漏れを直した後、これを付けないと規則どおりの顔ぶれ（読み漏れていた U=3 の 7 天体を含む）で数え直してしまう。

## 結果（2026-12-01、基準 v2、カメラ 1 全体）
| 段階 | 数 |
|---|---|
| 列挙（4 CCD の和集合） | 367（TESScut で確定 361） |
| TESScut 上はセクター外 | 3 |
| 切り出し不能 | 12 |
| コマ不足 | 1 |
| 解析 | 351（A 199 / B 114 / C 36 / N 2） |
| 確かな周期（A かつ P/2P の曖昧フラグなし） | 182 |
| 既知（LCDB 2023-10 で U≥2、または TSSYS-EDR2） | 222 |
| 確かな周期で、既知でない | 47 → `results/s44_cam1_firm_unmeasured.csv` |
| うち、ほかのカタログ（DAMIT、Ďurech & Hanuš 2026 など）に周期がある | 36 |
| **確かな周期で、照合したどのカタログにも周期が無い** | **11** → `submission/table_s44_cam1_firm_unmeasured.csv` |

- 台帳（全 367 行）：`results/s44_cam1_ledger.csv`。CCD 4 だけの版（131 行、確かな周期で既知でない 23 天体）は `results/pop_s44_c1_d4_v17_census.csv` と `results/s44_c1_d4_firm_unmeasured.csv`。
- 2026-12-01 夜に LCDB の読み漏れ（16 天体）を直した。既知 206 → 222、確かな周期で既知でない 59 → 47。品質と周期は変わらない（`notes/decisions.md`）。
- 11 天体には 1 割強の取り違え（主に 2 倍。連星の相互食の公転周期を拾う例もある）が混ざりうる（下の検証の正答率から）。

## S44 全面（カメラ 1〜4、2026-12-09）
カメラ 2〜4 も、カメラ 1 と同じ母集団の定義と基準 v2 で処理した（事前固定 `45a8627`、カメラごとの母集団と検証組は解析前に push）。
1 天体は最初に列挙されたカメラで 1 回だけ数える。台帳 `results/s44_all_ledger.csv`（784 行）、カメラごとは `results/s44_cam{2,3,4}_ledger.csv`。

| | カメラ 1 | カメラ 2 | カメラ 3 | カメラ 4 | 全面 |
|---|---|---|---|---|---|
| 列挙 | 367 | 175 | 123 | 119 | 784 |
| 解析 | 351 | 165 | 123 | 111 | 750 |
| 確かな周期 | 182 | 54 | 37 | 63 | 336 |
| 確かな周期で既知でない | 47 | 4 | 0 | 0 | 51 |
| うち照合したどのカタログにも周期が無い | 11 | 0 | — | — | 11 |
| 検証組の確かな周期の正答率 | 48/55 | 34/37 | 29/30 | 48/54 | （合算しない） |

- カメラ 2・3 は天体の動きが遅く、カメラ 1 で検証した速さの範囲の外にあるものが多い。そのため検証組の正答率を速度帯別にも出した（`notes/decisions.md`）。

## 検証
- 練習台（LCDB U=3 の 24 天体、基準作りに使用）：再現（|P/P_LCDB−1|<1%）20/23。
- 検証組 1（CCD 4、練習台に入っていない U=3 の 15 天体、基準 v2 を固定してから解析）：品質 A 10/11、確かな周期 9/10。
- 検証組 2（CCD 1〜3、練習台にも CCD 4 の母集団にもいない U=3 の 74 天体、解析 67）：品質 A 43/51、確かな周期 39/45。
- **確かな周期の正答率：合わせて 48/55 = 87%**。外れは 2 倍が 4、連星 7393 の公転周期（Warner & Skiff 2019 の 39.42 h と 0.15% で一致）が 1、理由不明の差が 2。
- 保留していた判定基準 v3（奇数次の調和の検定）は、検証組 2 で事前に決めた採用条件を満たさず、不採用。

## 限界
- 台帳の「既知」は LCDB 2023-10 版（U≥2）と TSSYS-EDR2（Takács+2025）の 44 天体に限る。提出の「未測定」11 件は、さらに DAMIT・Ďurech & Hanuš 2026（部分解を含む）・SsODNet・VizieR の 28 表のどれにも周期が無いもの（ZTF の周期カタログ、Ďurech+2022 の ATLAS 周期、文献は未照合）。TSSYS の全データ（S42–46 を含む）は未公開。
- TESS 単独では一山／二山の取り違えが起きる。曖昧フラグの立つものは「確かな周期」に数えないが、フラグで拾えない 2 倍もある（検証で 4 件）。
- 連星の相互食があると、自転ではなく公転の周期を拾うことがある。
- 自転周期が観測の弧の半分を超えるものは A にしない。

## データの出どころ
TESScut（MAST）、JPL Horizons、SkyBoT・SsODNet（IMCCE）、LCDB（minplanobs.org）、tess-point、DAMIT、VizieR（CDS）。

## セットアップ
Python 3.14、numpy 2.4、astropy 8.0、astroquery 0.4.11、pandas、scipy、matplotlib、requests、tess-point。

## ライセンス
MIT（`LICENSE`）。ただし `data/` と `results/` の元になったカタログ・観測データ（TESS、JPL Horizons、SkyBoT、LCDB、TSSYS-EDR2 など）は、それぞれの提供元の条件に従う。LCDB の生データと要約 CSV はリポジトリに含めていない（`scripts/01_lcdb.py` で作り直せる）。使うときは元の論文やデータを引用してください（LCDB: Warner, Harris & Pravec 2009, Icarus 202, 134）。
