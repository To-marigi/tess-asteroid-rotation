# Rotation periods from a complete census of TESS Sector 44, Camera 1: 11 new firm periods and 36 cross-checked against other catalogues

**Authors:** Kenichi Osaki (independent / amateur; ORCID 0009-0003-9256-7089)
**Version:** v1.0-s44c1 · **Code:** https://github.com/To-marigi/tess-asteroid-rotation (tag v1.0-s44c1) · **License:** CC-BY-4.0 for data, MIT for code

## Summary
I give rotation periods for every numbered asteroid that SkyBoT predicts to fall on TESS Sector 44, Camera 1 (CCDs 1–4) with V≤17 on at least one daily epoch. The data are TESS Full-Frame Images, 2021-10-12 to 2021-11-06, at 10-min cadence. The population was defined before any light curve was examined. It contains 367 objects; 351 were analysed, and 182 have firm periods. Every object is recorded in the census, with the outcome for each.

The firm periods fall into three groups:
- 135 belong to objects with a period of quality U≥2 in the Asteroid Lightcurve Database (LCDB, 2023-10-01 release).
- 36 are absent from LCDB and TSSYS-EDR2 (Takács et al. 2025) but have a period in another catalogue I checked (`table_s44_cam1_firm_other_catalogs.csv`).
- **11 have no period in any catalogue I checked** (`table_s44_cam1_firm_unmeasured.csv`).

## Method (short)
- I made TESScut moving-target cutouts (21×21 px). From each I subtracted a per-pixel median template built from frames when the asteroid was elsewhere, removed a local annulus background, and measured flux in a 2-px aperture.
- I used JPL Horizons ephemerides from the TESS vantage point to correct for distance and light-time.
- Before the period search, slow trends (phase angle, etc.) were removed by subtracting a quadratic in time.
- I searched the amplitude spectrum for the light-curve frequency. The rotation period is taken as double-peaked by default.
- Four control apertures at ±6 px guard against signals that come from the background rather than the asteroid.
- Quality grades are A/B/C/N. A "firm" period is grade A with no P/2 or 2P ambiguity flag. Grade A requires all of the following:
  - S/N ≥ 8
  - the first and second halves of the data give the same period
  - the control-to-target amplitude ratio is ≤ 0.1
  - the period is shorter than half the observed arc
- The criteria were tuned on 23 LCDB U=3 objects and fixed before the held-out validation sets were analysed.

## Validation
Two held-out sets of LCDB U=3 objects in the population, none used to tune the criteria: 15 on CCD 4, and 74 on CCDs 1–3. For these I counted agreement to within 1%:
- firm periods: **48 of 55** reproduced (9/10 and 39/45).
- all grades: 62 of 82 analysed objects reproduced.

The 7 firm-period misses:
- 4 at twice the LCDB period: (337), (1092), (1146), (1583).
- (7393) Luginbuhl, a known binary: my period matches its orbital period, from mutual events.
- 2 unexplained: (1850), (17814).

Supplement, outside the pre-registered count: 7 further U=3 objects should have been in these sets but were missed because of an LCDB parsing error (see Caveats). Their 5 firm periods all agree with LCDB.

For a broader but weaker comparison, take all 135 firm periods whose objects have an LCDB entry with U≥2: 116 agree within 1%, 4 are a factor of 2 off, and 15 disagree otherwise. Of those 15, 3 are the validation misses above and 12 are LCDB U=2 entries (including 2− and 2+).

Against convex-inversion models (DAMIT and Ďurech & Hanuš 2026, including their partial solutions), 31 of 34 firm periods agree within 1%. The exceptions:
- (24198) is at twice the model period.
- (4597) is at half the model period.
- (25644) differs by 1.5%; it completes fewer than 4 rotations in the arc.

**Users should therefore expect roughly 13% of firm periods to be wrong, mainly by a factor of 2.**

