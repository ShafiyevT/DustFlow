# -*- coding: utf-8 -*-
"""Revised CMES runs: 48-h April 2025 storm (or other event) with the corrected surface condition.

    python rv/boron.py NAME [key=value ...]

Keys (defaults = revised base configuration):
  ch      fraction bounds, geometric diameter, um, comma separated   (0.2,1.536,6.14,12.29,30.7,100)
  rho     particle density, kg/m3 (uniform)                          2650
  bc      umumiy | eski                                              umumiy
  ca      C_alpha                                                    0.0075
  kz      multiplier of Kz                                           1
  kh      horizontal diffusion coefficient                           1000
  wdt     turbulent deposition velocity                              0.001
  drag    re | stoks                                                 re
  modes   'D1,D2,D3;s1,s2,s3;w1,w2,w3' emitted size distribution     Alfaro defaults
  dsingle representative diameter (um) for a single-fraction run (overrides geometric mean)
  start   YYYYmmddHH                                                 2025042800
  hours   number of hours                                            48
  N,M     horizontal grid                                            60,60
  L       vertical levels                                            30
  dt      time step, s                                               120
  out     output directory                                           rv/out
Results: out/NAME.json (budget per fraction, hourly series at stations, 3-hourly station values per fraction)
         out/NAME.pkl  (48-h mean near-surface field per fraction, snapshot at 29.04 12 UTC)
"""
import os, sys, json, pickle, time, datetime as dt
import numpy as np
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, R); sys.path.insert(0, os.path.join(R, "ivbob_hisob"))
import umumiy as U
from dustflow.model import Model
from dustflow.grid import Tor
import dustflow.emission as E

name = sys.argv[1]
P = dict(ch="0.2,1.536,6.14,12.29,30.7,100", rho="2650", bc="umumiy", ca="0.0075", kz="1", kh="1000",
         wdt="0.001", drag="re", modes="", dsingle="", start="2025042800", hours="48", N="60", M="60",
         L="30", dt="120", out=os.path.join(R, "rv", "out"), adv="koren", wcap="", nest="")
for a in sys.argv[2:]:
    k, v = a.split("=", 1); P[k] = v
os.makedirs(P["out"], exist_ok=True)
ch = [float(x) * 1e-6 for x in P["ch"].split(",")]
start = dt.datetime.strptime(P["start"], "%Y%m%d%H"); H = int(P["hours"])
kesh = [pickle.load(open(U.kesh_fayl(start + dt.timedelta(hours=h)), "rb")) for h in range(H)]

if P["modes"]:
    D, S, W = [[float(x) for x in g.split(",")] for g in P["modes"].split(";")]
    _orig = E.fraksiya_ulushlari
    E.fraksiya_ulushlari = lambda chegaralar, **kw: _orig(chegaralar, D_mod=tuple(d * 1e-6 for d in D),
                                                          sigma=tuple(S), ulush=tuple(W))
    import dustflow.model as MM
    MM.emissiya_maydoni.__globals__["fraksiya_ulushlari"] = E.fraksiya_ulushlari

t = Tor(Lx=380e3, Ly=390e3, Hz=5000.0, N=int(P["N"]), M=int(P["M"]), L=int(P["L"]), beta_s=8.0)
k0 = kesh[0][1]
if t.N != 60 or t.M != 60:          # interpolate static and forcing fields to the finer grid
    from scipy.interpolate import RegularGridInterpolator
    t60 = U.tor()
    def rg(a):
        f = RegularGridInterpolator((t60.x, t60.y), a, method="linear")
        X, Y = np.meshgrid(t.x, t.y, indexing="ij")
        return f(np.stack([X.ravel(), Y.ravel()], -1)).reshape(X.shape)
    def remap(k):
        import copy
        k2 = copy.copy(k)
        for f_ in vars(k):
            a = getattr(k, f_)
            if isinstance(a, np.ndarray) and a.shape == (61, 61):
                setattr(k2, f_, rg(a))
        return k2
    kesh = [(v, remap(k)) for v, k in kesh]; k0 = kesh[0][1]
t.eta = k0.eta; t.He = t.Hz - t.eta
m = Model(t, k0, chegaralar=ch, zichlik=(None if P["rho"] == "old" else float(P["rho"])), sirt_shart=P["bc"], C_alpha=float(P["ca"]),
          K_h=float(P["kh"]), w_dt=float(P["wdt"]), sxema="aniq", qarshilik=P["drag"], adveksiya=P["adv"])
if P["dsingle"]:
    assert m.Nf == 1
    from dustflow.velocity import relaksatsiya_vaqti, chokish_tezligi, stoks_tezligi, TezlikMaydoni
    d = float(P["dsingle"]) * 1e-6; m.d_ort = np.array([d])
    m.tau = relaksatsiya_vaqti(m.d_ort, m.rho_p); m.w_g = stoks_tezligi(m.d_ort, m.rho_p)
    m.v_t = np.array([chokish_tezligi(d, m.rho_p[0], qarshilik=m.qarshilik)])
    m.w_d = m.v_t + m.w_dt
    m.w_bc = np.full(1, m.w_dt) if m.sirt_shart == "umumiy" else m.w_d
    m.tezliklar = [TezlikMaydoni(d, m.rho_p[0], qarshilik=m.qarshilik)]
