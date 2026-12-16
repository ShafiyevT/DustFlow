import json, pickle, sys, numpy as np
import os
K = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out_k") + os.sep
SC = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
J = lambda n: json.load(open(K + n + ".json")); P = lambda n: pickle.load(open(K + n + ".pkl", "rb"))
base = J("K72"); bb = base["b48"]; A = P("K72")["ort"]; a = A.sum(0)[1:-1, 1:-1]
i, j = base["ij"]["bukhara"]
rows = [dict(name="five", d=None, ws=None, dep=bb["Q_cho"] / bb["Q_em"] * 100, ex=bb["Q_chiq"] / bb["Q_em"] * 100,
             air=bb["Q"] / bb["Q_em"] * 100, scav=bb["Q_yut"] / bb["Q_em"] * 100, clip=bb["kesilgan"] / bb["Q_em"] * 100,
             res=bb["nisbiy"], C48=a.mean() * SC, med=0, p90=0, bux=0, depratio=1.0)]
out = {}
for d in ["2.5", "4.47", "10", "20", "25.5", "40"]:
    try:
        r = J("S1_d" + d)
    except FileNotFoundError:
        continue
    b = r["balans"]; c = P("S1_d" + d)["ort"].sum(0)[1:-1, 1:-1]
    m = a > 1.0; rel = (c[m] - a[m]) / a[m] * 100
    bux = (P("S1_d" + d)["ort"].sum(0)[i, j] / A.sum(0)[i, j] - 1) * 100
    rows.append(dict(name="S1", d=float(d), ws=r["w_s"][0] * 100, dep=b["Q_cho"] / b["Q_em"] * 100, ex=b["Q_chiq"] / b["Q_em"] * 100,
                     air=b["Q"] / b["Q_em"] * 100, scav=b["Q_yut"] / b["Q_em"] * 100, clip=b["kesilgan"] / b["Q_em"] * 100,
                     res=b["nisbiy"], C48=c.mean() * SC, med=float(np.median(rel)), p90=float(np.percentile(rel, 90)),
                     p10=float(np.percentile(rel, 10)), bux=float(bux), depratio=bb["Q_cho"] / b["Q_cho"]))
for r in rows:
    print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()})
json.dump(rows, open(K + "taqqos.json", "w"), indent=1)
