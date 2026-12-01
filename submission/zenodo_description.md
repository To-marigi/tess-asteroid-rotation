# Rotation-period candidates for 59 main-belt asteroids from TESS Sector 44, Camera 1

**Authors:** Kenichi Osaki (independent / amateur; ORCID 0009-0003-9256-7089)
**Version:** <<v1.0>> · **Code:** <<GitHub URL + tag>> · **License:** <<CC-BY-4.0 for data, MIT for code>>

## Summary
I give rotation periods for 59 numbered main-belt asteroids. For each one I found no rotation period with quality U≥2 in the Asteroid Lightcurve Database (LCDB, 2023-10-01 release), and the object is not among the 44 objects in TSSYS-EDR2 (Takács et al. 2025). The periods come from TESS Full-Frame Images of Sector 44 (2021-10-12 to 2021-11-06, 10-min cadence), Camera 1 (CCDs 1–4).

The sample is complete for a population defined before any light curve was examined: every numbered asteroid that SkyBoT predicts to fall on Camera 1 with V≤17 on at least one daily epoch. That gives 367 objects, of which 351 were analysed. Every object is recorded in the census, with the outcome for each.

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
Two held-out sets, 89 objects in all, none used to tune the criteria. Both consist of LCDB U=3 objects in the population: 15 on CCD 4, and 74 on CCDs 1–3. For these I counted agreement to within 1%:
- firm periods: **48 of 55** reproduced (9/10 and 39/45).
- all grades: 62 of 82 analysed objects reproduced.

The 7 firm-period misses:
- 4 at twice the LCDB period: (337), (1092), (1146), (1583).
- (7393) Luginbuhl, a known binary: my period matches its orbital period, from mutual events.
- 2 unexplained: (1850), (17814).

For a broader but weaker comparison, take all 123 firm periods whose objects have an LCDB entry with U≥2: 104 agree within 1%, 4 are a factor of 2 off, and 15 disagree otherwise. Of those 15, 3 are the validation misses above and 12 are LCDB U=2 entries (including 2− and 2+).

**Users should therefore expect roughly 13% of the 59 periods to be wrong, mainly by a factor of 2.**

## Caveats
- "Not previously measured" means only that the object is absent from the two catalogues named above. Other catalogues have not yet been checked: newer literature, DAMIT, and the ZTF / ATLAS / Gaia DR3 period catalogues.
- The full TSSYS data release covering Sectors 42–46 has not yet been published. Many of these objects may already be measured there.
- A firm period can be the orbital period of a binary rather than a rotation period, as for (7393).
- (1907), (3158) and (5191) have LCDB periods with U<2. Each is flagged in the table; (5191) agrees with mine.
- (2538), (3664), (3993), (19963) and (25644) complete fewer than 4 rotations in the observed arc. Their periods could be aliased by the mid-sector data gap.
- For 7 objects the two maxima of the double-peaked fold are not significantly different (p_odd > 0.01), so P/2 cannot be excluded. A stricter criterion that would have dropped them was tested on the second validation set and not adopted (of the 6 firm validation periods it would have dropped, 4 were correct).
- For 7 objects, including (4597), one half of the data alone shows an unrelated peak at least 0.8 times the main peak. These are flagged in the table. This check was added after the results were in.
- Period uncertainties are the half width at half maximum of the periodogram peak, σ_P = P·(FWHM/2)/f. This is effectively the frequency resolution and is conservative.
  - For the 104 known firm periods that match LCDB, the median |P − P_LCDB|/σ_P is 0.07.
  - I added this uncertainty after the results were in; the decision log records this.
- For (20736), the periods from the two halves of the data differ by 2.3σ.
- The choice to release Camera 1 rather than CCD 4 alone was made after the second validation set had been analysed.

## Files
- `table_s44_cam1_firm_unmeasured.csv`: the 59 periods.
- `results/s44_cam1_ledger.csv`: the full census of 367 objects (one row per object).
- `results/one/*_lc.csv`: light curves. Columns:
  - `t`: light-time-corrected BTJD (JD − 2457000)
  - `m`: reduced instrumental TESS-band magnitude with an arbitrary zero point
  - `merr`: magnitude uncertainty
  - The archived `m` is **before** the quadratic detrending. To reproduce the period search, subtract a quadratic in time first.
- `notes/decisions.md`: the decision log, with timestamps showing which choices were made before and after results were seen.

## Data sources
TESScut (MAST), JPL Horizons, SkyBoT (IMCCE), LCDB (Warner, Harris & Pravec 2009), tess-point, TSSYS-EDR2 (Takács et al. 2025).
