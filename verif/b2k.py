import sys, json
sys.argv = [sys.argv[0], "..", sys.argv[1]] + sys.argv[2:]
import os
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "b2_puff.py")).read().split("out = dict(space=[]")[0]
src = src.replace("manfiy_kesish=False)", "manfiy_kesish=False, adveksiya=ADV)")
ADV = "koren"
exec(src)
Ns = [int(x) for x in sys.argv[3:]] or [32, 64, 128]
out = []
for N in Ns:
    r = run(N, max(12, N * 3 // 8), 40, 30.0, "aniq"); C = r.pop("C"); r["dx"] = Lx / N
    out.append(r); print(r, flush=True)
json.dump(out, open(sys.argv[2], "w"), indent=1)
