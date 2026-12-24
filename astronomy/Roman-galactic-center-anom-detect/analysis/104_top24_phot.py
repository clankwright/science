"""Crowded-field photometry of the 24 strongest open brightenings (+3 known candidates) on all dates, from the cutouts of 103.
Star list: peaks of the Oct 19 F213 image, two passes (second on the residual), plus the target. In every image all stars within RAD px are
fitted together: fixed sky positions (one common shift per image), that image's own PSF, and a bilinear background on 40 px nodes.
Output out/top24/phot/<tid>.csv: sid (0 = target), fs, plan, filt, t, m, em, dist, bad.   Usage: 104_top24_phot.py [WORKERS] [tids]"""
import importlib.util, os, sys, warnings, multiprocessing as mp
for v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ[v] = '1'
import numpy as np, pandas as pd
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
s = importlib.util.spec_from_file_location('e', 'analysis/90_dia_engine.py'); e = importlib.util.module_from_spec(s); s.loader.exec_module(e); e.NMIN = 12
RAD, R = 110, e.R; J = pd.read_csv('out/top24/jobs.csv'); T = pd.read_csv('out/top24/targets.csv').set_index('n'); warnings.filterwarnings('ignore')
def load(tid, fs):
    z = np.load(f'out/.cache/top24/{tid}_{fs}.npz'); I = e.Img(); I.fs = fs; I.d = z['d'].astype('f4'); dq = z['dq']; I.zp = float(z['zp']); I.x, I.y = float(z['x']), float(z['y'])
    I.bad = ((dq & 1) > 0) | ~np.isfinite(I.d) | e.binary_dilation((dq & 2) > 0, iterations=2); I.sat = (dq & 2) > 0
    I.sky = float(np.percentile(I.d[~I.bad], 20)); I.d = np.where(np.isfinite(I.d), I.d, I.sky) - I.sky
    h = (I.d[1:, 1:] - I.d[:-1, :-1])[~(I.bad[1:, 1:] | I.bad[:-1, :-1])]; I.v0 = (np.percentile(np.abs(h), 30) / .385 / 2 ** .5) ** 2; I.v = I.v0 + .006 * np.clip(I.d, 0, None) + (.02 * np.clip(I.d, 0, None)) ** 2; I.v = I.v.astype('f4'); I.gain = .006
    X, Y = np.meshgrid(z['g'], z['g']); a = T.loc[tid]; u = (z['ra'].ravel() - a.ra) * np.cos(np.radians(a.dec)) * 3600; w = (z['dec'].ravel() - a.dec) * 3600; P = lambda p, q: np.stack([p ** i * q ** j for i in range(4) for j in range(4 - i)], 1)
    cx = np.linalg.lstsq(P(u / 20, w / 20), X.ravel(), rcond=None)[0]; cy = np.linalg.lstsq(P(u / 20, w / 20), Y.ravel(), rcond=None)[0]; I.px = lambda p, q: (P(p / 20, q / 20) @ cx, P(p / 20, q / 20) @ cy)
    k = P((X.ravel() - 200) / 200, (Y.ravel() - 200) / 200); ca = np.linalg.lstsq(k, u, rcond=None)[0]; cb = np.linalg.lstsq(k, w, rcond=None)[0]; I.sk = lambda p, q: (P((p - 200) / 200, (q - 200) / 200) @ ca, P((p - 200) / 200, (q - 200) / 200) @ cb)
    I.P = e.epsf(I); return I
def joint(I, x, y):
    """all-star linear fit; returns flux, error and the residual image"""
    n = I.d.shape[0]; k = np.where((np.hypot(x - I.x, y - I.y) < RAD) & (x > R + 1) & (y > R + 1) & (x < n - R - 2) & (y < n - R - 2))[0]; ix, iy = np.rint(x[k]).astype(int), np.rint(y[k]).astype(int)
    p = e.psf_at(I.P, x[k] - ix, y[k] - iy); g = np.arange(-R, R + 1); yy = (iy[:, None, None] + g[None, :, None]) + 0 * p.astype(int); xx = (ix[:, None, None] + g[None, None, :]) + 0 * p.astype(int); pix = (yy * n + xx).ravel(); col = np.repeat(np.arange(len(k)), p[0].size)
    use = np.zeros(n * n, bool); use[pix] = True; use &= ~I.bad.ravel(); q = np.where(use)[0]; qy, qx = np.divmod(q, n); S = 40; m = n // S + 2; fx, fy = qx / S, qy / S; jx, jy = fx.astype(int), fy.astype(int); fx, fy = fx - jx, fy - jy; row = np.arange(len(q))
    B = [((1 - fx) * (1 - fy), jy * m + jx), (fx * (1 - fy), jy * m + jx + 1), ((1 - fx) * fy, (jy + 1) * m + jx), (fx * fy, (jy + 1) * m + jx + 1)]; inv = np.full(n * n, -1); inv[q] = row; g_ = inv[pix] >= 0; N = len(k) + m * m
    A = coo_matrix((np.r_[p.ravel()[g_], np.concatenate([b[0] for b in B])], (np.r_[inv[pix][g_], np.tile(row, 4)], np.r_[col[g_], np.concatenate([b[1] + len(k) for b in B])])), (len(q), N)).tocsc()
    w = 1 / I.v.ravel()[q]; H = (A.T @ A.multiply(w[:, None])).tocsc(); H = H + coo_matrix((np.full(N, 1e-7 * H.diagonal().max()), (np.arange(N), np.arange(N))), (N, N)).tocsc(); c = spsolve(H, A.T @ (w * I.d.ravel()[q])); r = I.d.ravel()[q] - A @ c
    er = 1 / np.sqrt(np.maximum(H.diagonal()[:len(k)], 1e-30)); f = np.full(len(x), np.nan); ef = f.copy(); f[k] = c[:len(k)]; ef[k] = er; res = np.zeros(n * n, 'f4'); res[q] = r; bd = np.full(len(x), np.nan); b = e.stamps(I.bad, ix, iy, 2).mean((1, 2)); bd[k] = b; return f, ef, res.reshape(n, n), bd
