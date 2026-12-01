# Rotation-period candidates for 28 main-belt asteroids from TESS Sector 44 (Camera 1, CCD 4)

**Authors:** Kenichi Osaki (independent / amateur; ORCID 0009-0003-9256-7089)
**Version:** <<v1.0>> · **Code:** <<GitHub URL + tag>> · **License:** <<CC-BY-4.0 for data, MIT for code>>

## Summary
We give rotation periods for 28 numbered main-belt asteroids. For each one we found no rotation period with quality U≥2 in the Asteroid Lightcurve Database (LCDB, 2023-10-01 release), and the object is not among the 44 objects in TSSYS-EDR2 (Takács et al. 2025). The periods come from TESS Full-Frame Images of Sector 44 (2021-10-12 to 2021-11-06, 10-min cadence).

The sample is complete for a population defined before any light curve was examined: every numbered asteroid that SkyBoT predicts to fall on Camera 1 / CCD 4 with V≤17 on at least one daily epoch. That gives 131 objects, of which 128 were analysed. Every object is recorded in the census, with the outcome for each.

## Method (short)
- We made TESScut moving-target cutouts (21×21 px). From each we subtracted a per-pixel median template built from frames when the asteroid was elsewhere, removed a local annulus background, and measured flux in a 2-px aperture.
- We used JPL Horizons ephemerides from the TESS vantage point to correct for distance and light-time.
- Before the period search, slow trends (phase angle, etc.) were removed by subtracting a quadratic in time.
- We searched the amplitude spectrum for the light-curve frequency. The rotation period is taken as double-peaked by default.
- Four control apertures at ±6 px guard against signals that come from the background rather than the asteroid.
- Quality grades are A/B/C/N. A "firm" period is grade A with no P/2 or 2P ambiguity flag. Grade A requires all of the following:
  - S/N ≥ 8
  - the first and second halves of the data give the same period
  - the control-to-target amplitude ratio is ≤ 0.1
  - the period is shorter than half the observed arc
- The criteria were fixed before a held-out validation set was analysed.

## Validation
Held-out set: the 15 objects in the population that have LCDB U=3 periods and were not used to tune the criteria. For these we counted agreement to within 1%:
- firm periods: **9 of 10** reproduced. The one miss, (1146) Biarmia, came out at twice the LCDB period.
- all grades: 11 of 15 reproduced.

For a broader but weaker comparison, take all 44 firm periods whose objects have an LCDB entry with U≥2: 37 agree within 1%, 1 is a factor of 2 off, and 6 disagree. All 6 disagreements are LCDB U=2 entries.

**Users should therefore expect roughly 10% of the 28 periods to be wrong, mainly by a factor of 2.**

## Caveats
- "Not previously measured" means only that the object is absent from the two catalogues named above. Other catalogues have not yet been checked: newer literature, DAMIT, and the ZTF / ATLAS / Gaia DR3 period catalogues.
- The full TSSYS data release covering Sectors 42–46 has not yet been published. Many of these objects may already be measured there.
- (1907) and (3158) have LCDB periods with U<2. Each is flagged in the table.
- (2538), (3993) and (25644) complete fewer than 4 rotations in the observed arc. Their periods could be aliased by the mid-sector data gap.
- Period uncertainties are the half width at half maximum of the periodogram peak, σ_P = P·(FWHM/2)/f. This is effectively the frequency resolution and is conservative.
  - For 37 firm periods that match LCDB, the median |P − P_LCDB|/σ_P is 0.04.
  - We added this uncertainty after the results were in; the decision log records this.
- For (20736), the periods from the two halves of the data differ by 2.3σ.

## Files
- `table_s44_c1_d4_firm_unmeasured.csv`: the 28 periods.
- `results/pop_s44_c1_d4_v17_census.csv`: the full census of 131 objects.
- `results/one/*_lc.csv`: light curves. Columns:
  - `t`: light-time-corrected BTJD (JD − 2457000)
  - `m`: reduced instrumental TESS-band magnitude with an arbitrary zero point
  - `merr`: magnitude uncertainty
  - The archived `m` is **before** the quadratic detrending. To reproduce the period search, subtract a quadratic in time first.
- `notes/decisions.md`: the decision log, with timestamps showing which choices were made before and after results were seen.

## Data sources
TESScut (MAST), JPL Horizons, SkyBoT (IMCCE), LCDB (Warner, Harris & Pravec 2009), tess-point, TSSYS-EDR2 (Takács et al. 2025).
