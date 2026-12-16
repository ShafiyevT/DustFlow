import os, sys, datetime as dt, io, contextlib, time
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, R); sys.path.insert(0, os.path.join(R, "ivbob_hisob"))
import umumiy as U
from s01_kesh import kesh
E = os.path.join(U.MALUMOT, "era5", "era5land_2025-05-15_2025-05-19.nc")
V = [dt.datetime(2025, 5, 15) + dt.timedelta(hours=h) for h in range(120)]
t0 = time.time()
with contextlib.redirect_stdout(io.StringIO()):
    kesh(V, E)
print("ok", sum(os.path.exists(U.kesh_fayl(v)) for v in V), round(time.time() - t0))
