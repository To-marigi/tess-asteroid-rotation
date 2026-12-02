# 外部カタログの取得分（`scripts/11_crossmatch.py`）

- `damit/`：DAMIT（https://astro.troja.mff.cuni.cz/projects/damit/）の天体一覧表と、照合した天体のモデル一覧・モデルのページ。**2026-12-01 取得**。
  DAMIT は日々モデルが増える（2026-10 に文献なしの一括登録があった）ので、照合結果（16 件）はこの日時点のもの。
- `ssocard/`：SsODNet ssoCard（IMCCE）の JSON。**2026-12-01 取得**。
- `durech_hanus2026/`：Ďurech & Hanuš 2026（arXiv:2610.06082）の Zenodo（10.5281/zenodo.22812438）の spin_results と spin_results_partial。**2026-12-02 取得**。
- `vizier/`：VizieR（CfA ミラー）から取った 28 表。リポジトリには含めない（`.gitignore`）。スクリプトが取り直す。
