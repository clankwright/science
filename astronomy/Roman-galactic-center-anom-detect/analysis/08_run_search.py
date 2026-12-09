# Full moving-object search: pair tracklets -> vetoes -> forced photometry -> third-exposure check.
# Reuses a finished tracklet table (tracklets_plan{plan}_{filt}.csv with a .done marker) if present.
import sys, os, importlib, time; sys.path.insert(0, '/home/jovyan/work/roman_gc')
import pandas as pd, numpy as np
import tracklets_v2 as tk; importlib.reload(tk)
W = '/home/jovyan/work/roman_gc'
for plan, filt in [(3, 'F062'), (4, 'F106'), (4, 'F129')]:
    t0 = time.time()
    raw = f'{W}/tracklets_plan{plan}_{filt}.csv'
    if os.path.exists(raw + '.done'):
        R = pd.read_csv(raw); print(f'plan {plan} {filt}: reusing {len(R)} tracklets', flush=True)
    else:
        R = tk.run(plan, filt); open(raw + '.done', 'w').write(str(len(R)))
    V = tk.vet(R)
    V = tk.score(V, plan) if len(V) else V
    V.to_csv(f'{W}/tracklets_plan{plan}_{filt}_vetted.csv', index=False)
    P = V[V.passed] if len(V) else V
    T3 = tk.third(P, plan, filt) if len(P) else pd.DataFrame()
    T3.to_csv(f'{W}/tracklets_plan{plan}_{filt}_third.csv', index=False)
    if len(T3):
        P = P.join(T3.groupby('idx').sig3.max().rename('sig3_max'))
    s3 = P['sig3_max'] if 'sig3_max' in P else pd.Series(np.nan, index=P.index)
    print(f'plan {plan} {filt}: raw {len(R)}, passed {len(P)} (known {(P.known != "").sum()}), '
          f'with third exposure {s3.notna().sum()}, third confirmed >5 sigma {(s3 > 5).sum()} '
          f'(known {((s3 > 5) & (P.known != "")).sum()}), unknown confirmed {((s3 > 5) & (P.known == "")).sum()}, '
          f'unknown without third {(s3.isna() & (P.known == "")).sum()}, {(time.time() - t0) / 60:.0f} min', flush=True)
    P.to_csv(f'{W}/tracklets_plan{plan}_{filt}_final.csv', index=False)
print('SEARCH DONE', flush=True)
