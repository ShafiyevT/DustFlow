# -*- coding: utf-8 -*-
"""Evaluation of a 72-h April 2025 run against stations and CAMS (same protocol as v3, end-of-hour labels).

    python rv/baho.py RUN [C_alpha_used]
Prints pooled and per-station statistics for the run as is and for the calibrated C_alpha,
the storm-day means, PM2.5/PM10 ratio and the CAMS spatial comparison. Writes out/baho_RUN.json.
"""
import os, sys, json, pickle, datetime as dt
import numpy as np, pandas as pd
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, R); sys.path.insert(0, os.path.join(R, "ivbob_hisob"))
import umumiy as U
from netCDF4 import Dataset, num2date
from dustflow.validatsiya import baho

run = sys.argv[1]; CA = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0075
OUT = os.path.join(R, "rv", sys.argv[3] if len(sys.argv) > 3 else "out_k")
J = json.load(open(os.path.join(OUT, f"{run}.json"))); P = pickle.load(open(os.path.join(OUT, f"{run}.pkl"), "rb"))
q = pd.DataFrame([dict(t=pd.Timestamp(r["vaqt"]), **{f"{s}_pm10": sum(v[:2]) for s, v in r["st"].items()},
                       **{f"{s}_pm25": v[0] for s, v in r["st"].items()}) for r in J["qator"]]).set_index("t")
SCALE = float(os.environ.get("SCALE", "1")); q = q * SCALE
d = pd.read_csv(U.STANSIYA_CSV); d["t"] = pd.to_datetime(d.vaqt_utc)
ds = Dataset(U.CAMS); clon = np.array(ds["longitude"][:]); clat = np.array(ds["latitude"][:])
T = pd.DatetimeIndex([dt.datetime(x.year, x.month, x.day, x.hour) for x in num2date(ds["valid_time"][:], ds["valid_time"].units)])
P10 = np.array(ds["pm10"][:]) * 1e9; P25 = np.array(ds["pm2p5"][:]) * 1e9
vaqt = pd.date_range("2025-04-28 03:00", "2025-04-30 21:00", freq="3h")
kun_w = [t for t in vaqt if pd.Timestamp("2025-04-28 19:00") <= t <= pd.Timestamp("2025-04-29 18:00")]
FB = lambda o, m: 2 * (o.mean() - m.mean()) / (o.mean() + m.mean())

O_all, M_all, C_all, stans, kun, ser = [], [], [], {}, {}, {}
for s, (nm, la, lo) in U.STANSIYA.items():
    ob = d[d.shahar == s].set_index("t").pm10
    fo = ob.loc[U.FON[0]:U.FON[1]].median()
    i = int(np.argmin(abs(clon - lo))); j = int(np.argmin(abs(clat - la)))
    c = pd.Series(P10[:, j, i], index=T); fc = c.loc[U.FON[0]:U.FON[1]].median()
    o = (ob - fo).reindex(vaqt); ce = (c - fc).reindex(vaqt); m = q[f"{s}_pm10"].reindex(vaqt)
    ok = o.notna() & m.notna()
    O_all.append(o[ok].values); M_all.append(m[ok].values); C_all.append(ce[ok].values)
    stans[s] = dict(fon=float(fo), fon_cams=float(fc), n=int(ok.sum()), model=baho(o[ok].values, m[ok].values),
                    CAMS=baho(o[ok].values, ce[ok].values))
    kun[s] = dict(obs=float(o.reindex(kun_w).mean()), model=float(m.reindex(kun_w).mean()), CAMS=float(ce.reindex(kun_w).mean()))
    ser[s] = dict(t=[str(x) for x in vaqt], obs=o.tolist(), model=m.tolist(), cams=ce.tolist(),
                  obs_h={str(k_): float(v_) for k_, v_ in (ob - fo).loc["2025-04-28 00:00":"2025-04-30 23:00"].items()},
                  model_h={str(k_): float(v_) for k_, v_ in q[f"{s}_pm10"].items()})
