# Revised CMES computations (DustFlow 2.1.0)

These scripts reproduce the computations of the revised CMES manuscript (dust storm of 28–29 April 2025 over the Bukhara region, and the independent event of 15–16 February 2026).

## Setup

They need:
- the input data in `haqiqiy_malumot/`, prepared with `malumot_yuklash.py`;
- the hourly caches built by `ivbob_hisob/s01_kesh.py`.

Run all commands from the repository root.

## Commands

| Command | Purpose |
|---|---|
| `python rv/boron.py K72 hours=72 adv=koren out=rv/out_k` | revised base run (corrected surface condition, ρp = 2650 kg/m³, Koren advection) |
| `python rv/boron.py K_eski bc=eski adv=koren out=rv/out_k` | same with the old (v2.0.1) surface condition |
| `python rv/boron.py K_dt60 dt=60 out=rv/out_k` | time-step sensitivity (also `dt=240`) |
| `python rv/boron.py G120 N=120 M=120 out=rv/out_k` | refined horizontal grid; about 85 min on one core |
| `python rv/boron.py S10 dsingle=10 out=rv/out_k` | single-mode run with a 10 µm representative diameter |
| `python rv/boron.py F26 start=2026021400 hours=72 out=rv/out_k` | February 2026 event, frozen configuration |
| `python rv/boron.py F26dry start=2026021400 hours=72 wcap=dry out=rv/out_k` | February 2026 event, dry-surface diagnostic |
| `python rv/kesh_may.py` | hourly forcing cache for 15–19 May 2025 (needs `era5land_2025-05-15_2025-05-19.nc`) |
| `python rv/boron.py M25 start=2025051600 hours=72 out=rv/out_k` | May 2025 event, frozen configuration |
| `SCALE=1.521 python rv/may.py M25` | evaluation of the May 2025 event against stations and CAMS |
| `python rv/sez.py` | ±25 % sensitivity of 15 parameters |
| `python rv/baho.py K72 0.0114075` | evaluation against stations and CAMS |
| `python rv/taqqos.py 1.521` | five fractions vs single mode |

The runs use `C_alpha = 0.0075`. The emission is linear in `C_alpha`, so the results at the calibrated value 1.14e-2 are obtained by multiplying masses and concentrations by 1.521.

## Verification

Run from `verif/`:

```bash
python b1_kolonna.py .. b1.json   # steady column: corrected vs double-counting surface condition
python b2_puff.py .. b2.json      # Gaussian puff, upwind; time convergence of both schemes
python b2k.py b2k.json            # Gaussian puff, Koren-limited advection
```
