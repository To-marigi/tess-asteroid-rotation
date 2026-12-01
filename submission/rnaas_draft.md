<!-- RNAAS 草稿。<<...>> は未定。
     規定（https://journals.aas.org/research-note-preparation-guidelines/ 、2026-12-01 に確認）：
     - 1,500 語以内。題・見出し・図表の説明文・参考文献・謝辞を含む。要旨は必須で、そのうち 150 語まで。表の中身は数えない。
     - 図か表のどちらか 1 つだけ（両方は不可）。長い表は最初の 5〜10 行だけ載せ、全体は Zenodo などにリンクする。
     - 単著なら一人称単数（"I"、"we" ではなく）。査読なし・言語校正なしで、提出したまま掲載される。
     AI 利用の開示（https://journals.aas.org/author-llm-guidelines ）：
     - 投稿時に開示が必須。使った道具と用途を書く。論文末尾の開示文として載せる例が示されている。
     - 施行日は「この秋の新規投稿から」とあるが、正確な日付は確認できていない。 -->

# Rotation Periods of 59 Main-belt Asteroids from a Complete Census of TESS Sector 44, Camera 1

Kenichi Osaki (ORCID 0009-0003-9256-7089), Independent researcher, Nagoya, Japan

## Abstract
I analyzed TESS full-frame-image photometry for a population of 367 numbered asteroids, defined in advance, that crossed Sector 44, Camera 1. Of the 351 analyzed objects, 182 yielded firm rotation periods. Of these, 59 are absent from LCDB (2023-10, U≥2) and TSSYS-EDR2. On two held-out validation sets, 48 of 55 firm periods reproduced LCDB values.

## 1. Introduction
TESS full-frame images record thousands of asteroids with nearly continuous coverage over ∼25 days (Pál et al. 2020; McNeill et al. 2023). Large-scale surveys extract many periods, but their completeness and error rates are hard to judge for a particular field. I report a small census that is complete for its field. I fixed the population, the quality criteria and the definition of "known" before examining the target light curves, and I report the outcome for every object.

## 2. Population and data
The population consists of all numbered asteroids that satisfied both conditions below at one or more daily epochs between 2021-10-12 and 2021-11-06:
- SkyBoT (Berthier et al. 2006) predicts a position that tess-point (Burke et al. 2020) maps onto Sector 44, Camera 1 (any of CCDs 1–4).
- The predicted brightness at that epoch is V≤17.

This gives 367 objects. TESScut (Brasseur et al. 2019) gave usable 10-min cutouts for 351 of them. Of the rest, 12 could not be cut out, 3 do not cross the sector according to TESScut, and 1 had too few points.

## 3. Method
For each object:
1. **Photometry.**
   - I subtracted a per-pixel median template built from frames in which the asteroid was more than 3 px away.
   - I removed a local annulus background (3.5–7 px).
   - I measured flux in a 2-px aperture.
2. **Geometry.** Magnitudes were corrected for 5 log(rΔ), and times for light travel, using JPL Horizons ephemerides for the TESS vantage point. Slow trends were removed with a quadratic in time.
3. **Period.**
   - I searched the amplitude spectrum for the light-curve frequency f. The rotation period is taken as P = 2/f, assuming a double-peaked light curve.
   - Four control apertures at ±6 px reject peaks that also appear in the background.
4. **Grade A** requires all of:
   - S/N ≥ 8
   - the two halves of the data independently give the same f
   - the control-to-target amplitude ratio is ≤ 0.1
   - P is shorter than half the observed arc
5. **Firm period.** Grade A, and no competing peak at f/2 or 2f exceeding half the main peak's height.

I tuned the criteria on 23 LCDB U=3 objects in this sector. I then fixed them before analyzing two held-out validation sets, 89 U=3 objects in all:
- the 15 other U=3 objects on CCD 4, which I analyzed first;
- the 74 U=3 objects on CCDs 1–3 that belong to neither of the above groups.