def star(tid):
    o = f'out/top24/phot/{tid}.csv'
    if os.path.exists(o): return tid, 'kept'
    q = J[J.tid == tid].sort_values(['plan', 'filt', 't']); m = q[(q.plan == 5) & (q.filt == 'F213')].iloc[0]; I = load(tid, m.fs); near = lambda x, y: (x > R + 1) & (y > R + 1) & (x < 399 - R) & (y < 399 - R) & (np.hypot(x - I.x, y - I.y) < RAD + 12)
    x, y = e.peaks(np.where(I.bad, 0, I.d), 8 * np.sqrt(I.v0), 3); k = near(x, y); x, y = x[k], y[k]; _, xc, yc, *_ = e.fit(I.d, I.v, I.bad, I.P, x, y, r=1, const=True); g = np.hypot(xc - x, yc - y) < 1; x, y = np.where(g, xc, x), np.where(g, yc, y)
    f, ef, res, _ = joint(I, x, y); S, _ = e.mfilter(res, I.v, I.bad, I.P); x2, y2 = e.peaks(np.where(S > 0, S, 0), 7, 3); k = near(x2, y2) & (np.min(np.hypot(x2[:, None] - x, y2[:, None] - y), 1) > 1.3) if len(x2) else []; x, y = np.r_[x, x2[k]], np.r_[y, y2[k]]
    d = np.hypot(x - I.x, y - I.y); i = int(d.argmin())
    if d[i] < 1: x[[0, i]], y[[0, i]] = x[[i, 0]], y[[i, 0]]                  # target first
    else: x, y = np.r_[I.x, x], np.r_[I.y, y]
    u, w = I.sk(x, y); f0, *_ = joint(I, x, y); br = np.argsort(-np.nan_to_num(f0))[:150]; out = []
    for j in q.itertuples():
        try:
            K = load(tid, j.fs); X, Y = K.px(u, w); sx = sy = 0
            for _ in range(2):
                ix, iy = np.rint(X[br] + sx).astype(int), np.rint(Y[br] + sy).astype(int); ok = (ix > R) & (iy > R) & (ix < 400 - R) & (iy < 400 - R); fl, a, b, er, ch, gd = e.fit(K.d, K.v, K.bad, K.P, ix[ok], iy[ok], const=True); z = (gd > .95) & (fl > 20 * er); sx, sy = float(np.median((a - X[br][ok])[z])), float(np.median((b - Y[br][ok])[z]))
            fl, er, res, bd = joint(K, X + sx, Y + sy); out.append(pd.DataFrame(dict(sid=np.arange(len(u)), fs=j.fs, plan=j.plan, filt=j.filt, t=j.t, f=fl * 10 ** (-.4 * (K.zp - 25)), ef=er * 10 ** (-.4 * (K.zp - 25)), dist=np.hypot(u, w), bad=bd, sx=sx, sy=sy)))
        except Exception as x_: print('FAIL', tid, j.fs, type(x_).__name__, str(x_)[:120], flush=True)
    pd.concat(out).dropna(subset=['f']).to_csv(o + '.tmp', index=False, float_format='%.6g'); os.replace(o + '.tmp', o); return tid, len(u), len(out), len(q)
if __name__ == '__main__':
    os.makedirs('out/top24/phot', exist_ok=True); ids = [int(a) for a in sys.argv[2:]] or list(T.index)
    ids = [t for t in ids if sum(not os.path.exists(f'out/.cache/top24/{t}_{f}.npz') for f in J.fs[J.tid == t]) <= 1]; print(len(ids), 'stars complete', flush=True)
    with mp.Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 5) as p:
        for r in p.imap_unordered(star, ids): print(r, flush=True)