O = np.concatenate(O_all); M = np.concatenate(M_all); Cc = np.concatenate(C_all)
pool = dict(model=baho(O, M), CAMS=baho(O, Cc))
b = d[d.shahar == "bukhara"].set_index("t").loc["2025-04-28 19:00":"2025-04-29 18:00"]; rr = b.pm25 / b.pm10
ib = int(np.argmin(abs(clon - 64.4197))); jb = int(np.argmin(abs(clat - 39.7762)))
cs = pd.Series(P25[:, jb, ib] / P10[:, jb, ib], index=T).loc["2025-04-28 19:00":"2025-04-29 18:00"]
qq = q.loc["2025-04-28 19:00":"2025-04-29 18:00"]
nisbat = dict(obs_min=float(rr.min()), obs_max=float(rr.max()), obs_med=float(rr.median()),
              model=float(qq.bukhara_pm25.sum() / qq.bukhara_pm10.sum()), CAMS=float(cs.mean()))
# spatial comparison with CAMS excess at 29.04 09 UTC on CAMS 0.75 deg cells (interior cells only)
kt = list(T).index(U.CAMS_VAQT); ks = list(T).index(dt.datetime(2025, 4, 23, 9))
cams_ex = np.maximum(P10[kt] - P10[ks], 0)
t = U.tor(); lon, lat = U.lonlat(t); pm = P["cams"]["y"][:2].sum(0) * SCALE
Mo, Ob = [], []
for jj, la in enumerate(clat):
    for ii, lo in enumerate(clon):
        mi = (abs(lon - lo) <= 0.375); mj = (abs(lat - la) <= 0.375)
        if mi.sum() < 3 or mj.sum() < 3:
            continue
        Mo.append(float(pm[np.ix_(mi, mj)].mean())); Ob.append(float(cams_ex[jj, ii]))
Mo, Ob = np.array(Mo), np.array(Ob)
fazo = dict(n=len(Mo), NMB=float((Mo.sum() - Ob.sum()) / Ob.sum() * 100),
            FAC2=float(np.mean((Mo / np.maximum(Ob, 1e-9) >= .5) & (Mo / np.maximum(Ob, 1e-9) <= 2))),
            r=float(np.corrcoef(Mo, Ob)[0, 1]))
# calibration: model linear in C_alpha
ks_ = np.linspace(0.1, 4, 3901)
fbs = np.array([FB(O, k * M) for k in ks_]); fbc = np.array([FB(Ob, k * Mo) for k in ks_])
k_s = ks_[np.argmin(abs(fbs))]; k_c = ks_[np.argmin(abs(fbc))]; k_o = ks_[np.argmin(np.maximum(abs(fbs), abs(fbc)))]
kal = dict(C_stations=float(k_s * CA * SCALE), C_cams=float(k_c * CA * SCALE), C_opt=float(k_o * CA * SCALE),
           maxFB_opt=float(max(abs(FB(O, k_o * M)), abs(FB(Ob, k_o * Mo)))))
res = dict(run=run, n=int(len(O)), pool=pool, stans=stans, kun=kun, nisbat=nisbat, fazo=fazo, kal=kal, ser=ser)
json.dump(res, open(os.path.join(OUT, f"baho_{run}{'_s' if SCALE != 1 else ''}.json"), "w"), indent=1, default=str)
print(f"{run}: n={len(O)}  pooled model r {pool['model']['r']:.2f} FAC2 {pool['model']['FAC2']:.2f} FB {pool['model']['FB']:+.2f} NMSE {pool['model']['NMSE']:.2f}"
      f" | CAMS r {pool['CAMS']['r']:.2f} FAC2 {pool['CAMS']['FAC2']:.2f} FB {pool['CAMS']['FB']:+.2f}")
for s in stans:
    print(f"  {s:8s} r {stans[s]['model']['r']:+.2f} (CAMS {stans[s]['CAMS']['r']:+.2f})  FB {stans[s]['model']['FB']:+.2f} (CAMS {stans[s]['CAMS']['FB']:+.2f})"
          f"  storm-day obs {kun[s]['obs']:.0f} model {kun[s]['model']:.0f} CAMS {kun[s]['CAMS']:.0f}")
print("  ratio", {k: round(v, 3) for k, v in nisbat.items()})
print("  CAMS spatial", {k: round(v, 2) for k, v in fazo.items()})
print("  calibration", kal)
