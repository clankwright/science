"""Search 2, full run: every Oct 19 detector in F213 and F184 against all overlapping Oct 7 images (engine 90, method of 91).
One job = one detector position, both filters. Each job writes its own files under OUT, renamed into place when complete, so a
restart skips finished jobs. Every 12th job also gets fakes and a same-night control (column `check` of jobs.csv).
OUT/<job>_pairs.csv : positions with S/N > 6 in both filters within 0.05", every cut's input kept (cuts are applied later, in 96)
OUT/<job>_stamps.npz : 41x41 px new image, matched Oct 7 model and difference for S/N > 8, chi2 < 1.5 (real run only)
OUT/<job>_fakes.csv, <job>_info.json : fakes with what was found; counts, times, errors
Usage: python 95_full_pairs.py jobs            (local: makes data/pilot/jobs95.csv from the footprints)
       python 95_full_pairs.py run JOBS OUT [HOURS] [WORKERS]
       python 95_full_pairs.py one JOBS OUT JOB
"""
import importlib.util, json, multiprocessing as mp, os, sys, time, traceback, warnings
for v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ[v] = '1'      # before numpy: one CPU per worker
import numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__))
def lod(n, k): s = importlib.util.spec_from_file_location(k, f'{H}/{n}'); m = importlib.util.module_from_spec(s); sys.modules[k] = m; s.loader.exec_module(m); return m
FL = ('F213', 'F184')
def make_jobs(path):
    from matplotlib.path import Path
    E = pd.read_csv('out/vet4/vet61/exposures.csv'); q = lambda p: np.array(p.split(), float).reshape(-1, 2); E['c'] = [q(p).mean(0) for p in E.poly]; g = np.linspace(.01, .99, 21); u, v = [a.ravel() for a in np.meshgrid(g, g)]
    def refs(r, f):
        a = E[(E.plan == 3) & (E.filt == f)]; c = np.stack(a.c.values); k = np.hypot((c[:, 0] - r.c[0]) * np.cos(np.radians(r.c[1])), c[:, 1] - r.c[1]) < .2; P = q(r.poly); T = np.outer((1 - u) * (1 - v), P[0]) + np.outer(u * (1 - v), P[1]) + np.outer(u * v, P[2]) + np.outer((1 - u) * v, P[3]); z = [(Path(q(p)).contains_points(T).mean(), fs) for p, fs in zip(a.poly[k], a.fs[k])]; z = sorted([x for x in z if x[0] > .01])[::-1]; return '|'.join(x[1] for x in z), sum(x[0] for x in z)
    A = E[(E.plan == 5) & (E.filt == 'F213')]; B = E[(E.plan == 5) & (E.filt == 'F184')]; cb = np.stack(B.c.values); o = []
    for r in A.itertuples():
        d = np.hypot((cb[:, 0] - r.c[0]) * np.cos(np.radians(r.c[1])), cb[:, 1] - r.c[1]) * 3600; i = int(d.argmin())
        if d[i] > 60: print('no F184 partner', r.fs); continue
        b = B.iloc[i]; x, cx = refs(r, 'F213'); y, cy = refs(b, 'F184')
        if x and y: o.append(dict(ra=r.c[0], dec=r.c[1], new213=r.fs, new184=b.fs, ref213=x, ref184=y, cover=round(cx, 2), poly=r.poly))
        else: print('no reference', r.fs)
    o = pd.DataFrame(o); o['gc'] = np.hypot((o.ra - 266.4168) * np.cos(np.radians(29)), o.dec + 29.0078); o = o.sort_values('gc').reset_index(drop=True); o.insert(0, 'job', o.index); o['check'] = o.job % 12 == 6; o.to_csv(path, index=False); print(len(o), 'jobs; cover', o.cover.describe().round(2).to_dict()); return o

