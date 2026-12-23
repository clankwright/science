"""Pilot of search 2: one Oct 19 detector in F213 and F184 against every overlapping Oct 7 image, with fakes and controls.
Runs: real, fake (changes put into the Oct 19 image), null (an Oct 7 image against the other Oct 7 images).
Fakes: 'star' = brightness change of a detected star, 0.2 to 2 mag, both signs, F213 15 to 21; 'empty' = new light at a random place.
Usage: python 91_pilot_pairs.py OUTDIR [realonly]
"""
import importlib.util, multiprocessing as mp, os, sys, time, traceback
s = importlib.util.spec_from_file_location('e', os.path.join(os.path.dirname(os.path.abspath(__file__)), '90_dia_engine.py')); e = importlib.util.module_from_spec(s); sys.modules['e'] = e; s.loader.exec_module(e)
import numpy as np, pandas as pd
O = sys.argv[1] if len(sys.argv) > 1 else '/tmp/pilot'; FULL = 'realonly' not in sys.argv          # realonly: the cost of a search pass, without fakes and null
A7 = ['015_0003_wfi18', '015_0003_wfi17', '028_0002_wfi07', '027_0001_wfi09', '015_0002_wfi16', '028_0001_wfi07', '016_0001_wfi18', '015_0001_wfi16', '028_0003_wfi09', '028_0003_wfi08']
NEW = {'F213': 'r0105405011001001015_0001_wfi16_f213', 'F184': 'r0105405011001003015_0001_wfi16_f184'}
REF = {'F213': [f'r0105403009001001{a}_f213' for a in A7], 'F184': [f'r0105403008001001{a}_f184' for a in A7]}
def fakes(I2, I1, n=1600, seed=1):
    """positions and flux changes, the same on the sky in both filters; I2 = F213, I1 = F184 (both with .stars)"""
    from scipy.spatial import cKDTree
    r = np.random.default_rng(seed); x, y, f, er, c = I2.stars; m = I2.zp - 2.5 * np.log10(f); xs, ys, fs, _, _ = I1.stars; ra, de = I2.w(x, y, with_bounding_box=False); X, Y = I1.w.invert(ra, de, with_bounding_box=False); T = cKDTree(np.c_[xs, ys]); d, j = T.query(np.c_[X, Y], distance_upper_bound=2); k = np.isfinite(d); off = np.median(np.c_[xs[j[k]] - X[k], ys[j[k]] - Y[k]], 0)
    d, j = T.query(np.c_[X, Y] + off, distance_upper_bound=.6); ok = np.isfinite(d) & (x > 20) & (y > 20) & (x < I2.d.shape[0] - 20) & (y < I2.d.shape[0] - 20); pick = []
    for a in np.arange(15, 21, .5): q = np.where(ok & (m >= a) & (m < a + .5))[0]; pick.append(r.choice(q, min(len(q), n // 12), replace=False))
    p = np.concatenate(pick); dm = r.choice([.2, .3, .5, 1, 2], len(p)) * r.choice([-1, 1], len(p)); g = 10 ** (-.4 * dm) - 1; A = pd.DataFrame(dict(kind='star', x213=x[p], y213=y[p], x184=xs[j[p]], y184=ys[j[p]], m213=m[p], dm=dm, f213=f[p] * g, f184=fs[j[p]] * g))
    k = ok & (np.abs(m - 18) < 1); col = np.median(fs[j[k]] / f[k]); q = n // 3; u, v = r.uniform(20, I2.d.shape[0] - 20, (2, q)); ra, de = I2.w(u, v, with_bounding_box=False); X, Y = I1.w.invert(ra, de, with_bounding_box=False); mm = r.uniform(17, 22, q); ff = 10 ** (-.4 * (mm - I2.zp))
    B = pd.DataFrame(dict(kind='empty', x213=u, y213=v, x184=X + off[0], y184=Y + off[1], m213=mm, dm=np.nan, f213=ff, f184=ff * col)); return pd.concat([A, B], ignore_index=True)
def one(a):
    """one reference against the (real, fake) new images already in G; returns arrays through files"""
    f, i, fs, run = a; t = {}
    try:
        T0 = time.time(); I = e.read(fs, t); s = time.time(); new = G[f, run[0]]; n = new.d.shape[0]; C = e.resample(I, new.w, n); t['resample'] = time.time() - s; s = time.time(); q = []
        for k in run: J = G[f, k]; q.append(e.subtract(J.d, J.v, J.bad, *C))
        t['subtract'] = time.time() - s; t['overlap'] = float((~q[0][3]).mean())
        for k, z in zip(run, q): np.savez(f'{O}/tmp/{f}_{k}_{i}.npz', D=z[0], V=z[1], M=z[2], B=z[3], vn=C[1])
        t['total'] = time.time() - T0; return dict(filt=f, ref=fs, **t)
    except Exception: return dict(filt=f, ref=fs, error=traceback.format_exc()[-400:])
def combine(a):
    f, k, nref = a; J = G[f, k]; n = J.d.shape[0]; s = time.time(); Z = [np.load(f'{O}/tmp/{f}_{k}_{i}.npz') for i in range(nref) if os.path.exists(f'{O}/tmp/{f}_{k}_{i}.npz')]; sw = np.zeros((n, n), 'f4'); D = sw * 0; M = sw * 0; cnt = np.zeros((n, n), 'i1'); per = []
    for z in Z:
        d, v, b, m = z['D'], z['V'], z['B'], z['M']; w = np.where(b, 0, 1 / np.maximum(v - J.v, .05 * v)).astype('f4'); D += w * d; M += w * m; sw += w; cnt += ~b; per.append((d, v, b))
    B = sw == 0; q = np.maximum(sw, 1e-20); D /= q; M /= q; V = np.where(B, 1, J.v + 1 / q).astype('f4'); V2, S, cal = e.noise(D, V, M, B, J.P); x, y = e.peaks(np.where(B, 0, S), 5.5)
    fl, xc, yc, er, chi, good = e.fit(D, V2, B, J.P, x, y); ra, de = J.w(xc, yc, with_bounding_box=False); mod = e.fit(M, V2, B, J.P, x, y, it=0)[0]; w = e.stamps(S, x, y, 3); sg = np.sign(S[y, x])
    T = pd.DataFrame(dict(filt=f, run=k, x=xc, y=yc, ix=x, iy=y, ra=ra, dec=de, sn=S[y, x], flux=fl, err=er, chi2=chi, good=good, nref=cnt[y, x], base=mod, opp=(-w * sg[:, None, None]).max((1, 2)) / np.abs(S[y, x]), move=np.hypot(xc - x, yc - y), zp=J.zp))
    # agreement of the separate references: smallest S/N in the sign of the detection
    lo = np.full(len(T), np.inf)
    for d, v, b in per: ok = ~b[y, x]; g = e.fit(d, np.maximum(V2, v), b, J.P, x, y, it=0); lo = np.where(ok, np.minimum(lo, g[0] * sg / g[3]), lo)
    T['lowref'] = lo; T.to_csv(f'{O}/det_{f}_{k}.csv', index=False); np.savez_compressed(f'{O}/cal_{f}_{k}.npz', c1=cal[0], c2=cal[1])
    return f, k, len(T), round(float((~B).mean()), 3), round(e.sig(S[~B][::50]), 3), round(time.time() - s, 1)
def load(a):
    k, fs = a; t = {}; I = e.read(fs, t); I.P = e.epsf(I); I.stars = e.starlist(I); return k, I, t
if __name__ == '__main__':
    os.makedirs(f'{O}/tmp', exist_ok=True); T0 = time.time(); c = mp.get_context('fork'); G = {}; NULL = 4
    with c.Pool(4) as p:
        for k, I, t in p.imap_unordered(load, [((f, 'real'), NEW[f]) for f in NEW] + [((f, 'null'), REF[f][NULL]) for f in NEW if FULL]): G[k] = I; print(k, 'zp', round(I.zp, 3), 'stars', len(I.stars[0]), 'psf stars', I.npsf, 'gain', round(I.gain, 5), {a: round(b, 1) for a, b in t.items()}, flush=True)
    F = fakes(G['F213', 'real'], G['F184', 'real']); import copy
    for f, n in (('F213', '213'), ('F184', '184')): J = copy.copy(G[f, 'real']); J.d, J.v = J.d.copy(), J.v.copy(); F['in' + n] = e.inject(J, F['x' + n].values, F['y' + n].values, F['f' + n].values, np.random.default_rng(int(n))); G[f, 'fake'] = J
    F.to_csv(f'{O}/fakes.csv', index=False); print('loaded and faked', round(time.time() - T0), 's', flush=True)
    jobs = [(f, i, r, ('real', 'fake')[:1 + FULL]) for f in NEW for i, r in enumerate(REF[f])] + [(f, i, r, ('null',)) for f in NEW for i, r in enumerate(REF[f]) if FULL and i != NULL]
    with c.Pool(8) as p:
        L = []
        for r in p.imap_unordered(one, jobs): L.append(r); print({a: (round(b, 2) if isinstance(b, float) else b) for a, b in r.items()}, flush=True)
    pd.DataFrame(L).to_csv(f'{O}/pairs.csv', index=False); print('pairs done', round(time.time() - T0), 's', flush=True)
    with c.Pool(3) as p:
        for r in p.imap_unordered(combine, [(f, k, 10) for f in NEW for k in ('real', 'fake', 'null')[:1 + 2 * FULL]]): print(r, flush=True)
    import shutil; shutil.rmtree(f'{O}/tmp'); print('all done', round(time.time() - T0), 's', flush=True)
