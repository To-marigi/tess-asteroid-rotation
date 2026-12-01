<!-- RNAAS 草稿。1000 語以内・図表 1 つまで、を想定。投稿前に規定を確認。<<...>> は未定。 -->

# Rotation Periods of 28 Main-belt Asteroids from a Complete Census of TESS Sector 44, Camera 1, CCD 4

Kenichi Osaki (ORCID 0009-0003-9256-7089), <<Independent researcher, City, Country>>

## Abstract (≈60 words)
We analyzed TESS full-frame-image photometry for a population of 131 numbered asteroids, defined in advance, that crossed Sector 44, Camera 1, CCD 4. We obtained 72 firm rotation periods. Of these, 28 are absent from LCDB (2023-10, U≥2) and TSSYS-EDR2. On a held-out validation set, 9 of 10 firm periods reproduced LCDB values.

## 1. Introduction
TESS full-frame images record thousands of asteroids with nearly continuous coverage over ∼25 days (Pál et al. 2020; McNeill et al. 2023). Large-scale surveys extract many periods, but their completeness and error rates are hard to judge for a particular field. We report a small census that is complete for its field: we fixed the population, the quality criteria and the definition of "known" before examining the target light curves, and we report the outcome for every object.

## 2. Population and data
The population consists of all numbered asteroids that satisfied both conditions below at one or more daily epochs between 2021-10-12 and 2021-11-06:
- SkyBoT (Berthier et al. 2006) predicts a position that tess-point (Burke et al. 2020) maps onto Sector 44, Camera 1, CCD 4.
- The predicted brightness at that epoch is V≤17.

This gives 131 objects. TESScut (Brasseur et al. 2019) confirmed 130 of them, and 128 yielded usable cutouts at 10-min cadence.

## 3. Method
For each object:
1. **Photometry.**
   - We subtracted a per-pixel median template built from frames in which the asteroid was more than 3 px away.
   - We removed a local annulus background (3.5–7 px).
   - We measured flux in a 2-px aperture.
2. **Geometry.** Magnitudes were corrected for 5 log(rΔ), and times for light travel, using JPL Horizons ephemerides for the TESS vantage point. Slow trends were removed with a quadratic in time.
3. **Period.**
   - We searched the amplitude spectrum for the light-curve frequency f. The rotation period is taken as P = 2/f, assuming a double-peaked light curve.
   - Four control apertures at ±6 px reject peaks that also appear in the background.
4. **Grade A** requires all of:
   - S/N ≥ 8
   - the two halves of the data independently give the same f
   - the control-to-target amplitude ratio is ≤ 0.1
   - P is shorter than half the observed arc
5. **Firm period.** Grade A, and no competing peak at f/2 or 2f exceeding half the main peak's height.

We tuned the criteria on 23 LCDB U=3 objects. We then fixed them before analyzing a held-out validation set: the 15 other U=3 objects in the population.

## 4. Results
Of the 128 analyzed objects, 79 received grade A and 72 have firm periods. Of the firm periods, 44 belong to objects that are "known", meaning LCDB U≥2 or TSSYS-EDR2 (Takács et al. 2025); 63 of the 131 objects are known in total. All 44 have LCDB entries. Our periods agree with LCDB within 1% for 37 of them. Of the other 7, (1146) is a factor-of-2 error (see below). The remaining 6 disagree without a simple harmonic relation, and all 6 are LCDB entries with U=2 (including 2− and 2+). The remaining **28** are listed in Table 1 and archived at <<Zenodo DOI>>.

**Validation.** On the held-out set, firm periods agreed with LCDB within 1% for 9 of 10 objects. The single failure, (1146) Biarmia, came out at twice the LCDB period: a single-peaked light curve that our double-peaked default misassigned. We therefore expect ∼10% of the 28 periods to be in error, predominantly by a factor of 2.

**Notes on individual objects.**
- (1907) Rudneva: LCDB lists 44.0 h at U=1+; we find 42.6 ± 1.2 h.
- (3158) Anga: LCDB lists 8.0 h with no U; we find 10.32 ± 0.37 h.
- (2538), (3993) and (25644): fewer than 4 rotations fit within the arc, so their periods may be aliased with the mid-sector gap.

## 5. Caveats
- "Previously unmeasured" refers only to the two catalogues named in Section 4.
- The full TSSYS release covering Year 4 has not yet been published and may contain many of these objects.
- <<State here the result of cross-matching against DAMIT / ZTF / ATLAS / Gaia DR3 period catalogues before submission.>>
- **Period uncertainties.**
  - σP is the half width at half maximum of the power-spectrum peak, propagated to P = 2/f. This is close to the frequency resolution (FWHM·T ≈ 0.84), so it is conservative.
  - For the 37 firm periods that agree with LCDB, the median |P − P_LCDB|/σP is 0.04.
  - As an independent check, the periods from the two halves of the data agree within σP for 27 of the 28 objects. (20736) is the exception at 2.3σ.
  - The uncertainty method was chosen after the periods had been measured.

**Table 1.** Number, name, P (h), σP (h), peak-to-peak amplitude (mag), S/N, observed arc (d), and notes. (From `table_s44_c1_d4_firm_unmeasured.csv`.)

## Acknowledgments
This paper includes data collected by the TESS mission, which are publicly available from MAST. We used TESScut, JPL Horizons, SkyBoT and tess-point. Code and the full census of 131 objects: <<GitHub URL / Zenodo DOI>>. <<State AI-assistance disclosure per journal policy.>>

## References
<!-- 2026-11-30 照合。[確認済] は Crossref・ASCL・arXiv で確認。[未確認] は ADS が応答せず Crossref が回数制限で、まだ確認できていないもの。 -->
- [確認済：IMCCE の SkyBoT 公式ページの「How to cite SkyBoT」。著者・巻・頁は Berthier+2016 MNRAS 458, 3394 の参考文献欄とも一致。ADS 本体は応答せず] Berthier, J., Vachier, F., Thuillot, W., et al. 2006, in ASP Conf. Ser. 351, Astronomical Data Analysis Software and Systems XV, ed. C. Gabriel et al. (San Francisco, CA: ASP), 367 ("SkyBoT, a new VO service to identify Solar System objects")
- [確認済] Brasseur, C. E., Phillip, C., Fleming, S. W., Mullally, S. E., & White, R. L. 2019, Astrocut: Tools for creating cutouts of TESS images, Astrophysics Source Code Library, ascl:1905.007
- [確認済] Burke, C. J., Levine, A., Fausnaugh, M., et al. 2020, TESS-Point: High precision TESS pointing tool, Astrophysics Source Code Library, ascl:2003.001
- [確認済：Crossref と IOP の論文ページ] McNeill, A., Gowanlock, M., Mommert, M., et al. 2023, AJ, 166, 152, doi:10.3847/1538-3881/acf194
- [確認済] Pál, A., Szakáts, R., Kiss, C., et al. 2020, ApJS, 247, 26, doi:10.3847/1538-4365/ab64f0
- [確認済。**PASP に掲載済み**] Takács, N., Kiss, C., Szakáts, R., & Pál, A. 2025, PASP, 137, 044401, doi:10.1088/1538-3873/adc0c1 (Solar System Objects Observed with TESS—Early Data Release 2)
- [確認済] Warner, B. D., Harris, A. W., & Pravec, P. 2009, Icarus, 202, 134, doi:10.1016/j.icarus.2009.02.003
