"""Timing of a whole-detector difference image, for the estimates in remote_search_plan.md. Not a search: nothing is kept but times.
Stages: read (S3 + decompress), resample (cubic, WCS on a 32 px grid), kernel (7x7 + constant on 8x8 tiles, 3 clipping passes), detect.
Usage: python 89_dia_timing.py REF_FILESET NEW_FILESET [WORKERS]   (WORKERS > 1: also runs that many at once, for throughput)
"""
import io, os, sys, time
for v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ[v] = '1'
import numpy as np, requests, roman_datamodels as rdm
from scipy.ndimage import map_coordinates, zoom, gaussian_filter, maximum_filter
U = 'https://stpubdata.s3.amazonaws.com/roman/public/1054/L2/'; N = 4088; K = 3
def read(fs, t):
    a = time.time(); L = f'{os.environ.get("IMG", "/nonexistent")}/{fs}_cal.asdf'; b = open(L, 'rb').read() if os.path.exists(L) else requests.get(U + fs + '_cal.asdf', timeout=600).content; t['download'] = t.get('download', 0) + time.time() - a; t['MB'] = t.get('MB', 0) + len(b) / 1e6; a = time.time()
    with rdm.open(io.BytesIO(b)) as m: d = np.asarray(m.data, 'f4').copy(); q = (np.asarray(m.dq) & 1) > 0; w = m.meta.wcs
    t['open'] = t.get('open', 0) + time.time() - a; return d, q, w
def pair(a):
    ref, new = a; t = {}; t0 = time.time(); A, qa, wa = read(ref, t); B, qb, wb = read(new, t); s = time.time()
    g = np.append(np.arange(0, N - 1, 32), N - 1).astype(float); X, Y = np.meshgrid(g, g); r, d = wa(X.ravel(), Y.ravel(), with_bounding_box=False); x, y = wb.invert(r, d, with_bounding_box=False)
    from scipy.interpolate import RectBivariateSpline as S; i = np.arange(N, dtype=float); xb = S(g, g, np.reshape(x, X.shape))(i, i).astype('f4'); yb = S(g, g, np.reshape(y, X.shape))(i, i).astype('f4')
    fill = np.nanmedian(B); bad = ~np.isfinite(B) | qb; C = map_coordinates(np.where(np.isfinite(B), B, fill), [yb, xb], order=3, cval=np.nan, output='f4') - fill; bad = (map_coordinates(bad.astype('f4'), [yb, xb], order=1, cval=1) > .01) | qa | ~np.isfinite(A) | ~np.isfinite(C); A = np.where(np.isfinite(A), A, np.nanmedian(A)); A = A - np.median(A); t['resample'] = time.time() - s; s = time.time()
    D = np.full((N, N), np.nan, 'f4'); T = 511; ov = 0; R = []
    for j in range(8):
        for i in range(8):
            y0, x0 = max(j * T, K), max(i * T, K); y1, x1 = min(j * T + T, N - K), min(i * T + T, N - K); ok = ~bad[y0:y1, x0:x1].ravel(); yv = C[y0:y1, x0:x1].ravel()
            if ok.sum() < 20000: continue
            ov += ok.sum(); M = np.stack([A[y0 + v:y1 + v, x0 + u:x1 + u].ravel() for v in range(-K, K + 1) for u in range(-K, K + 1)] + [np.ones(len(yv), 'f4')], 1); c = A[y0:y1, x0:x1].ravel(); ok &= c < np.percentile(c, 99.7); k = ok
            for _ in range(3):
                Q = M[k].astype('f8') if k.sum() < 4e4 else M[k][::3].astype('f8'); z = yv[k] if k.sum() < 4e4 else yv[k][::3]; co = np.linalg.solve(Q.T @ Q + 1e-6 * np.eye(50), Q.T @ z); e = yv - M @ co.astype('f4'); sg = 1.4826 * np.median(np.abs(e[k])); k = ok & (np.abs(e) < 5 * sg)
            R.append(sg); e = e / sg; e[bad[y0:y1, x0:x1].ravel()] = 0; D[y0:y1, x0:x1] = e.reshape(y1 - y0, -1)
    t['kernel'] = time.time() - s; s = time.time(); F = gaussian_filter(np.nan_to_num(D), .9); F /= 1.4826 * np.median(np.abs(F[F != 0])) if (F != 0).any() else 1; P = (np.abs(F) == maximum_filter(np.abs(F), 5)) & (np.abs(F) > 8); t['detect'] = time.time() - s; t['total'] = time.time() - t0
    t['overlap'] = ov / N ** 2; t['peaks'] = int(P.sum()); return t
if __name__ == '__main__':
    j = tuple(sys.argv[1:3]); t = pair(j); print({k: round(float(v), 2) for k, v in t.items()}, flush=True); n = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    if n > 1:
        import multiprocessing as mp; s = time.time()
        with mp.get_context('fork').Pool(n) as p: r = p.map(pair, [j] * n)
        w = time.time() - s; print(n, 'at once:', round(w, 1), 's wall,', round(w / n, 1), 's per pair;', {k: round(float(np.mean([q[k] for q in r])), 1) for k in r[0]})
