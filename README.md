# DustFlow

Software for modelling wind erosion and the atmospheric transport of mineral dust.

[![Python](https://img.shields.io/badge/python-3.8%2B-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24374626.svg)](https://doi.org/10.5281/zenodo.24374626)

*O'zbek tilidagi tavsif: [README_uz.md](README_uz.md).*

## Overview

DustFlow computes the emission of dust from eroding soils and its transport, turbulent diffusion and deposition with a three-dimensional, non-stationary, size-resolved model. It covers the whole chain from input data to results:

- emission driven by wind, soil moisture, soil texture, roughness and vegetation;
- five transport fractions from 0.2 to 100 µm, each with its own settling velocity;
- advection–diffusion in terrain-following coordinates, with emission and dry deposition imposed as a flux (third-kind) condition at the ground;
- two time integrators: a fast first-order scheme and an accurate second-order scheme;
- mass budget, comparison with observations, SQLite archive of runs, export to GIS formats;
- command line, graphical interface (Matplotlib widgets) and Python API.

DustFlow was developed at Bukhara State University (Uzbekistan) within a doctoral dissertation. The particle-velocity part is shared with the companion program [DustVel](https://github.com/ShafiyevT/DustVel).

The only required dependencies are NumPy and Matplotlib; a regional dust storm on a 60×60×30 grid is simulated in minutes on a laptop.

## A note on names

Module, function and parameter names are in Uzbek. The most frequent ones are:

| Name | Meaning | Name | Meaning |
|---|---|---|---|
| `Tor` | grid | `ishga_tushir` | run |
| `KirishMaydonlari` | input fields | `massa_balansi` | mass budget |
| `relyef_yarat` | create (synthetic) terrain | `yuza_konsentratsiya` | ground-level concentration |
| `buxoro_maydonlari` | Bukhara-type sample input fields | `chokindi` | deposit |
| `sxema="aniq"` | accurate (2nd-order) mode | `sxema="tezkor"` | fast (1st-order) mode |
| `qarshilik="re"` | drag f(Re) | `qarshilik="stoks"` | Stokes drag |
| `stsenariy` | scenario | `baza` | database |
| `eksport` | export | `yonalish` | wind direction |

Keys of `massa_balansi()`: `Q` airborne mass, `Q_em` emitted, `Q_cho` deposited, `Q_chiq` left through the boundaries, `Q_yut` removed in the air, `kesilgan` mass added by clipping negative values, `qoldiq` residual (kg), `nisbiy` relative residual (%).

## Installation

```bash
git clone https://github.com/ShafiyevT/DustFlow.git
cd DustFlow
pip install -r requirements.txt                  # numpy, matplotlib
pip install -r requirements-ixtiyoriy.txt        # optional: real data, NetCDF/GeoTIFF, maps
```

No compilation is needed. Windows, Linux and macOS are supported.

## Quick start

### Python API

```python
from dustflow.grid import Tor, relyef_yarat
from dustflow.data import buxoro_maydonlari
from dustflow.model import Model

t = Tor(Lx=380e3, Ly=390e3, Hz=5000.0, N=40, M=40, L=30, beta_s=8.0)   # domain (m) and grid
t.eta = relyef_yarat(t); t.He = t.Hz - t.eta                           # synthetic terrain

k = buxoro_maydonlari(t, U10_qiymat=12.0, yonalish=40.0)               # sample input fields
m = Model(t, k, sxema="aniq", qarshilik="re")                          # accurate mode
m.ishga_tushir(T=6 * 3600, dt=120.0)                                   # 6 h, step 120 s

print(m.massa_balansi())
C = m.yuza_konsentratsiya()                                            # kg/m3, all fractions
```

The same example is in `examples/misol.py` (about 25 s in the accurate mode on one CPU core).

Main `Model` parameters: `sxema` (`"aniq"` | `"tezkor"`), `qarshilik` (`"re"` | `"stoks"`), `C_alpha` (emission calibration coefficient, default 1e-2), `K_h` (horizontal diffusion, m²/s), `h_s`, `h_0` (surface-layer parameters of K_z), `w_dt` (turbulent deposition velocity), `xi`, `xi_z` (exchange coefficients at the lateral and top boundaries), `sigma` (removal rate), `eps` (iteration tolerance).

### Command line

```bash
python -m dustflow --stsenariy-yarat          # generate 10 sample scenarios (Bukhara region)
python -m dustflow --royxat                   # list scenarios
python -m dustflow --stsenariy 3 --sxema aniq -T 12 --dt 120
python -m dustflow --stsenariy 3 --sxema tezkor --qarshilik stoks     # linear model of ch. II
python -m dustflow --stsenariy 3 --eksport natijalar                 # export results
python -m dustflow --solishtir 1 2 6                                 # compare stored runs
```

Other options: `-N`, `-L` (grid), `--beta-s` (vertical grid refinement), `--C-alpha`, `--U10`, `--yonalish`, `--baza` (database file). Run `python -m dustflow -h` for the full list.

### Graphical interface

```bash
python -m dustflow --gui
```

Sliders select the scenario (1–10) or set wind, moisture and other parameters by hand; the check box «aniq sxema (2-tartib)» switches between the accurate and the fast mode.

![GUI](docs/gui.png)

## Architecture

![Architecture](docs/arxitektura.png)

| Layer | Modules | Purpose |
|---|---|---|
| 1. User | `gui`, `cli`, `config` | interactive window, command line, scenario description |
| 2. Control | `model`, `balance` | time loop, hourly forcing update, mass budget |
| 3. Numerical core | `solver`, `emission`, `velocity` | mathematical model |
| 4. Data structures | `grid`, `data` | grid, input fields, wind and diffusion |
| 5. Storage | `db`, `eksport`, `io_geo`, `karta` | SQLite, NetCDF/GeoTIFF input, CSV / ASCII Grid / NPZ export, maps |

Each layer calls only the layer below it.

## Mathematical model

For each fraction `i = 1..5`, in terrain-following coordinates `s = (z - eta)/He`, `He = Hz - eta`:

```
dth/dt + v_x dth/dx + v_y dth/dy + omega dth/ds
    = (1/He) d/dx(He K_x dth/dx) + (1/He) d/dy(He K_y dth/dy) + (1/He^2) d/ds(K_z dth/ds) - sigma th + f

-K_z dth/dz |z=eta = F_e,i - w_d,i th          (emission and dry deposition at the ground)
 K_z dth/dz |z=Hz  = xi_z (th_E - th)          (top)
-/+ K dth/dn       = xi (th_E - th)            (lateral faces)
```

- **Emission** (`emission`): threshold friction velocity (Shao and Lu, 2000) with corrections for soil moisture (Fécan et al., 1999) and roughness (Raupach et al., 1993); saltation flux (White, 1979); vertical flux through the sandblasting efficiency (Marticorena and Bergametti, 1995), `F_e = C_alpha * alpha * Q * (1 - C_v) * A_ef`; split into fractions with mass shares p = 0.049, 0.327, 0.088, 0.327, 0.208.
- **Settling** (`velocity`): `w_s f(Re(w_s)) = g tau`, `f(Re) = 1 + 0.15 Re^0.687`; deposition velocity `w_d = w_s + w_dt`.
- **Wind and diffusion** (`data`): logarithmic profile from the 10-m wind, vertical wind from the continuity equation, `K_z = kappa u* (min(z, h_s) + h_0)`.

## Numerical methods

The spatial operator uses upwind differences for advection and central differences for diffusion (since version 2.1.0, `adveksiya="koren"` adds a Koren-limited second-order correction to the horizontal advection):

```
Lambda th_i = A_i th_{i-1} - (A_i + C_i) th_i + C_i th_{i+1},
A_i = K_{i-1/2}/h^2 + v_i^+/h,   C_i = K_{i+1/2}/h^2 - v_i^-/h   (A, C >= 0)
```

All one-dimensional problems are tridiagonal and are solved by the Thomas algorithm, vectorised over all grid lines. Boundary conditions are approximated by three-point one-sided formulas built into the algorithm; on the graded vertical grid their non-uniform generalisation is used (the uniform-grid formulas are recovered exactly, which is checked in the tests).

| | `tezkor` (fast) | `aniq` (accurate, default) |
|---|---|---|
| Method | directional splitting x → y → z, implicit Euler substeps | step = Crank–Nicolson + BDF2 + BDF2 substeps; each substep solved by directional sweeps with stabilising corrections, iterated to tolerance 1e-6 |
| Order in time | 1 | 2 (L-stable, no splitting error) |
| Typical use | quick estimates, many variants | main computations, large time steps |

The vertical grid is refined towards the ground, `s_k = (exp(beta k/L) - 1)/(exp(beta) - 1)`; with `L = 30`, `beta_s = 8` the first level is about 0.5 m above the surface. This refinement is required for an accurate surface flux: on a uniform grid the mass budget residual can exceed 100 %.

## Real input data

`malumot_yuklash.py` downloads and prepares input data for any bounding box:

| Field | Source | Key needed |
|---|---|---|
| 10-m wind, 2-m temperature, soil moisture | ERA5-Land (Copernicus CDS) | yes (free) |
| Dust / PM10 reanalysis (validation) | CAMS EAC4 (Copernicus ADS) | yes (free) |
| Clay content, bulk density | SoilGrids 2.0 | no |
| Terrain | Copernicus DEM GLO-90 | no |
| Land cover → z0, vegetation, erodible fraction | ESA WorldCover 2021 | no |

```bash
python malumot_yuklash.py tekshir                                  # check access
python malumot_yuklash.py statik                                   # terrain, soil, land cover
python malumot_yuklash.py era5 --dan 2025-04-27 --gacha 2025-05-01 # meteorology
python malumot_yuklash.py cams --dan 2025-04-27 --gacha 2025-05-01 # CAMS for validation
```

Step-by-step instructions (in Uzbek): [YORIQNOMA_malumot.md](YORIQNOMA_malumot.md).

Observation scripts: `portal_yuklash.py` (hourly PM2.5/PM10 archive of the Uzhydromet portal), `uzgidromet_yigish.py` (hourly collection from monitoring.meteo.uz, which keeps no archive), `openaq_yukla.py` (OpenAQ). Module `dustflow.validatsiya` computes MB, NMB, RMSE, NMSE, FB, FAC2, correlation and Willmott's index.

## Results and database

Runs are stored in an SQLite database with five tables (runs, fields, time series, snapshots, observations). A SHA-256 fingerprint of the parameters prevents duplicate runs, and an interrupted run can be resumed with `Model.davom_ettir()`. Fields are exported to CSV, ESRI ASCII Grid (QGIS/ArcGIS) and NPZ (`dustflow.eksport`); `dustflow.karta` draws them over OpenStreetMap tiles (falls back to a schematic map offline).

## Reproducing published results

Version 2.1.0 corrects the surface boundary condition and adds limited second-order advection; see [CHANGELOG.md](CHANGELOG.md). The scripts for the revised CMES paper are in [`rv/`](rv/README.md) and [`verif/`](rv/README.md#verification).

`ivbob_hisob/` reproduces all computations and figures of chapter IV of the dissertation and of the related journal papers (dust storm of 28–30 April 2025 over the Bukhara region, calibration, sensitivity, comparison with stations and CAMS, construction-site case):

```bash
python ivbob_hisob/hammasi.py        # about 2 h on 2 cores; requires data in haqiqiy_malumot/
```

## Tests

```bash
python tests/test_yechuvchi.py
```

The 12 tests check the emission formulas and their linearity in `C_alpha`, settling velocities, relaxation of the particle velocity field, the boundary closure against the uniform-grid formulas, conservation in a closed domain, the mass budget with emission, deposition and outflow, removal against an analytical solution, first- and second-order convergence of the two modes, and monotonicity of the fast mode. They run in about one second.

## Limitations

- Neutral stratification is assumed in the turbulence closure; wet deposition and coagulation are not represented.
- The wind is reconstructed from the 10-m wind (logarithmic profile and continuity), not computed by a dynamical model.
- The advective-form scheme does not conserve mass exactly; the residual is reported by `massa_balansi()` and is about 1 % on the recommended vertical grid.
- The Crank–Nicolson substep is not monotone: small negative values at sharp fronts are set to zero and the added mass is reported as `kesilgan`.

## Citation

If you use DustFlow, please cite the software:

> Bobojonova M.A., Shafiyev T.R. DustFlow: software for modelling wind erosion and atmospheric dust transport. Version 2.0.1. Zenodo, 2026. https://doi.org/10.5281/zenodo.24374626

See also [CITATION.cff](CITATION.cff).

## Related project

[DustVel](https://github.com/ShafiyevT/DustVel) computes the velocities and trajectories of individual dust particles; the `velocity` module of DustFlow is its field version.

## Contact

Madina Bobojonova (babajanovamadina93@gmail.com), Tursun Shafiyev (tursunshafiyev@gmail.com), Bukhara State University. Questions and bug reports are welcome as GitHub issues.

## License

MIT — see [LICENSE](LICENSE).
