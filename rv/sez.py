# -*- coding: utf-8 -*-
"""Extended one-at-a-time sensitivity (+-25 %) with the revised model.
29.04.2025 06-09 UTC, local emission; metrics at 09:00 UTC: domain-mean near-surface total and PM10
concentration, and dry deposition over the 3 h.
"""
import os, sys, json, copy, datetime as dt
import numpy as np
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, R); sys.path.insert(0, os.path.join(R, "ivbob_hisob"))
import umumiy as U
from dustflow.model import Model
import dustflow.model as MM
import dustflow.emission as E
from dustflow.velocity import relaksatsiya_vaqti, chokish_tezligi, stoks_tezligi, TezlikMaydoni

CH = [0.2e-6, 1.536e-6, 6.14e-6, 12.29e-6, 30.7e-6, 100e-6]
kesh = U.kesh_oqi(dt.datetime(2025, 4, 29, 6), 3)
ORIG = E.fraksiya_ulushlari
D0, S0, W0 = (1.5e-6, 6.7e-6, 45.0e-6), (1.7, 1.6, 1.5), (0.05, 0.40, 0.55)


def run(p=None, f=1.0):
    D, W = list(D0), list(W0)
    if p == "w_coarse":
        W[2] *= f; s = sum(W); W = [x / s for x in W]
    if p == "D_modes":
        D = [x * f for x in D]
    MM.emissiya_maydoni.__globals__["fraksiya_ulushlari"] = \
        lambda chegaralar, **kw: ORIG(chegaralar, D_mod=tuple(D), sigma=S0, ulush=tuple(W))
    kw = dict(chegaralar=CH, zichlik=2650.0, sirt_shart="umumiy", C_alpha=U.C_ALPHA, sxema="aniq", qarshilik="re", adveksiya="koren")
    if p == "C_alpha": kw["C_alpha"] *= f
    if p == "w_dt": kw["w_dt"] = 1e-3 * f
    if p == "K_h": kw["K_h"] = 1e3 * f
    if p == "rho_p": kw["zichlik"] = 2650.0 * f
    m = None
    for v, k in kesh:
        k = copy.deepcopy(k)
        if p in ("U10", "m_cl", "w", "A_ef", "z0", "lam", "eta"):
            setattr(k, p, getattr(k, p) * f)
        if m is None:
            t = U.tor(); t.eta = k.eta; t.He = t.Hz - t.eta
            m = Model(t, k, **kw)
            if p == "d_rep":
                m.d_ort = m.d_ort * f
                m.v_t = np.array([chokish_tezligi(d, r, qarshilik="re") for d, r in zip(m.d_ort, m.rho_p)])
                m.w_d = m.v_t + m.w_dt; m.w_bc = np.full(m.Nf, m.w_dt)
                m.tezliklar = [TezlikMaydoni(d, r, qarshilik="re") for d, r in zip(m.d_ort, m.rho_p)]
            if p == "K_z":
                _maj = m._majburlash
                def _m2(_maj=_maj, m=m):
                    _maj(); m.Kz = m.Kz * f
                m._majburlash = _m2; m._majburlash()
        else:
            m.majburlash_yangila(k)
        m.ishga_tushir(T=3600, dt=120.0, jim=True)
    y = m.C[:, 1:-1, 1:-1, 0] * 1e9
    b = m.massa_balansi()
    MM.emissiya_maydoni.__globals__["fraksiya_ulushlari"] = ORIG
    return dict(C=float(y.sum(0).mean()), PM10=float(y[:2].sum(0).mean()), dep=float(b["Q_cho"]), em=float(b["Q_em"]))


PAR = ["U10", "m_cl", "w", "A_ef", "C_alpha", "z0", "lam", "eta", "K_z", "K_h", "w_dt", "w_coarse", "D_modes",
       "d_rep", "rho_p"]
base = run(); print("base", base, flush=True)
out = dict(base=base, par={})
for p in PAR:
    r = {str(f): run(p, f) for f in (0.75, 1.25)}
    out["par"][p] = r
    S = {k: max(abs(r["0.75"][k] / base[k] - 1), abs(r["1.25"][k] / base[k] - 1)) / 0.25 for k in ("C", "PM10", "dep")}
    print(p, {k: f"{(r['0.75'][k]/base[k]-1)*100:+.1f}%/{(r['1.25'][k]/base[k]-1)*100:+.1f}%" for k in ("C", "PM10", "dep")},
          {k: round(v, 2) for k, v in S.items()}, flush=True)
json.dump(out, open(os.path.join(R, "rv", "out_k", "sez.json"), "w"), indent=1)
