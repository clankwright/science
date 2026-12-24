"""Is there any public Roman image of the 24 stars outside the five dates used? Two searches of MAST, all programs:
  star  30' (the archive's limit) around each star, dates outside Sep 15 - Oct 20, then footprint test
  sky   every pointing (detector WFI01) by date window, then distance to the field centre < 1.6 deg (independent of the archive's cone)
Usage: 106_other_epochs.py star|sky   -> out/top24/epochs_<mode>.csv. Control: the same star query on Oct 19-20 must find images."""
import sys, time, warnings, numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
from astroquery.mast import MastMissions, conf
from matplotlib.path import Path
warnings.filterwarnings('ignore'); conf.timeout = 100; LIM = 40000
COLS = ['program', 'execution_plan', 'optical_element', 'detector', 'exposure_time', 'exposure_start_time', 'fileSetName', 's_region']
def q(a):
    nm, kw = a; t = time.time()
    for i in range(3):
        try: m = MastMissions(mission='roman'); d = (m.query_region if 'coordinates' in kw else m.query_criteria)(select_cols=COLS, limit=LIM, **kw); d = d.to_pandas() if d is not None and len(d) else pd.DataFrame(columns=COLS); return nm, d.astype({'exposure_start_time': str}), round(time.time() - t), ''
        except Exception as e: err = repr(e)[:150]; time.sleep(3)
    return nm, None, round(time.time() - t), err
poly = lambda s: np.array([float(x) for x in str(s).split() if x.replace('.', '').replace('-', '').replace('e', '').isdigit()]).reshape(-1, 2)
if __name__ == '__main__':
    T = pd.read_csv('data/full/top24_dates.csv'); T = T[T.n < 1000]; k = sys.argv[1]; out = []
    if k == 'star':
        W = [('late', '>2026-10-21'), ('early', '<2026-09-14'), ('control', '2026-10-19..2026-10-21')]
        Q = [((r.n, w), dict(coordinates=f'{r.ra} {r.dec}', radius=30, exposure_start_time=c)) for r in T.itertuples() for w, c in W if w != 'control' or r.n in (1, 3)]
    else:
        D = ['2026-08-01', '2026-09-15', '2026-10-01', '2026-10-21', '2026-11-01', '2026-11-11', '2026-11-21', '2026-12-01', '2026-12-11', '2026-12-31']; Q = [(f'{a}..{b}', dict(detector='WFI01', exposure_start_time=f'{a}..{b}')) for a, b in zip(D, D[1:])]
    with ThreadPoolExecutor(6) as x:
        for nm, d, s, e in x.map(q, Q):
            if d is None: print('FAILED', nm, e, flush=True); continue
            if k == 'star':
                r = T[T.n == nm[0]].iloc[0]; hit = [len(p := poly(z)) > 2 and Path(p).contains_point((r.ra, r.dec)) for z in d.s_region]; d['hit'] = hit; print(nm, len(d), 'rows,', sum(hit), 'cover the star', f'({s} s)', flush=True)
            else:
                c = np.array([poly(z).mean(0) if len(str(z)) > 20 else (np.nan, np.nan) for z in d.s_region]).reshape(-1, 2); d['dist'] = np.hypot((c[:, 0] - 266.7) * .875, c[:, 1] + 28.95); near = d[d.dist < 1.6]
                print(nm, len(d), 'LIMIT' if len(d) >= LIM else '', 'no footprint', int(np.isnan(c[:, 0]).sum()), '| near the field', len(near), near.groupby(['program', 'execution_plan', 'optical_element']).size().to_dict(), f'({s} s)', flush=True)
            out.append(d.assign(query=str(nm)))
    pd.concat(out).to_csv(f'out/top24/epochs_{k}.csv', index=False)
