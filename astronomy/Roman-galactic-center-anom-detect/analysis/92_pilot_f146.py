"""Pilot of search 1: all 35 usable F146 frames (Sep 29-30, 5.7 h, 10 visits) of one detector, searched for short brightenings.
Each frame is resampled to the first frame's grid; reference = median of all; reference subtracted from each frame (engine 90);
for every pixel the mean of 1 to 4 neighboring visits is compared with the rest; peaks get a 35-point light curve and a
point-lens fit against constant and parabola. Fakes: point-lens events on detected stars put into the raw frames
(tE 0.3 to 10 h, u0 0.01 to 1, magnification capped for source radius rho). Controls: the same cuts on sign-flipped light
curves and on light curves with the visits shuffled.
Usage: python 92_pilot_f146.py real|fake OUTDIR      (then: python 92_pilot_f146.py fit OUTDIR)
"""
import importlib.util, multiprocessing as mp, os, sys, time
s = importlib.util.spec_from_file_location('e', os.path.join(os.path.dirname(os.path.abspath(__file__)), '90_dia_engine.py')); e = importlib.util.module_from_spec(s); sys.modules['e'] = e; s.loader.exec_module(e)
import numpy as np, pandas as pd
MODE, O = sys.argv[1], sys.argv[2]; P0 = 'r0105402002001'; DET = os.environ.get('DET', 'wfi06')
VIS = [(f'{P0}{v}', n) for v, n in [('002001', 5), ('002007', 5), ('002013', 5), ('002019', 5), ('002025', 5), ('003001', 2), ('003007', 2), ('003013', 2), ('003019', 2), ('003025', 2)]]
FS = [f'{v}_{i + 1:04d}_{DET}_f146' for v, n in VIS for i in range(n)]; VI = np.array([k for k, (v, n) in enumerate(VIS) for _ in range(n)])
START = [0, 47.177, 94.187, 141.281, 188.411, 235.389, 256.811, 278.166, 299.464, 320.621]      # visit start, minutes from the first frame
T = np.array([START[k] + 1.3677 * i for k, (v, n) in enumerate(VIS) for i in range(n)]) / 60     # hours
def mag(t0, tE, u0, rho, t=T): u = np.sqrt(np.square(u0) + ((t - t0) / tE) ** 2); return np.minimum((u ** 2 + 2) / u / np.sqrt(u ** 2 + 4), np.sqrt(1 + 4 / np.square(rho)))
def frame(k):
    t = {}; a = time.time(); I = e.read(FS[k], t); s = time.time(); n = I.d.shape[0]
    if MODE == 'fake':
        I.P = e.epsf(I); F = Q; x, y = I.w.invert(F.ra.values, F.dec.values, with_bounding_box=False); A = np.array([mag(*r)[k] for r in F[['t0', 'tE', 'u0', 'rho']].values]); e.inject(I, np.asarray(x), np.asarray(y), F.flux.values * (A - 1), np.random.default_rng(k))
    d, v, b = e.resample(I, W0, n); np.save(f'{O}/tmp/d{k}.npy', d); np.save(f'{O}/tmp/v{k}.npy', v); np.save(f'{O}/tmp/b{k}.npy', b); t['work'] = time.time() - s; t['total'] = time.time() - a; return k, I.zp, t