## 4. Results
Of the 351 analyzed objects, 199 received grade A and 182 have firm periods. Of the firm periods, 123 belong to objects that are "known", meaning LCDB U≥2 (Warner et al. 2009) or TSSYS-EDR2 (Takács et al. 2025); 206 of the 367 objects are known in total. All 123 have LCDB entries:
- 104 agree within 1%.
- 4 are factor-of-2 errors, all in the validation sets.
- 15 disagree otherwise. Three of these are validation objects; the other 12 are LCDB entries with U=2 (including 2− and 2+).

The remaining **59** are listed in Table 1 and archived at <<Zenodo DOI>>.

**Validation.** On the two held-out sets, firm periods agreed with LCDB within 1% for 48 of 55 objects (9/10 and 39/45). The 7 failures:
- 4 came out at twice the LCDB period: (337), (1092), (1146) and (1583). This is consistent with single-peaked light curves that my double-peaked default misassigned.
- (7393) Luginbuhl is a known binary. My period, 39.48 h, matches its 39.42-h orbital period, and the light curve shows mutual events.
- (1850) and (17814) give clean folds that differ from LCDB for reasons I could not identify.

I therefore expect ∼13% of the 59 periods to be in error, mostly by a factor of 2.

**Notes on individual objects.**
- (1907) Rudneva and (3158) Anga have LCDB periods with U<2 (44.0 h and 8.0 h) that disagree with mine (42.6 ± 1.2 h and 10.32 ± 0.37 h). (5191) Paddack has a U=1 period that mine confirms.
- (2538), (3664), (3993), (19963) and (25644): fewer than 4 rotations fit within the arc, so their periods may be aliased with the mid-sector gap.
- For 7 objects, the two maxima of the double-peaked fold are not significantly different, so P/2 cannot be excluded. These are flagged in the table.

## 5. Caveats
- "Previously unmeasured" refers only to the two catalogues named in Section 4.
- The full TSSYS release covering Year 4 has not yet been published and may contain many of these objects.
- <<State here the result of cross-matching against DAMIT / ZTF / ATLAS / Gaia DR3 period catalogues before submission.>>
- As (7393) shows, a firm period can be the orbital period of a binary rather than a rotation period.
- **Period uncertainties.**
  - σP is the half width at half maximum of the power-spectrum peak, propagated to P = 2/f. This is close to the frequency resolution (FWHM·T ≈ 0.84), so it is conservative.
  - For the 104 known firm periods that agree with LCDB, the median |P − P_LCDB|/σP is 0.07.
  - As an independent check, the periods from the two halves of the data agree within σP for 58 of the 59 objects. (20736) is the exception at 2.3σ.
  - The uncertainty method was chosen after the periods had been measured.
- The decision to report Camera 1 rather than CCD 4 alone was made after the second validation set had been analyzed. A stricter criterion was tested on that set and not adopted.

<!-- 図か表はどちらか 1 つだけ。表にする場合、ノートには最初の 5〜10 行だけを載せ、全 59 行は Zenodo に置く。図にする場合（位相畳み込み図、または検証組の P 対 P_LCDB）は、この表の節を図の説明文に差し替える。どちらにするかは未定。 -->
**Table 1.** Number, name, CCD, P (h), σP (h), peak-to-peak amplitude (mag), S/N, observed arc (d), and notes. The first rows are shown; the full table is archived at <<Zenodo DOI>>. (From `table_s44_cam1_firm_unmeasured.csv`.)

## Acknowledgments
This paper includes data collected by the TESS mission, which are publicly available from MAST. I used TESScut, JPL Horizons, SkyBoT and tess-point. The code and the full census of 367 objects are available at <<GitHub URL / Zenodo DOI>>.

