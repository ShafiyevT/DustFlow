"""Benchmark 1: steady vertical column with emission, settling, turbulent deposition.

Analytic steady state (constant K, settling w_s, total-flux surface condition, no flux at top):
    C(z) = C0 exp(-w_s z / K),  C0 = F / v_d,  v_d = w_s + w_dt.
With the v3 (double-counting) condition the steady surface value is F / (v_d + w_s).
Runs both conditions for three fractions and several vertical resolutions.
"""
import sys, json, numpy as np
sys.path.insert(0, sys.argv[1])
from dustflow.grid import Tor
from dustflow.solver import Yechuvchi

K, H, F, w_dt = 1.0, 5000.0, 1e-6, 1e-3      # m2/s, m, kg m-2 s-1, m/s
res = []
for w_s in (1.5e-3, 1.3e-2, 7e-2):
    for L in (20, 40, 80):
        for shart in ("umumiy", "eski"):
            t = Tor(Lx=4e3, Ly=4e3, Hz=H, N=4, M=4, L=L, beta_s=8.0)
            z = t.balandlik()
            sh = t.shakl
            vz = np.full(sh, -w_s); vx = np.zeros(sh); vy = np.zeros(sh)
            y = Yechuvchi(t, 1.0, 1.0, K, sigma=0.0, sxema="aniq", xi=0.0, xi_z=0.0, th_E=0.0, eps=1e-10, smax=60)
            C = np.zeros(sh)
            wbc = w_dt if shart == "umumiy" else w_s + w_dt
            Fy = np.full((t.N + 1, t.M + 1), F)
            T = 30 * K / w_s ** 2 + 3e5
            dt = 900.0; n = int(min(T, 1.5e7) / dt)
            for _ in range(n):
                C = y.qadam(C, vx, vy, vz, dt, F_yuza=Fy, w_d=wbc)
            c = C[2, 2, :]; zz = z[2, 2, :]
            ex = F / (w_s + w_dt) * np.exp(-w_s * zz / K)
            res.append(dict(w_s=w_s, L=L, shart=shart, C0=float(c[0]), C0_exact=float(ex[0]),
                            C0_double=float(F / (2 * w_s + w_dt)), dep=float(y.chokish/dt), emis=float(y.emissiya/dt), top=float(y.chiqish/dt),
                            relerr_max=float(np.max(np.abs(c - ex)) / ex[0])))
            print(res[-1], flush=True)
json.dump(res, open(sys.argv[2], "w"), indent=1)
