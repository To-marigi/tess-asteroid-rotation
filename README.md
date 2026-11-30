# tess-asteroid-rotation

TESS の視野を横切った小惑星のライトカーブから自転周期を出すプロジェクト。
gaia-dr4-cluster と同じ流儀で、母集団を結果を見る前に決め、その全件を見切った台帳を作る。新発見はゴールにしない。

天文の素人が、公開データと AI（Claude）を使って遊びで進めているもの。

## 母集団（固定済み）
「TESS セクター 44・カメラ 1・CCD 4（2021-10-12〜11-06、10 分ケイデンス、黄緯 −11.5〜0°）について、
1 日ごとの各時刻で SkyBoT の予報位置が CCD 上にあり、そのとき予報 V≤17 だった番号付き小惑星の全件」＝ **131 天体**
（TESScut で確定 130）。定義と経緯は `notes/decisions.md`。

## 手順
| スクリプト | 中身 |
|---|---|
| `01_lcdb.py` | LCDB（2023-10-01 版）の要約表を CSV に |
| `lib_ast.py` | TESScut 追尾切り出しの取得、差分測光（CCD 画素ごとのテンプレート＋局所背景）、対照開口、Horizons（TESS 視点）、周期解析 |
| `02_one.py` | 1 天体 × 1 セクターの解析。品質 A/B/C/N と P/2P の曖昧フラグ（基準 v2） |
| `03_population.py` | 母集団の列挙（SkyBoT × tess-point、TESScut で確定） |
| `04_census.py` | 全件の解析と台帳。LCDB との比較、検証組の再現率、列挙数からの内訳 |

```
python scripts/01_lcdb.py
python scripts/03_population.py 44 1 4 --vmax 17
python scripts/04_census.py data/practice_s44_u3.csv 44 --plot                       # 練習台
python scripts/04_census.py data/pop_s44_c1_d4_v17.csv 44 --plot --heldout-exclude data/practice_s44_u3.csv   # 本番
```

## 結果（2026-11-30、基準 v2）
| 段階 | 数 |
|---|---|
| 列挙 | 131（TESScut で確定 130） |
| 切り出し不能 | 3 |
| 解析 | 128（A 79 / B 37 / C 11 / N 1） |
| 確かな周期（A かつ P/2P の曖昧フラグなし） | 72 |
| 既知（LCDB 2023-10 で U≥2、または TSSYS-EDR2） | 63 |
| **確かな周期で、既知でない** | **28** → `results/s44_c1_d4_firm_unmeasured.csv` |

- 台帳（全 131 行）：`results/pop_s44_c1_d4_v17_census.csv`。
- 28 天体には 1 割前後の取り違え（主に 2 倍）が混ざりうる（下の検証の正答率から）。備考列に、LCDB の低信頼の周期との比較と、4 回転未満の遅い天体への注意がある。

## 検証
- 練習台（LCDB U=3 の 24 天体、基準作りに使用）：再現（|P/P_LCDB−1|<1%）20/23。
- 検証組（練習台に入っていない U=3 の 15 天体、基準 v2 を固定してから解析）：全体 11/15、品質 A 10/11、**確かな周期 9/10**。外れは 2 倍の周期を拾った 1146 Biarmia。

## 限界
- 「未測定」は LCDB 2023-10 版（U≥2）と TSSYS-EDR2（Takács+2025）の 44 天体に無い、という意味に限る。TSSYS の全データ（S42–46 を含む）は未公開。
- TESS 単独では一山／二山の取り違えが起きる（練習台の 4150）。曖昧フラグの立つものは「確かな周期」に数えない。
- 自転周期が観測の弧の半分を超えるものは A にしない。

## データの出どころ
TESScut（MAST）、JPL Horizons、SkyBoT（IMCCE）、LCDB（minplanobs.org）、tess-point。

## セットアップ
Python 3.14、numpy 2.4、astropy 8.0、astroquery 0.4.11、pandas、scipy、matplotlib、requests、tess-point。

## ライセンス
MIT（`LICENSE`）。ただし `data/` と `results/` の元になったカタログ・観測データ（TESS、JPL Horizons、SkyBoT、LCDB、TSSYS-EDR2 など）は、それぞれの提供元の条件に従う。LCDB の生データと要約 CSV はリポジトリに含めていない（`scripts/01_lcdb.py` で作り直せる）。使うときは元の論文やデータを引用してください（LCDB: Warner, Harris & Pravec 2009, Icarus 202, 134）。