## AI disclosure
<!-- 下書き v2（2026-12-01）。AI がしたことと著者がしたことを書き分けた。
     著者への確認（Yes なら残す。No なら該当する文を消すか直す）：
     Q1 解析の目的と「新発見をゴールにしない」という方針は、あなたが決めた？
     Q2 品質基準 v2 と提出範囲の決め方を、結果を見る前に読んで了承した？（decisions.md には「レビューで了承」とある）
     Q3 二つの AI セッションの報告を行き来させ、食い違いを見つけて直させた？
     Q4 範囲・コミット・公開の判断は、すべてあなたがした？
     Q5 ライトカーブの図を自分の目で見たか？ → 2026-12-01 に CCD 4 の 28 件の図を一覧で見て、4597 が弱いと指摘した。
        カメラ 1 全体（59 件）に広げた後、新しく加わった 31 件はまだ見ていない。submission/gallery_59.html で見たら << >> を外して "59" の文にする。
        見ないなら、28 件だけ見たと書いた現在の文のまま出す。
     旧版にあった "I verified each reference" は事実と違うので削った（参考文献の照合は Claude がした）。 -->
I used Claude (Anthropic; Claude Opus models) extensively in this work. Claude wrote and ran all of the analysis code. It proposed the photometry, the period search, the quality criteria and the validation design. It checked the references against Crossref, ASCL, arXiv, the publishers' pages and the IMCCE citation page, and it drafted the text of this Note.

My own role was as follows. I set the goal of the project and directed the work. Before any target results were seen, I reviewed and approved the population definition, the quality criteria and the held-out validation. <<I inspected the phase-folded light curves of all 59 objects.>> I inspected the phase-folded light curves of the 28 objects on CCD 4. For the one that looked weakest, (4597), I had an additional check run in which the two halves of the data were folded separately; both halves show the same double-peaked shape. I cross-checked the reports of two separate Claude sessions against each other and had any discrepancies resolved. I made every decision on scope and on whether to publish.

My responsibility for this Note is that I judged the results fit for publication on the basis of this pre-registered, validated procedure; I have not independently re-derived every number. The code, the full census, the time-stamped decision log and the light curves are archived at <<Zenodo DOI>>, so every number can be reproduced.

## References
<!-- 2026-11-30 照合。7 件すべて確認済み。 -->
- [確認済：IMCCE の SkyBoT 公式ページの「How to cite SkyBoT」。著者・巻・頁は Berthier+2016 MNRAS 458, 3394 の参考文献欄とも一致。ADS 本体は応答せず] Berthier, J., Vachier, F., Thuillot, W., et al. 2006, in ASP Conf. Ser. 351, Astronomical Data Analysis Software and Systems XV, ed. C. Gabriel et al. (San Francisco, CA: ASP), 367 ("SkyBoT, a new VO service to identify Solar System objects")
- [確認済] Brasseur, C. E., Phillip, C., Fleming, S. W., Mullally, S. E., & White, R. L. 2019, Astrocut: Tools for creating cutouts of TESS images, Astrophysics Source Code Library, ascl:1905.007
- [確認済] Burke, C. J., Levine, A., Fausnaugh, M., et al. 2020, TESS-Point: High precision TESS pointing tool, Astrophysics Source Code Library, ascl:2003.001
- [確認済：Crossref と IOP の論文ページ] McNeill, A., Gowanlock, M., Mommert, M., et al. 2023, AJ, 166, 152, doi:10.3847/1538-3881/acf194
- [確認済] Pál, A., Szakáts, R., Kiss, C., et al. 2020, ApJS, 247, 26, doi:10.3847/1538-4365/ab64f0
- [確認済。**PASP に掲載済み**] Takács, N., Kiss, C., Szakáts, R., & Pál, A. 2025, PASP, 137, 044401, doi:10.1088/1538-3873/adc0c1 (Solar System Objects Observed with TESS—Early Data Release 2)
- [確認済] Warner, B. D., Harris, A. W., & Pravec, P. 2009, Icarus, 202, 134, doi:10.1016/j.icarus.2009.02.003