WIN = [(a, a + L) for L in (1, 2, 3, 4) for a in range(0, 11 - L)]
def strip(j, h=512, pad=16):
    s0 = time.time(); n = 4088; lo, hi = max(j * h - pad, 0), min((j + 1) * h + pad, n); L = lambda c, k: np.load(f'{O}/tmp/{c}{k}.npy', mmap_mode='r')[lo:hi]; m = len(FS)
    d = np.stack([L('d', k) for k in range(m)]); b = np.stack([L('b', k) for k in range(m)]); vm = np.mean([L('v', k) for k in range(m)], 0); d[b] = np.nan
    with np.errstate(all='ignore'):
        import warnings; warnings.simplefilter('ignore'); ref = np.concatenate([np.nanmedian(d[:, a:a + 64], 0) for a in range(0, hi - lo, 64)])
    good = (~b).sum(0); bR = (good < 12) | ~np.isfinite(ref); ref = np.where(bR, 0, ref).astype('f4'); vR = (1.57 * vm / np.maximum(good, 1)).astype('f4'); nv = len(VIS); N = np.zeros((m, hi - lo, n), 'f4'); W = N * 0; G = 0
    for k in range(m):
        D, V, M, B = e.subtract(np.where(b[k], 0, d[k]), np.asarray(L('v', k)), b[k], ref, vR, bR); Vc, S, _ = e.noise(D, V, M, B, PSF); w = e.mfilter(D, Vc, B, PSF)[1]; w[e.maximum_filter(B, 3)] = 0; N[k] = S * np.sqrt(w); W[k] = w; G = np.maximum(G, e.rough(M) / np.sqrt(V))
    del d; Nv = np.stack([N[VI == a].sum(0) for a in range(nv)]); Wv = np.stack([W[VI == a].sum(0) for a in range(nv)]); g = e.maximum_filter(G, 3); fac = []
    for a in range(nv):                                                    # frames of one visit share their dither, so their errors do not average down fully
        z = Wv[a] <= 0; mean = Nv.sum(0) / np.maximum(Wv.sum(0), 1e-20); r = (Nv[a] / np.maximum(Wv[a], 1e-20) - mean) * np.sqrt(Wv[a]); f = np.maximum(e.rescale(r, g, z)[0], 1); q = VI == a; N[q] /= f ** 2; W[q] /= f ** 2; Nv[a] /= f ** 2; Wv[a] /= f ** 2; fac.append(float(np.median(f)))
    NT, WT = Nv.sum(0), Wv.sum(0); best = np.zeros_like(NT); low = best * 0; wb = np.zeros(NT.shape, 'i1'); wl = wb * 0
    for i, (p, q) in enumerate(WIN):
        a, c = Nv[p:q].sum(0), Wv[p:q].sum(0); o = WT - c; ok = (c > 0) & (o > .3 * WT); z = np.where(ok, (a / np.maximum(c, 1e-20) - (NT - a) / np.maximum(o, 1e-20)) / np.sqrt(1 / np.maximum(c, 1e-20) + 1 / np.maximum(o, 1e-20)), 0); u = z > best; best[u] = z[u]; wb[u] = i; u = -z > low; low[u] = -z[u]; wl[u] = i
    out = []; cal = [e.sig(((Nv[a] / np.maximum(Wv[a], 1e-20)) * np.sqrt(Wv[a]))[Wv[a] > 0][::50]) for a in range(nv)]
    for sg, Z, w in ((1, best, wb), (-1, low, wl)):
        x, y = e.peaks(Z, 7); k = (y + lo >= j * h) & (y + lo < (j + 1) * h); x, y = x[k], y[k]; Fk = N[:, y, x] / np.maximum(W[:, y, x], 1e-20); Ek = 1 / np.sqrt(np.maximum(W[:, y, x], 1e-20)); Fk[W[:, y, x] <= 0] = np.nan; bf = e.fit(ref, vR, bR, PSF, x, y, const=True, it=0)[0]
        t = pd.DataFrame(dict(sign=sg, x=x, y=y + lo, S=Z[y, x], win=w[y, x], base=bf, nfr=(W[:, y, x] > 0).sum(0), rough=g[y, x])); out.append(pd.concat([t, pd.DataFrame(Fk.T, columns=[f'f{i}' for i in range(m)]), pd.DataFrame(Ek.T, columns=[f'e{i}' for i in range(m)])], axis=1))
    return j, pd.concat(out), dict(sec=time.time() - s0, visit_factor=np.round(np.median(fac), 2), scatter=np.round(np.median(cal), 2), usable=round(float((WT > 0).mean()), 3))

# ---------- light-curve fits
t0s = np.arange(-1, 7, .1); tEs = np.geomspace(.1, 12, 14); u0s = np.array([.01, .05, .1, .2, .35, .5, .75, 1.])
TP = np.array([(a, b, c) for a in t0s for b in tEs for c in u0s]); TM = np.array([mag(a, b, c, .01) - 1 for a, b, c in TP]); TM /= TM.max(1, keepdims=True)
def lcfit(F, E):
    """chi2 of constant, parabola and best point-lens curve (positive source flux), for each row"""
    o = []
    for f, s in zip(F, E):
        k = np.isfinite(f); w = 1 / s[k] ** 2; y = f[k]; W = w.sum(); m = (w * y).sum() / W; r = y - m; c0 = (w * r * r).sum(); X = np.vander((T[k] - 2.7) / 2.7, 3); H = (X.T * w) @ X; c2 = c0 - (X.T @ (w * r)) @ np.linalg.solve(H + 1e-12 * np.trace(H) * np.eye(3), X.T @ (w * r))
        A = TM[:, k]; am = A @ w / W; cov = A @ (w * r); var = (A ** 2) @ w - am ** 2 * W; g = np.where((cov > 0) & (var > 1e-9 * W), cov ** 2 / np.maximum(var, 1e-20), 0); i = int(g.argmax()); amp = cov[i] / max(var[i], 1e-20); mod = amp * (A[i] - am[i])
        z = (A[i] * amp) ; on = z > .1 * amp; vs = np.unique(VI[k][on & (r - r[~on].mean() if (~on).any() else r) .astype(bool)]) if on.any() else []; out = ~on; base = ((w * (y - (m + mod)) ** 2)[out]).sum() / max(out.sum() - 1, 1)
        sn = (y - (m - amp * am[i])) * np.sqrt(w); hv = sum((sn[VI[k] == v].sum() / np.sqrt((VI[k] == v).sum())) > 3 for v in np.unique(VI[k][on])); hf = int(((sn > 2.5) & on).sum())
        o.append((c0, c2, c0 - g[i], *TP[i], amp, m - amp * am[i], k.sum(), hv, hf, len(np.unique(VI[k][z < .2 * amp])), base))
    return pd.DataFrame(o, columns='c_const c_par c_lens t0 tE u0 amp f0 n nvis nhi nbase chi_base'.split())
