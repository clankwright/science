# Full moving-object search: pair tracklets -> vetoes -> forced photometry -> third-exposure check.
import sys, importlib, time; sys.path.insert(0, '/home/jovyan/work/roman_gc')
import pandas as pd, numpy as np
import tracklets as tk; importlib.reload(tk)
for plan, filt in [(3, 'F062'), (4, 'F106'), (4, 'F129')]:
    t0 = time.time()
    V = tk.full(plan, filt)
    P = V[V.passed] if len(V) else V
    T3 = tk.third(P, plan, filt) if len(P) else pd.DataFrame()
    T3.to_csv(f'/home/jovyan/work/roman_gc/tracklets_plan{plan}_{filt}_third.csv', index=False)
    if len(T3):
        best = T3.groupby('idx').sig3.max()
        P = P.join(best.rename('sig3_max'))
    print(f'plan {plan} {filt}: passed {len(P)}, known {(P.known != "").sum()}, with third exposure {P.sig3_max.notna().sum() if "sig3_max" in P else 0}, '
          f'third confirmed (>5 sigma) {(P.get("sig3_max", pd.Series(dtype=float)) > 5).sum()} '
          f'[known {((P.get("sig3_max", pd.Series(dtype=float)) > 5) & (P.known != "")).sum()}] '
          f'in {(time.time() - t0) / 60:.0f} min', flush=True)
    P.to_csv(f'/home/jovyan/work/roman_gc/tracklets_plan{plan}_{filt}_final.csv', index=False)
print('SEARCH DONE', flush=True)
