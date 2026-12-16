# Changelog

## 2.1.0 (December 2026)

Changes made during the revision of the CMES manuscript (paper ID 97566).

- **Surface boundary condition corrected** (`Model(sirt_shart="umumiy")`, now the default).
  - The surface condition is written for the total (advective plus turbulent) particle flux, `(v_z C - K_z dC/dz)|_S = F - (w_s + w_dt) C`.
  - Its diffusive form is therefore `-K_z dC/dz = F - w_dt C`.
  - Version 2.0.1 used `w_s + w_dt` in the diffusive condition. This counted gravitational settling twice and underestimated the surface concentration of coarse particles; the steady column test gives `F/(2 w_s + w_dt)` instead of `F/(w_s + w_dt)`.
  - The old condition is still available as `sirt_shart="eski"` for comparison.
- **Limited second-order horizontal advection** (`Model(adveksiya="koren")`).
  - Koren limiter, applied as a deferred correction to the implicit upwind operator inside the iteration of the `aniq` scheme.
  - The default remains `"upwind"` for backward compatibility; the revised CMES runs use `"koren"`.
  - For a Gaussian puff at Δx = 5 km the error falls from 0.64 to 0.31, and the numerical spread from 18.8 km to 8.7 km (exact 7.1 km).
- **Uniform particle density option** (`Model(zichlik=2650)`), used with fraction bounds defined in aerodynamic diameter.
- **New scripts:**
  - `rv/` — storm runs, sensitivity, evaluation and the five-fraction vs single-mode comparison for the revised paper;
  - `verif/` — analytical verification (steady column, Gaussian puff, time convergence).
- **Tests:** all 12 existing tests pass.
