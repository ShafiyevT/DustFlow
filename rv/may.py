# -*- coding: utf-8 -*-
"""Evaluation of the independent event of 16-18 May 2025 (frozen configuration, calibrated C_alpha).

    SCALE=1.521 python rv/may.py RUN
Same protocol as rv/baho.py: 3-hourly excess over the median of the preceding week (8-14 May),
CAMS EAC4 evaluated at the same stations. Writes out_k/may_RUN.json.
"""
import os, sys, json, datetime as dt
import numpy as np, pandas as pd
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, R); sys.path.insert(0, os.path.join(R, "ivbob_hisob"))
import umumiy as U
from netCDF4 import Dataset, num2date
from dustflow.validatsiya import baho

run = sys.argv[1]; OUT = os.path.join(R, "rv", "out_k")
SCALE = float(os.environ.get("SCALE", "1"))
J = json.load(open(os.path.join(OUT, f"{run}.json")))
q = pd.DataFrame([dict(t=pd.Timestamp(r["vaqt"]), **{f"{s}_pm10": sum(v[:2]) for s, v in r["st"].items()},
                       **{f"{s}_pm25": v[0] for s, v in r["st"].items()}) for r in J["qator"]]).set_index("t") * SCALE
d = pd.read_csv(U.STANSIYA_CSV); d["t"] = pd.to_datetime(d.vaqt_utc)
ds = Dataset(U.CAMS); clon = np.array(ds["longitude"][:]); clat = np.array(ds["latitude"][:])
T = pd.DatetimeIndex([dt.datetime(x.year, x.month, x.day, x.hour) for x in num2date(ds["valid_time"][:], ds["valid_time"].units)])
P10 = np.array(ds["pm10"][:]) * 1e9; P25 = np.array(ds["pm2p5"][:]) * 1e9
FON = ("2025-05-08 00:00", "2025-05-14 23:00")
t0 = q.index[0]; t1 = q.index[-1]
vaqt = pd.date_range(t0.ceil("3h"), t1, freq="3h")
kun_w = [t for t in vaqt if pd.Timestamp("2025-05-16 18:00") <= t <= pd.Timestamp("2025-05-17 18:00")]
O_all, M_all, C_all, stans, kun, ser = [], [], [], {}, {}, {}
for s, (nm, la, lo) in U.STANSIYA.items():
    ob = d[d.shahar == s].set_index("t").pm10.sort_index()
    fo = ob.loc[FON[0]:FON[1]].median()
    i = int(np.argmin(abs(clon - lo))); j = int(np.argmin(abs(clat - la)))
    c = pd.Series(P10[:, j, i], index=T); fc = c.loc[FON[0]:FON[1]].median()
    o = (ob - fo).reindex(vaqt); ce = (c - fc).reindex(vaqt); m = q[f"{s}_pm10"].reindex(vaqt)
    ok = o.notna() & m.notna() & ce.notna()
    O_all.append(o[ok].values); M_all.append(m[ok].values); C_all.append(ce[ok].values)
    oh = ob.loc[t0:t1]; mh = q[f"{s}_pm10"]
    stans[s] = dict(fon=float(fo), fon_cams=float(fc), n=int(ok.sum()), model=baho(o[ok].values, m[ok].values),
                    CAMS=baho(o[ok].values, ce[ok].values),
                    obs_max=float(oh.max()), obs_tmax=str(oh.idxmax()), mod_max=float(mh.max() + fo), mod_tmax=str(mh.idxmax()),
                    cams_max=float(c.loc[t0:t1].max()), cams_tmax=str(c.loc[t0:t1].idxmax()))
    kun[s] = dict(obs=float(o.reindex(kun_w).mean()), model=float(m.reindex(kun_w).mean()), CAMS=float(ce.reindex(kun_w).mean()))
    ser[s] = dict(obs_h={str(k): float(v) for k, v in oh.items()}, fon=float(fo),
                  model_h={str(k): float(v) for k, v in mh.items()},
                  cams={str(k): float(v) for k, v in c.loc[t0:t1].items()})
O = np.concatenate(O_all); M = np.concatenate(M_all); Cc = np.concatenate(C_all)
pool = dict(model=baho(O, M), CAMS=baho(O, Cc))
b = d[d.shahar == "bukhara"].set_index("t").sort_index().loc["2025-05-16 18:00":"2025-05-17 18:00"]; rr = (b.pm25 / b.pm10).dropna()
ib = int(np.argmin(abs(clon - 64.4197))); jb = int(np.argmin(abs(clat - 39.7762)))
cs = pd.Series(P25[:, jb, ib] / P10[:, jb, ib], index=T).loc["2025-05-16 18:00":"2025-05-17 18:00"]
qq = q.loc["2025-05-16 18:00":"2025-05-17 18:00"]
nisbat = dict(obs_min=float(rr.min()), obs_max=float(rr.max()), obs_med=float(rr.median()),
              model=float(qq.bukhara_pm25.sum() / qq.bukhara_pm10.sum()), CAMS=float(cs.mean()))
# shift test
sh = {}
for h in (-6, -3, 3, 6):
    Ms = []
    for s in U.STANSIYA:
        o = (d[d.shahar == s].set_index("t").pm10.sort_index() - stans[s]["fon"]).reindex(vaqt)
        m = q[f"{s}_pm10"].shift(h, freq="h").reindex(vaqt)
        ok = o.notna() & m.notna(); Ms.append((o[ok].values, m[ok].values))
    oo = np.concatenate([a for a, _ in Ms]); mm = np.concatenate([b_ for _, b_ in Ms])
    sh[h] = float(np.corrcoef(oo, mm)[0, 1])
res = dict(run=run, scale=SCALE, n=int(len(O)), pool=pool, stans=stans, kun=kun, nisbat=nisbat, shift=sh,
           b48=J["b48"], ser=ser)
json.dump(res, open(os.path.join(OUT, f"may_{run}.json"), "w"), indent=1, default=str)
print(f"{run}: n={len(O)}  model r {pool['model']['r']:.2f} FAC2 {pool['model']['FAC2']:.2f} FB {pool['model']['FB']:+.2f} NMSE {pool['model']['NMSE']:.2f}"
      f" | CAMS r {pool['CAMS']['r']:.2f} FAC2 {pool['CAMS']['FAC2']:.2f} FB {pool['CAMS']['FB']:+.2f} NMSE {pool['CAMS']['NMSE']:.2f}")
for s in stans:
    S = stans[s]
    print(f"  {s:8s} r {S['model']['r']:+.2f} (CAMS {S['CAMS']['r']:+.2f}) FB {S['model']['FB']:+.2f} (CAMS {S['CAMS']['FB']:+.2f})"
          f" day obs {kun[s]['obs']:.0f} mod {kun[s]['model']:.0f} CAMS {kun[s]['CAMS']:.0f} | max obs {S['obs_max']:.0f} {S['obs_tmax']}"
          f" mod {S['mod_max']:.0f} {S['mod_tmax']} CAMS {S['cams_max']:.0f} {S['cams_tmax']} fon {S['fon']:.0f}")
print("  ratio", {k: round(v, 3) for k, v in nisbat.items()}, "shift r", sh)