def select(t):
    dof = t.n - 5; good = t.c_lens < .05 * t.c_const           # the template grid is coarse: a strong event leaves some misfit, so 95% explained also counts
    return (t.c_const - t.c_lens > 100) & (t.c_par - t.c_lens > 40) & ((t.c_lens / dof < 2.5) | good) & (t.nhi >= 4) & (t.nvis >= 1) & (t.nbase >= 2) & ((t.chi_base < 3) | good) & (t.t0 > -.2) & (t.t0 < 5.7)
if __name__ == '__main__':
    fc = [f'f{i}' for i in range(35)]; ec = [f'e{i}' for i in range(35)]
    if MODE == 'fit':
        r = np.random.default_rng(0)
        for m in ('real', 'fake'):
            if not os.path.exists(f'{O}/lc_{m}.csv'): continue
            d = pd.read_csv(f'{O}/lc_{m}.csv').reset_index(drop=True); d = d[(d.nfr >= 25)].reset_index(drop=True); res = []
            for kind in ('real', 'flipped', 'shuffled') if m == 'real' else ('real',):
                q = d[d.sign == (-1 if kind == 'flipped' else 1)].reset_index(drop=True); F, E = q[fc].values * (-1.0 if kind == 'flipped' else 1.0), q[ec].values.copy()
                if kind == 'shuffled':
                    for i in range(len(F)): pm = np.r_[r.permutation(5), 5 + r.permutation(5)]; ix = np.concatenate([np.where(VI == a)[0] for a in pm]); F[i], E[i] = F[i][ix], E[i][ix]
                t = pd.concat([q[['x', 'y', 'S', 'win', 'base', 'rough']], lcfit(F, E)], axis=1); t.insert(0, 'kind', kind); t['ok'] = select(t); res.append(t); print(m, kind, 'peaks', len(t), 'pass', int(t.ok.sum()), flush=True)
            pd.concat(res).to_csv(f'{O}/fit_{m}.csv', index=False)
        sys.exit()
    os.makedirs(f'{O}/tmp', exist_ok=True); T0 = time.time(); I0 = e.read(FS[0]); I0.P = PSF = e.epsf(I0); W0 = I0.w; zp = I0.zp; I0.stars = e.starlist(I0)
    x, y, f, er, c = I0.stars; m = zp - 2.5 * np.log10(f); print('zp', round(zp, 3), 'stars', len(f), 'mag 5,50,95%', np.percentile(m, [5, 50, 95]).round(2), 'psf stars', I0.npsf, round(time.time() - T0), 's', flush=True)
    if MODE == 'fake':
        r = np.random.default_rng(3); inside = (x > 20) & (y > 20) & (x < 4068) & (y < 4068); p = np.concatenate([r.choice(q, min(len(q), 130), replace=False) for a in np.arange(16, 23.5, .5) for q in [np.where(inside & (m >= a) & (m < a + .5))[0]] if len(q)]); n = len(p); ra, de = W0(x[p], y[p], with_bounding_box=False)
        Q = pd.DataFrame(dict(x=x[p], y=y[p], ra=ra, dec=de, m146=m[p], flux=f[p], t0=r.uniform(0, 5.4, n), tE=np.exp(r.uniform(np.log(.3), np.log(10), n)), u0=r.uniform(.01, 1, n), rho=r.choice([.01, .1, .5], n))); Q.to_csv(f'{O}/fakes146.csv', index=False)
    c = mp.get_context('fork')
    with c.Pool(8) as p: R = [q for q in p.imap_unordered(frame, range(35))]
    print('frames', round(time.time() - T0), 's; per frame', {a: round(np.mean([q[2][a] for q in R]), 1) for a in R[0][2]}, 'zp spread', round(np.ptp([q[1] for q in R]), 4), flush=True); L = []
    with c.Pool(int(os.environ.get('STRIPS', 4))) as p:
        for j, d, i in p.imap_unordered(strip, range(8)): L.append(d); print('strip', j, 'peaks +', int((d.sign > 0).sum()), '-', int((d.sign < 0).sum()), i, flush=True)
    pd.concat(L).to_csv(f'{O}/lc_{MODE}.csv', index=False); import shutil; shutil.rmtree(f'{O}/tmp'); print(MODE, 'done', round(time.time() - T0), 's', flush=True)