def lim(sn, c): return c + (.015 * np.abs(sn)) ** 2                   # shape limit: a 1-2% error of the PSF model must not reject the strongest changes
def stack(J, per):
    """weighted mean of the differences from all references, as 91.combine"""
    e = E; n = J.d.shape[0]; sw = np.zeros((n, n), 'f4'); D = sw * 0; M = sw * 0; cnt = np.zeros((n, n), 'i1')
    for d, v, m, b in per: w = np.where(b, 0, 1 / np.maximum(np.maximum(v - J.v, .05 * v), 1e-20)).astype('f4'); D += w * d; M += w * m; sw += w; cnt += ~b
    B = sw == 0; q = np.maximum(sw, 1e-20); D /= q; M /= q; D[B] = 0; M[B] = 0; V = np.where(B, 1, J.v + 1 / q).astype('f4'); V2, S, _ = e.noise(D, V, M, B, J.P); x, y = e.peaks(np.where(B, 0, S), 6)
    fl, xc, yc, er, chi, good = e.fit(D, V2, B, J.P, x, y); ra, de = J.w(xc, yc, with_bounding_box=False); mod = e.fit(M, V2, B, J.P, x, y, it=0)[0]; w = e.stamps(S, x, y, 3); sg = np.sign(S[y, x])
    T = pd.DataFrame(dict(x=xc, y=yc, ra=ra, dec=de, sn=S[y, x], flux=fl, err=er, chi2=chi, good=good, nref=cnt[y, x], base=mod, opp=(-w * sg[:, None, None]).max((1, 2)) / np.abs(S[y, x]), move=np.hypot(xc - x, yc - y), zp=J.zp)); lo = np.full(len(T), np.inf)
    for d, v, m, b in per: ok = ~b[y, x]; g = e.fit(d, np.maximum(V2, v), b, J.P, x, y, it=0); lo = np.where(ok, np.minimum(lo, g[0] * sg / g[3]), lo)
    T['lowref'] = lo; T = T[(T.sn.abs() > 6) & (T.good > .85) & (T.chi2 < lim(T.sn, 3)) & (T.opp < .6) & (T.move < 1.2) & (np.sign(T.flux) == np.sign(T.sn)) & (T.lowref > 2)].reset_index(drop=True); return T, M, D, float((~B).mean())
def match(a, b, dec):
    from scipy.spatial import cKDTree
    if len(a) < 1 or len(b) < 1: return pd.DataFrame(), np.zeros(2)
    c = np.cos(np.radians(dec)); xy = lambda d: np.c_[(d.ra - a.ra.iloc[0]) * c * 3600, (d.dec - a.dec.iloc[0]) * 3600]; A, B = xy(a), xy(b); T = cKDTree(B); fr = np.zeros(2)
    for q in (.1, .06):
        d, j = T.query(A + fr, distance_upper_bound=q); k = np.isfinite(d)
        if k.sum() > 5: fr = fr + np.median(B[j[k]] - (A + fr)[k], 0)
    if np.hypot(*fr) > .04: fr = np.zeros(2)                             # few true matches: the median of chance matches wanders (real offsets are under 0.01")
    d, j = T.query(A + fr, distance_upper_bound=.05); k = np.isfinite(d); m = pd.concat([a[k].reset_index(drop=True), b.iloc[j[k]].reset_index(drop=True).add_suffix('_2')], axis=1); m['sep'] = d[k]; return m, fr
