"""Benchmark 2: 3-D Gaussian puff in a uniform wind with constant diffusion.

Exact solution: C = M/((2pi)^{3/2} sx sy sz) exp(-(x-x0-ut)^2/2sx^2 - (y-y0)^2/2sy^2 - (z-z0)^2/2sz^2),
sx^2 = sx0^2 + 2Kx t, sy^2 = sy0^2 + 2Ky t, sz^2 = sz0^2 + 2Kz t.
Part A: spatial convergence (horizontal grid refinement, small dt).
Part B: temporal convergence on a fixed grid (reference: same grid, dt/16), aniq vs tezkor.
"""
import sys, json, time, numpy as np
sys.path.insert(0, sys.argv[1])
from dustflow.grid import Tor
from dustflow.solver import Yechuvchi

Lx, Ly, H = 160e3, 60e3, 2000.0
u, Kh, Kz = 10.0, 1000.0, 10.0
x0, y0, z0 = 30e3, 30e3, 1000.0
s0, sz0 = 6e3, 150.0
T = 2 * 3600.0


def exact(t, X, Y, Z, tt):
    sx2 = s0 ** 2 + 2 * Kh * tt; sz2 = sz0 ** 2 + 2 * Kz * tt
    return (s0 ** 2 * sz0 / (sx2 * np.sqrt(sz2))) * np.exp(-((X - x0 - u * tt) ** 2 + (Y - y0) ** 2) / (2 * sx2)
                                                         - (Z - z0) ** 2 / (2 * sz2))


def run(N, M, L, dt, sxema):
    t = Tor(Lx=Lx, Ly=Ly, Hz=H, N=N, M=M, L=L, beta_s=1e-3)
    X, Y, _ = np.meshgrid(t.x, t.y, t.s, indexing="ij"); Z = t.balandlik()
    C = exact(t, X, Y, Z, 0.0)
    sh = t.shakl
    vx = np.full(sh, u); vy = np.zeros(sh); vz = np.zeros(sh)
    y = Yechuvchi(t, Kh, Kh, Kz, sigma=0.0, sxema=sxema, xi=0.0, xi_z=0.0, eps=1e-10, smax=60, manfiy_kesish=False)
    n = int(round(T / dt)); t0 = time.time()
    for _ in range(n):
        C = y.qadam(C, vx, vy, vz, dt, F_yuza=None, w_d=0.0)
    ex = exact(t, X, Y, Z, T)
    w = t.yacheyka_hajmi()
    err = np.sqrt(np.sum((C - ex) ** 2 * w) / np.sum(ex ** 2 * w))
    peak = C.max() / ex.max()
    # effective horizontal spread
    m = np.sum(C * w); xc = np.sum(C * w * X) / m
    sx_num = np.sqrt(np.sum(C * w * (X - xc) ** 2) / m)
    return dict(N=N, M=M, L=L, dt=dt, sxema=sxema, err=float(err), peak=float(peak), sx_num=float(sx_num),
                sx_ex=float(np.sqrt(s0 ** 2 + 2 * Kh * T)), mass=float(m / np.sum(ex * w)), cpu=time.time() - t0, C=C)


out = dict(space=[], time=[])
for N in (32, 64, 128, 256):
    r = run(N, max(12, N * 3 // 8), 40, 30.0, "aniq"); r.pop("C")
    r["dx"] = Lx / N; out["space"].append(r); print(r, flush=True)
Nt = 64
ref = run(Nt, 24, 40, 15.0 / 4, "aniq")
for sx in ("aniq", "tezkor"):
    for dt in (480.0, 240.0, 120.0, 60.0):
        r = run(Nt, 24, 40, dt, sx)
        r["err_ref"] = float(np.sqrt(np.sum((r["C"] - ref["C"]) ** 2) / np.sum(ref["C"] ** 2))); r.pop("C")
        out["time"].append(r); print(r, flush=True)
json.dump(out, open(sys.argv[2], "w"), indent=1)