kzm = float(P["kz"])
if kzm != 1.0:
    _maj = m._majburlash
    def _maj2():
        _maj(); m.Kz = m.Kz * kzm
    m._majburlash = _maj2; m._majburlash()

IJ = {s: U.ij(t, la, lo) if (t.N == 60) else
      (int(np.argmin(abs(U.LON0 + t.x / (111320 * U.COS) - lo))), int(np.argmin(abs(U.LAT0 + t.y / 110574 - la))))
      for s, (_, la, lo) in U.STANSIYA.items()}
ort = np.zeros((m.Nf,) + m.C.shape[1:3]); qator = []; snap = None; cams = None; b48 = None; f48 = None; t0 = time.time()
n48 = min(H, 48)
import copy as _cp
cb = None
if P["nest"] == "cams":
    from s02_boron import cams_chegara
    cb = cams_chegara(t)
for v, k in kesh:
    if P["wcap"] == "dry":            # diagnostic: surface moisture limited to the residual value w'
        k = _cp.copy(k); c = k.m_cl * 100.0; wp = 0.0014 * c ** 2 + 0.17 * c
        k.w = np.minimum(k.w, wp)
    m.majburlash_yangila(k)
    if cb is not None:
        m.Cb = [*cb(v), *([0.0] * (m.Nf - 2))]
    m.ishga_tushir(T=3600, dt=float(P["dt"]), jim=True)
    y = m.C[:, :, :, 0] * 1e9
    b = m.massa_balansi()
    te = v + dt.timedelta(hours=1)
    if len(qator) < n48:
        ort += y / n48
    if len(qator) == n48 - 1:
        b48 = {k_: float(x) for k_, x in b.items()}
        f48 = [dict(em=float(m.balans[i].Q_em), cho=float(m.balans[i].Q_cho), chiq=float(m.balans[i].Q_chiq),
                    yut=float(m.balans[i].Q_yut), havo=float(m.balans[i].massa(m.C[i]))) for i in range(m.Nf)]
    qator.append(dict(vaqt=(v + dt.timedelta(hours=1)).strftime("%Y-%m-%d %H:%M"),
                      yuza_ort=float(y.sum(0)[1:-1, 1:-1].mean()), Q=float(b["Q"]), Q_em=float(b["Q_em"]),
                      nisbiy=float(b["nisbiy"]), kes=float(b["kesilgan"]), cho=float(b["Q_cho"]),
                      chiq=float(b["Q_chiq"]), yut=float(b["Q_yut"]), qol=float(b["qoldiq"]),
                      E_h=float(np.sum(m.emis_info["F_tot"] * t.yuza_ogirligi()) * 3600 / 1000),
                      eroz=float(np.mean(m.emis_info["F_tot"][1:-1, 1:-1] > 0) * 100), U10max=float(k.U10.max()),
                      st={s: [float(y[f, i, j]) for f in range(m.Nf)] for s, (i, j) in IJ.items()}))
    if te == dt.datetime(2025, 4, 29, 9):
        cams = dict(y=y.copy())
    if te == dt.datetime(2025, 4, 29, 12):
        snap = dict(y=y.copy(), F=m.emis_info["F_tot"].copy(), us=m.emis_info["u_star"].copy(),
                    ut=m.emis_info["u_star_t"].copy(), U=m.U[:, :, 1].copy(), V=m.V[:, :, 1].copy())
b = m.massa_balansi()
res = dict(name=name, P=P, Nf=m.Nf, d=m.d_ort.tolist(), rho=m.rho_p.tolist(), w_s=m.v_t.tolist(),
           w_g=m.w_g.tolist(), tau=m.tau.tolist(), p=m.emis_info["ulushlar"].tolist(),
           balans={k_: float(x) for k_, x in b.items()},
           frak=[dict(em=float(m.balans[i].Q_em), cho=float(m.balans[i].Q_cho), chiq=float(m.balans[i].Q_chiq),
                      yut=float(m.balans[i].Q_yut), havo=float(m.balans[i].massa(m.C[i]))) for i in range(m.Nf)],
           b48=b48, f48=f48, top_C=[float(m.C[i][:, :, -1].max() * 1e9) for i in range(m.Nf)],
           qator=qator, ij=IJ, vaqt=time.time() - t0,
           iter=(float(np.mean(m.iteratsiyalar)), int(np.max(m.iteratsiyalar))) if m.iteratsiyalar else None,
           viter=[(float(np.mean(tz.iteratsiyalar)), int(np.max(tz.iteratsiyalar))) if tz.iteratsiyalar else None
                  for tz in getattr(m, "tezliklar", [])])
json.dump(res, open(os.path.join(P["out"], f"{name}.json"), "w"), indent=1)
pickle.dump(dict(ort=ort, snap=snap, cams=cams, eta=t.eta, x=t.x, y=t.y), open(os.path.join(P["out"], f"{name}.pkl"), "wb"))
print(f"{name}: em {b['Q_em']/1e6:.1f} kt dep {b['Q_cho']/b['Q_em']*100:.1f}% out {b['Q_chiq']/b['Q_em']*100:.1f}% "
      f"air {b['Q']/b['Q_em']*100:.1f}% scav {b['Q_yut']/b['Q_em']*100:.2f}% clip {b['kesilgan']/b['Q_em']*100:.2f}% "
      f"res {b['nisbiy']:.2f}%  {time.time()-t0:.0f}s", flush=True)