def job(r, OUT, check=None):
    import copy; t0 = time.time(); e = E; warnings.filterwarnings('ignore'); check = r.check if check is None else check; info = dict(job=int(r.job), errors=[]); new, G = {}, {}; tab = {}; pic = {}
    for f in FL:
        J = e.read(getattr(r, 'new' + f[1:])); J.P = e.epsf(J); info['npsf' + f] = J.npsf
        if check: J.stars = e.starlist(J)
        G[f, 'real'] = J
    if check:
        F = P91.fakes(G['F213', 'real'], G['F184', 'real'], seed=1 + int(r.job))
        for f in FL: J = copy.copy(G[f, 'real']); J.d, J.v = J.d.copy(), J.v.copy(); F['in' + f[1:]] = e.inject(J, F['x' + f[1:]].values, F['y' + f[1:]].values, F['f' + f[1:]].values, np.random.default_rng(int(f[1:]) + int(r.job))); G[f, 'fake'] = J
    for f in FL:
        per = {k: [] for k in ('real', 'fake', 'null')}; names = getattr(r, 'ref' + f[1:]).split('|'); J = G[f, 'real']; N = None
        for i, fs in enumerate(names):                                  # largest overlap first; the first one doubles as the same-night 'new' image
            try: I = e.read(fs)
            except Exception as x: info['errors'].append(f'{fs}: {x!r}'[:200]); continue
            C = e.resample(I, J.w, J.d.shape[0]); per['real'].append(e.subtract(J.d, J.v, J.bad, *C))
            if check:
                q = G[f, 'fake']; per['fake'].append(e.subtract(q.d, q.v, q.bad, *C))
                if N is None: N = I; N.P = e.epsf(N); G[f, 'null'] = N
                else: per['null'].append(e.subtract(N.d, N.v, N.bad, *e.resample(I, N.w, N.d.shape[0])))
        info['nref' + f] = len(per['real'])
        for k in per:
            if per[k]: T, M, D, cov = stack(G[f, k], per[k]); tab[f, k] = T; info[f'area_{f}_{k}'] = round(cov, 3); info[f'n_{f}_{k}'] = len(T)
            if k == 'real': pic[f] = (J.d, M, D)
    out = []
    for k in ('real', 'fake', 'null'):
        if ('F213', k) in tab and ('F184', k) in tab: m, fr = match(tab['F213', k], tab['F184', k], r.dec); m.insert(0, 'run', k); m.insert(0, 'job', r.job); out.append(m); info['offset_' + k] = fr.round(4).tolist()
    m = pd.concat(out, ignore_index=True)
    if check:
        from scipy.spatial import cKDTree
        for f in FL:
            for k in ('fake', 'real'): d = tab[f, k]; n = f[1:]; s, j = cKDTree(d[['x', 'y']].values).query(F[['x' + n, 'y' + n]].values, distance_upper_bound=.6); g = np.isfinite(s); jj = np.where(g, j, 0); F[f'sn{n}_{k}'] = np.where(g, d.sn.values[jj], 0); F[f'chi{n}_{k}'] = np.where(g, d.chi2.values[jj], np.nan)
        F.to_csv(f'{OUT}/{r.job}_fakes.csv', index=False, float_format='%.5g')
    q = m[(m.run == 'real') & (np.minimum(m.sn.abs(), m.sn_2.abs()) > 8) & (m.chi2 < lim(m.sn, 1.5)) & (m.chi2_2 < lim(m.sn_2, 1.5)) & (np.sign(m.sn) == np.sign(m.sn_2))]; st = np.full((len(q), 2, 3, 41, 41), np.nan, 'f4')
    for a, z in enumerate(q.itertuples()):
        for b, (f, x, y) in enumerate((('F213', z.x, z.y), ('F184', z.x_2, z.y_2))):
            x, y = int(round(x)), int(round(y)); n = pic[f][0].shape[0]; y0, y1, x0, x1 = max(y - 20, 0), min(y + 21, n), max(x - 20, 0), min(x + 21, n)
            for c in range(3): st[a, b, c, y0 - y + 20:y1 - y + 20, x0 - x + 20:x1 - x + 20] = pic[f][c][y0:y1, x0:x1]
    np.savez_compressed(f'{OUT}/{r.job}_stamps.npz', idx=q.index.values, st=st); m.round(6).to_csv(f'{OUT}/{r.job}_pairs.tmp', index=True, index_label='idx'); info['sec'] = round(time.time() - t0, 1); info['pairs'] = {k: int((m.run == k).sum()) for k in ('real', 'fake', 'null')}
    json.dump(info, open(f'{OUT}/{r.job}_info.json', 'w')); os.replace(f'{OUT}/{r.job}_pairs.tmp', f'{OUT}/{r.job}_pairs.csv'); return info        # the pairs file is written last: it marks the job as done
def safe(a):
    r, OUT = a
    try: return job(r, OUT)
    except Exception: s = traceback.format_exc()[-1500:]; open(f'{OUT}/{r.job}_error.txt', 'a').write(s + '\n---\n'); return dict(job=int(r.job), failed=s[-160:])
if __name__ == '__main__':
    if sys.argv[1] == 'jobs': make_jobs('data/pilot/jobs95.csv'); sys.exit()
    E = lod('90_dia_engine.py', 'e'); O_ = sys.argv; sys.argv = ['x', '/tmp/none']; P91 = lod('91_pilot_pairs.py', 'p91'); sys.argv = O_
    J = pd.read_csv(sys.argv[2]); OUT = sys.argv[3]; os.makedirs(OUT, exist_ok=True)
    if sys.argv[1] == 'one': print(json.dumps(job(next(J[J.job == int(sys.argv[4])].itertuples()), OUT, True)), flush=True); print('done'); sys.exit()
    hours = float(sys.argv[4]) if len(sys.argv) > 4 else 12; nw = int(sys.argv[5]) if len(sys.argv) > 5 else 8; T0 = time.time()
    todo = [r for r in J.itertuples(index=False) if not os.path.exists(f'{OUT}/{r.job}_pairs.csv') and not (os.path.exists(f'{OUT}/{r.job}_error.txt') and open(f'{OUT}/{r.job}_error.txt').read().count('---') >= 2)]; print(len(todo), 'jobs to do of', len(J), flush=True)
    from collections import namedtuple
    Row = namedtuple('Row', J.columns); globals()['Row'] = Row; todo = [Row(*r) for r in todo]
    with mp.get_context('fork').Pool(nw, maxtasksperchild=1) as p:
        for i, r in enumerate(p.imap_unordered(safe, [(r, OUT) for r in todo], chunksize=1)):
            print(i + 1, round((time.time() - T0) / 60, 1), 'min', {k: r[k] for k in ('job', 'sec', 'pairs', 'failed', 'errors') if r.get(k)}, flush=True)
            if (time.time() - T0) / 3600 > hours: print('time limit', flush=True); p.terminate(); break
    print('done', round((time.time() - T0) / 60, 1), 'min', flush=True)
