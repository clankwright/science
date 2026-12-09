# Full moving-object search: pair tracklets -> vetoes -> forced photometry -> third-exposure check.
# Run detached on the Nexus:  nohup python run_search.py > run_search.log 2>&1 &
# Every stage saves to disk; rerunning resumes from checkpoints and skips finished stages.
import sys, os, time, warnings; sys.path.insert(0, '/home/jovyan/work/roman_gc')
warnings.filterwarnings('ignore')
import pandas as pd, numpy as np
import tracklets_v2 as tk
import jumps as jp
W = '/home/jovyan/work/roman_gc'
for plan, filt in [(3, 'F062'), (4, 'F106'), (4, 'F129')]:
    t0 = time.time(); tag = f'plan{plan}_{filt}'
    final = f'{W}/tracklets_{tag}_final.csv'
    if os.path.exists(final + '.done'):
        print(f'{tag}: already finished', flush=True); continue
    raw = f'{W}/tracklets_{tag}.csv'
    if os.path.exists(raw + '.done'):
        R = pd.read_csv(raw); print(f'{tag}: reusing {len(R)} tracklets', flush=True)
    else:
        R = tk.run(plan, filt); open(raw + '.done', 'w').write(str(len(R)))
    vetted = f'{W}/tracklets_{tag}_vetted.csv'
    if os.path.exists(vetted + '.done'):
        V = pd.read_csv(vetted, index_col=0); V['known'] = V.known.fillna('')
    else:
        logf = f'{W}/run_search.log'
        redo = [l.split()[2] for l in open(logf) if 'pair failed' in l and tag.split('_')[1].lower() in l] if os.path.exists(logf) else []
        V = tk.vet(R, ckpt=f'{W}/ckpt/vet_{tag}', redo_f1=redo)
        V = tk.score(V, plan) if len(V) else V
        V.to_csv(vetted); open(vetted + '.done', 'w').write(str(len(V)))
    P = V[V.passed] if len(V) else V
    T3 = tk.third(P, plan, filt) if len(P) else pd.DataFrame()
    T3.to_csv(f'{W}/tracklets_{tag}_third.csv', index=False)
    if len(T3):
        P = P.join(T3.groupby('idx').sig3.max().rename('sig3_max'))
    if len(P):
        P = jp.jump_check(P, tk.calimg)      # cosmic-ray test from our own L1 jump detection
    s3 = P['sig3_max'] if 'sig3_max' in P else pd.Series(np.nan, index=P.index)
    print(f'{tag}: raw {len(R)}, passed {len(P)} (known {(P.known != "").sum()}), '
          f'with third exposure {s3.notna().sum()}, third confirmed >5 sigma {(s3 > 5).sum()} '
          f'(known {((s3 > 5) & (P.known != "")).sum()}), unknown confirmed {((s3 > 5) & (P.known == "")).sum()}, '
          f'unknown without third {(s3.isna() & (P.known == "")).sum()}; cosmic-ray-like: known {(P.get("cr_like", False) & (P.known != "")).sum()}, '
          f'unknown {(P.get("cr_like", False) & (P.known == "")).sum()}; unknown surviving (not CR-like, third ok or absent) '
          f'{((P.known == "") & ~P.get("cr_like", False).astype(bool) & ~(s3 <= 5)).sum()}, {(time.time() - t0) / 60:.0f} min', flush=True)
    P.to_csv(final); open(final + '.done', 'w').write(str(len(P)))
print('SEARCH DONE', flush=True)
