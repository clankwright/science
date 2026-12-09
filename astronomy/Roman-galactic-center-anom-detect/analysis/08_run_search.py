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
    t3f = f'{W}/tracklets_{tag}_third.csv'
    if os.path.exists(t3f + '.done'):
        T3 = pd.read_csv(t3f)
    else:
        T3 = tk.third_fast(P, plan, filt) if len(P) else pd.DataFrame()
        T3.to_csv(t3f, index=False); open(t3f + '.done', 'w').write(str(len(T3)))
    if len(T3):
        P = P.join(T3.groupby('idx').sig3.max().rename('sig3_max'))
    print(f'{tag}: third-exposure check done', flush=True)
    if len(P):
        # cosmic-ray test from our own L1 jump detection, on candidates that matter:
        # confirmed in a third exposure, or with no third exposure available
        s3_ = P['sig3_max'] if 'sig3_max' in P else pd.Series(np.nan, index=P.index)
        need = P[s3_.isna() | (s3_ > 5)]
        print(f'{tag}: jump check on {len(need)} of {len(P)} tracklets', flush=True)
        Jc = jp.jump_check_fast(need)
        P = P.join(Jc[['jump_int1', 'jump_sig1', 'jump_int2', 'jump_sig2', 'cr_like']])
        P['cr_like'] = jp.cr_rule(P).fillna(False).astype(bool) & P.jump_int1.notna()
    s3 = P['sig3_max'] if 'sig3_max' in P else pd.Series(np.nan, index=P.index)
    print(f'{tag}: raw {len(R)}, passed {len(P)} (known {(P.known != "").sum()}), '
          f'with third exposure {s3.notna().sum()}, third confirmed >5 sigma {(s3 > 5).sum()} '
          f'(known {((s3 > 5) & (P.known != "")).sum()}), unknown confirmed {((s3 > 5) & (P.known == "")).sum()}, '
          f'unknown without third {(s3.isna() & (P.known == "")).sum()}; cosmic-ray-like: known {(P.get("cr_like", False) & (P.known != "")).sum()}, '
          f'unknown {(P.get("cr_like", False) & (P.known == "")).sum()}; unknown surviving (not CR-like, third ok or absent) '
          f'{((P.known == "") & ~P.get("cr_like", False).astype(bool) & ~(s3 <= 5)).sum()}, {(time.time() - t0) / 60:.0f} min', flush=True)
    P.to_csv(final); open(final + '.done', 'w').write(str(len(P)))
print('SEARCH DONE', flush=True)