## Catalogues checked for the "new" label
- LCDB 2023-10-01 (the latest public release as of 2026-12-01), U≥2.
- TSSYS-EDR2.
- DAMIT, all models listed on 2026-12-01.
- Ďurech & Hanuš (2026, arXiv:2610.06082), full and partial spin solutions from their Zenodo record (10.5281/zenodo.22812438). Their models are the ones added to DAMIT in 2026 October. The partial solutions are not in DAMIT.
- SsODNet ssoCards (IMCCE), spin solutions with a period.
- 28 VizieR tables:
  - TESS: Vavilov+2025, McNeill+2023, Gowanlock+2024.
  - Gaia: Ďurech & Hanuš 2023, Cellino+2024, MacLennan+2026, Martikainen+2021.
  - ATLAS: Ďurech+2020.
  - Others:
    - ASAS-SN: Hanuš+2021.
    - K2: Sergeyev+2025, Podlewska-Gaca+2021.
    - Euclid: Irureta-Goyena+2026.
    - PTF/iPTF: Waszczak+2015, Chang+2015, 2016.
    - Pan-STARRS: Chang+2019, Lo+2020.
    - CNEOST: Yeh+2020.
    - Ďurech+2018; Marciniak+2018, 2023.

Not checked:
- ZTF period catalogues. I found none on VizieR, but Ďurech & Hanuš (2026) use ZTF photometry.
- The Ďurech+2022 ATLAS bootstrap periods. Their data availability statement covers only the ATLAS photometry, and I found no public period table.
- The literature outside these databases.

## Caveats
- "New" means only that no period was found in the catalogues listed above.
- The full TSSYS data release covering Sectors 42–46 has not yet been published. It may contain these objects.
- A firm period can be the orbital period of a binary rather than a rotation period, as for (7393).
- **LCDB parsing error, corrected 2026-12-01.**
  - LCDB rows with a flag character after the number had lost their number when read, so 16 objects in this population were not counted as "known".
  - Correcting this moved 12 firm periods out of the candidate list. All 12 agree with LCDB within 1%.
  - Grades and periods did not change.
- In the 11-object table, (66268) is flagged twice:
  - The two maxima of the double-peaked fold are not significantly different (p_odd > 0.01), so P/2 cannot be excluded.
  - The first half of the data alone shows an unrelated peak at 0.87 times the main peak. This check was added after the results were in.
- Period uncertainties are the half width at half maximum of the periodogram peak, σ_P = P·(FWHM/2)/f. This is effectively the frequency resolution and is conservative.
  - For the 116 firm periods that match LCDB, the median |P − P_LCDB|/σ_P is 0.07; for the 31 that match inversion models, 0.04.
  - I added this uncertainty after the results were in; the decision log records this.
- These choices were all made after results were seen; the decision log records each:
  - releasing Camera 1 rather than CCD 4 alone;
  - checking the other catalogues;
  - excluding objects with periods there.

## Files
- `table_s44_cam1_firm_unmeasured.csv`: the 11 firm periods found in no catalogue checked.
- `table_s44_cam1_firm_other_catalogs.csv`: the 36 firm periods absent from LCDB but present elsewhere, with the external periods and their ratio to mine.
- `results/s44_cam1_ledger.csv`: the full census of 367 objects (one row per object).
- `results/crossmatch_ext.csv`: every external period found, by object and source.
- `results/one/*_lc.csv`: light curves. Columns:
  - `t`: light-time-corrected BTJD (JD − 2457000)
  - `m`: reduced instrumental TESS-band magnitude with an arbitrary zero point
  - `merr`: magnitude uncertainty
  - The archived `m` is **before** the quadratic detrending. To reproduce the period search, subtract a quadratic in time first.
- `notes/decisions.md`: the decision log, with timestamps showing which choices were made before and after results were seen.

## Data sources
TESScut (MAST), JPL Horizons, SkyBoT and SsODNet (IMCCE), LCDB (Warner, Harris & Pravec 2009), tess-point, TSSYS-EDR2 (Takács et al. 2025), DAMIT (Ďurech, Sidorin & Kaasalainen 2010), Ďurech & Hanuš (2026), VizieR (CDS).
