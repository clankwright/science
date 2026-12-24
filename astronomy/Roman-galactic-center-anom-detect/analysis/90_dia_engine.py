"""Whole-detector difference-image engine for searches 1 and 2 of remote_search_plan.md (first used by the pilot, 91 and 92).
read -> (fakes) -> resample references onto the new image's own grid (cubic, both WCSs) -> 7x7 kernel + constant per tile ->
subtract -> noise map -> PSF-matched filter -> peaks of either sign -> PSF fit (position, flux, shape).
Noise: the images' err plane for both sides, times a factor measured from the residuals themselves as a function of the local
flux gradient (stars subtract worse than sky), once per pixel and once more after the matched filter.
Fake stars use an empirical 4x oversampled PSF of the image they are put in, with Poisson noise.
"""
import io, os, time
for v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ.setdefault(v, '1')
import numpy as np
from scipy.interpolate import RectBivariateSpline as RBS
from scipy.ndimage import correlate, map_coordinates, gaussian_filter, maximum_filter, minimum_filter, binary_dilation, median_filter
from scipy.signal import fftconvolve
U = 'https://stpubdata.s3.amazonaws.com/roman/public/1054/L2/'; K, R, OS = 3, 8, 4   # kernel half-width, PSF half-width (px), oversampling
NMIN = 30                                                               # fewest PSF stars accepted (104 lowers it for cutouts)
sig = lambda x: 1.4826 * float(np.median(np.abs(x - np.median(x)))) if len(x) else np.nan

class Img: pass
def read(fs, t=None):
    """data, variance, bad-pixel mask (flagged, or within 2 px of a saturated pixel), WCS, AB zero point for DN/s"""
    import requests, roman_datamodels as rdm
    t = {} if t is None else t; a = time.time()
    for k in range(4):
        try: q = requests.get(U + fs + '_cal.asdf', timeout=300); q.raise_for_status(); b = q.content; break
        except requests.RequestException:
            if k == 3: raise
            time.sleep(5)
    t['read'] = t.get('read', 0) + time.time() - a; t['MB'] = t.get('MB', 0) + len(b) / 1e6; I = Img()
    with rdm.open(io.BytesIO(b)) as m:
        I.d = np.array(m.data, 'f4'); I.v = np.array(m.err, 'f4') ** 2; dq = np.array(m.dq); I.w = m.meta.wcs; p = m.meta.photometry
        I.zp = -2.5 * np.log10(float(p.conversion_megajanskys) * float(p.pixel_area) * 1e6 / 3631)
    I.bad = ((dq & 1) > 0) | ~np.isfinite(I.d) | ~np.isfinite(I.v) | (I.v <= 0) | binary_dilation((dq & 2) > 0, iterations=2)
    I.sat = (dq & 2) > 0; I.fs = fs; prep(I); return I
def prep(I):
    I.sky = float(np.median(I.d[~I.bad])); I.d = np.where(I.bad & ~np.isfinite(I.d), I.sky, I.d) - I.sky; I.v = np.where(np.isfinite(I.v), I.v, 0)
    ok = ~I.bad; s = ok & (np.abs(I.d) < 3 * sig(I.d[ok][::50])); b = ok & (I.d > np.percentile(I.d[ok][::50], 98))
    I.v0 = float(np.median(I.v[s])); I.gain = max(float(np.median((I.v[b] - I.v0) / I.d[b])), 0)          # var = v0 + gain * flux

# ---------- stars and PSF
def psf_at(P, dx, dy, r=R):
    """PSF values on the pixels of a (2r+1)^2 stamp whose star sits at (dx, dy) from the central pixel; dx, dy arrays"""
    g = np.arange(-r, r + 1); dx, dy = np.atleast_1d(dx), np.atleast_1d(dy); n = len(dx); c = P.shape[0] // 2
    yy = (g[None, :, None] - dy[:, None, None]) * OS + c; xx = (g[None, None, :] - dx[:, None, None]) * OS + c; s = (n, 2 * r + 1, 2 * r + 1)
    return map_coordinates(P, [np.broadcast_to(yy, s), np.broadcast_to(xx, s)], order=3, mode='nearest')
def stamps(A, ix, iy, r): g = np.arange(-r, r + 1); return A[(iy[:, None] + g)[:, :, None], (ix[:, None] + g)[:, None, :]]
def fit(D, V, bad, P, ix, iy, r=2, const=False, it=2):
    """linearised PSF fit at integer pixels: flux, position (px), flux error, chi2 per pixel. Works for either sign."""
    ix, iy = ix.copy(), iy.copy(); d = stamps(D, ix, iy, r).astype('f8'); w = stamps(np.where(bad, 0, 1 / np.maximum(V, 1e-20)), ix, iy, r).astype('f8'); n = len(ix); dx = np.zeros(n); dy = np.zeros(n); h = .1
    for k in range(it + 1):
        p = psf_at(P, dx, dy, r); B = [p, (psf_at(P, dx + h, dy, r) - psf_at(P, dx - h, dy, r)) / 2 / h, (psf_at(P, dx, dy + h, r) - psf_at(P, dx, dy - h, r)) / 2 / h] + ([np.ones_like(p)] if const else [])
        if k == it: B = [B[0]] + B[3:]                                     # last pass: flux only at the fitted place
        X = np.stack([b.reshape(n, -1) for b in B], 2); W = w.reshape(n, -1, 1); y = d.reshape(n, -1, 1); H = np.einsum('nij,nik->njk', X * W, X); m = X.shape[2]
        H = H + np.eye(m) * (np.trace(H, axis1=1, axis2=2)[:, None, None] * 1e-9 + 1e-30); c = np.linalg.solve(H, np.einsum('nij,nik->njk', X * W, y))[:, :, 0]
        if k < it: q = np.where(c[:, 0] == 0, 1, c[:, 0]); dx = np.clip(dx + np.clip(c[:, 1] / q, -.6, .6), -1.5, 1.5); dy = np.clip(dy + np.clip(c[:, 2] / q, -.6, .6), -1.5, 1.5)
    e = np.sqrt(np.linalg.inv(H)[:, 0, 0]); res = y[:, :, 0] - np.einsum('nij,nj->ni', X, c); good = (w > 0).reshape(n, -1).sum(1)
    return c[:, 0], ix + dx, iy + dy, e, (res ** 2 * W[:, :, 0]).sum(1) / np.maximum(good - m, 1), good / d[0].size
def peaks(S, thr, size=5):
    m = np.abs(S); y, x = np.where((m == maximum_filter(m, size)) & (m > thr)); k = (x > R) & (y > R) & (x < S.shape[1] - R - 1) & (y < S.shape[0] - R - 1); return x[k], y[k]
def epsf(I, nmax=1500, passes=3):
    s = np.sqrt(I.v0); d = I.d; x, y = peaks(np.where(I.bad, 0, d), 60 * s, 7); f = d[y, x]
    near = maximum_filter(np.where(I.sat, 1e9, d), 13); ring = d.copy(); order = np.argsort(-f); x, y, f = x[order], y[order], f[order]
    b = stamps(I.bad, x, y, 5).any((1, 2)); k = ~b & (near[y, x] <= f * 1.0001); x, y = x[k][:6000], y[k][:6000]
    st = stamps(d, x, y, R).astype('f8'); g = np.arange(-R, R + 1); rr = np.hypot(*np.meshgrid(g, g)); bg = np.median(st[:, rr > 6.5], 1); st -= bg[:, None, None]
    pk = st[:, R, R]; q = st.copy(); q[:, rr < 3.5] = 0; k = (q.max((1, 2)) < .15 * pk); x, y, st = x[k][:nmax], y[k][:nmax], st[k][:nmax]; n = len(x)
    if n < NMIN: raise RuntimeError(f'{I.fs}: {n} PSF stars')
    w = np.exp(-rr ** 2 / 2 / 1.2 ** 2); z = np.clip(st, 0, None) * w; t = z.sum((1, 2)); dx = 1.8 * (z * g).sum((1, 2)) / t; dy = 1.8 * (z * g[:, None]).sum((1, 2)) / t; m = 2 * R * OS + 1; P = None
    fl = st[:, rr < 4.5].sum(1)
    for k in range(passes):
        u = np.rint((g[None, None, :] - dx[:, None, None]) * OS).astype(int) + R * OS; v = np.rint((g[None, :, None] - dy[:, None, None]) * OS).astype(int) + R * OS
        u, v = np.broadcast_arrays(u, v); o = ((u >= 0) & (u < m) & (v >= 0) & (v < m)).ravel(); key = (v * m + u).ravel()[o]; val = (st / fl[:, None, None]).ravel()[o]; o = np.lexsort((val, key)); key, val = key[o], val[o]
        a = np.searchsorted(key, np.arange(m * m)); e = np.searchsorted(key, np.arange(m * m), side='right'); P = np.where(e > a, val[np.minimum((a + np.maximum(e, 1) - 1) // 2, len(val) - 1)], 0).reshape(m, m)
        P = gaussian_filter(P, .7); c = np.hypot(*np.meshgrid(np.arange(m) - m // 2, np.arange(m) - m // 2)) / OS; P[c > R - .25] = 0; P /= P[c <= 4.5].sum() / OS ** 2
        r = 2; dd = st[:, R - r:R + r + 1, R - r:R + r + 1]; h = .1
        for _ in range(2):
            p = psf_at(P, dx, dy, r); px = (psf_at(P, dx + h, dy, r) - psf_at(P, dx - h, dy, r)) / 2 / h; py = (psf_at(P, dx, dy + h, r) - psf_at(P, dx, dy - h, r)) / 2 / h
            X = np.stack([p, px, py], 3).reshape(n, -1, 3); c3 = np.linalg.solve(np.einsum('nij,nik->njk', X, X) + 1e-12 * np.eye(3), np.einsum('nij,ni->nj', X, dd.reshape(n, -1))[:, :, None])[:, :, 0]; fl = c3[:, 0]; dx = np.clip(dx + np.clip(c3[:, 1] / fl, -.3, .3), -1, 1); dy = np.clip(dy + np.clip(c3[:, 2] / fl, -.3, .3), -1, 1)
        a = np.median(dx * 0); k2 = (fl > 0); x, y, st, dx, dy, fl = [q[k2] for q in (x, y, st, dx, dy, fl)]; n = len(x)
    I.npsf = n; return P
def starlist(I, thr=8):
    """stars of one image: x, y, flux, flux error, chi2; deblending only by peak finding"""
    S, _ = mfilter(I.d, I.v, I.bad, I.P); x, y = peaks(np.where(S > 0, S, 0), thr, 3); f, xc, yc, e, c, g = fit(I.d, I.v, I.bad, I.P, x, y, const=True); k = (f > 0) & (g > .9) & (np.hypot(xc - x, yc - y) < 1); return [q[k] for q in (xc, yc, f, e, c)]
def inject(I, x, y, f, rng):
    ix, iy = np.rint(x).astype(int), np.rint(y).astype(int); n = I.d.shape[0]; k = (ix > R) & (iy > R) & (ix < n - R - 1) & (iy < n - R - 1) & np.isfinite(f) & (f != 0)
    for a in np.array_split(np.where(k)[0], max(1, k.sum() // 500)):
        p = psf_at(I.P, x[a] - ix[a], y[a] - iy[a]) * f[a][:, None, None]; v = I.gain * np.abs(p); p = p + rng.normal(size=p.shape) * np.sqrt(v)
        for q, w, i, j in zip(p, v, ix[a], iy[a]): s = slice(j - R, j + R + 1), slice(i - R, i + R + 1); I.d[s] += q; I.v[s] += w
    return k

# ---------- differencing
def grid_to(wa, wb, n):
    """for every pixel of image a: its position in image b"""
    g = np.append(np.arange(0, n - 1, 32), n - 1).astype(float); X, Y = np.meshgrid(g, g); r, d = wa(X.ravel(), Y.ravel(), with_bounding_box=False); x, y = wb.invert(r, d, with_bounding_box=False); i = np.arange(n, dtype=float)
    return RBS(g, g, np.reshape(x, X.shape))(i, i).astype('f4'), RBS(g, g, np.reshape(y, X.shape))(i, i).astype('f4')
def resample(I, w, n):
    x, y = grid_to(w, I.w, n); c = [y, x]; d = map_coordinates(I.d, c, order=3, cval=0, output='f4'); v = map_coordinates(I.v, c, order=1, cval=0, output='f4')
    b = (map_coordinates(I.bad.astype('f4'), c, order=1, cval=1) > .01) | (v <= 0); return d, v, b
def subtract(d, v, bad, A, vA, bA, tile=511):
    """d - kernel(A), its variance, and the kernel-matched model; NaN-free, flagged pixels in the returned mask"""
    n0, n1 = d.shape; D = np.zeros((n0, n1), 'f4'); V = np.ones((n0, n1), 'f4'); M = np.zeros((n0, n1), 'f4'); B = np.ones((n0, n1), bool); bk = bad | maximum_filter(bA, 3)
    # kernel pixels: those near well-measured stars (noise in A on faint pixels would bias the kernel low), plus 1 in 15 of the rest
    near = maximum_filter(np.where(bA, 0, gaussian_filter(A, 1) / np.sqrt(np.maximum(vA, 1e-20))), 5) > 12; near.ravel()[::15] = True
    for y0 in range(K, n0 - K, tile):
        for x0 in range(K, n1 - K, tile):
            y1, x1 = min(y0 + tile, n0 - K), min(x0 + tile, n1 - K); s = slice(y0, y1), slice(x0, x1)
            if (~bk[s]).sum() < 2000: continue
            for g in (0, 128, 256, 512):                                   # thin overlap: fit the kernel on a wider box
                f0, f1, g0, g1 = max(y0 - g, K), min(y1 + g, n0 - K), max(x0 - g, K), min(x1 + g, n1 - K); f = slice(f0, f1), slice(g0, g1); ok = ~bk[f] & near[f]
                if ok.sum() > 15000: break
            if ok.sum() < 5000: continue
            q0, q1 = np.where(ok & (A[f] < np.percentile(A[f][ok], 99.95))); st = max(1, len(q0) // 20000); q0, q1 = q0[::st] + f0, q1[::st] + g0; J = np.arange(-K, K + 1)
            Q = np.concatenate([A[(q0[:, None] + J)[:, :, None], (q1[:, None] + J)[:, None, :]].reshape(len(q0), -1), np.ones((len(q0), 1))], 1).astype('f8'); y = d[q0, q1].astype('f8'); vv = v[q0, q1] + vA[q0, q1] + (.01 * np.abs(A[q0, q1])) ** 2; k = np.ones(len(y), bool)
            for _ in range(4): W = 1 / vv[k]; H = (Q[k] * W[:, None]).T @ Q[k]; co = np.linalg.solve(H + np.eye(50) * 1e-9 * np.trace(H) / 50, (Q[k] * W[:, None]).T @ y[k]); e = (y - Q @ co) / np.sqrt(vv); k = np.abs(e - np.median(e)) < 4 * sig(e)
            m = correlate(A[y0 - K:y1 + K, x0 - K:x1 + K], co[:49].reshape(7, 7).astype('f4'), mode='constant')[K:-K, K:-K]
            M[s] = m; D[s] = d[s] - m - co[49]; V[s] = v[s] + vA[s] * float((co[:49] ** 2).sum()); B[s] = bk[s]
    # blocks whose stars keep more than 5% of their light after the subtraction are masked: bad kernel, not real changes
    for y0 in range(0, n0, 128):
        for x0 in range(0, n1, 128):
            s = slice(y0, y0 + 128), slice(x0, x0 + 128); k = ~B[s] & (M[s] > 15 * np.sqrt(V[s]))
            if k.sum() > 40 and abs(np.median(D[s][k] / M[s][k])) > .05: B[s] = True
    D[B] = 0; M[B] = 0; V[B | ~(V > 0)] = 1                              # nothing undefined may reach the filters
    return D, V, M, B
def rough(M): return maximum_filter(M, 3) - minimum_filter(M, 3)
def rescale(E, G, B, nb=24, cap=3e6):
    """robust scatter of E in bins of G -> factor map (never below the sky value)"""
    k = np.where(~B.ravel())[0]; k = k[::max(1, int(len(k) // cap))]; g = np.log10(np.maximum(G.ravel()[k], 1e-6)); e = E.ravel()[k]; q = np.unique(np.quantile(g, np.r_[np.linspace(0, .9, nb // 2), 1 - np.logspace(-1, -4.3, nb // 2)])); i = np.digitize(g, q[1:-1]); c, s = [], []
    for j in range(len(q) - 1):
        z = e[i == j]
        if len(z) > 60: c.append(np.median(g[i == j])); s.append(sig(z))
    s = np.maximum.accumulate(np.array(s)); return np.interp(np.log10(np.maximum(G, 1e-6)), c, s).astype('f4'), (np.array(c), s)
def mfilter(D, V, B, P):
    p = psf_at(P, 0, 0, 3)[0]; w = np.where(B, 0, 1 / np.maximum(V, 1e-20)).astype('f4'); a = fftconvolve(D * w, p[::-1, ::-1], 'same'); b = np.maximum(fftconvolve(w, p[::-1, ::-1] ** 2, 'same'), 1e-20 + float(w.max()) * 1e-5); return (a / np.sqrt(b)).astype('f4'), b.astype('f4')
def noise(D, V, M, B, P):
    """calibrated variance and calibrated matched-filter S/N map"""
    G = rough(M) / np.sqrt(V); f, c1 = rescale(D / np.sqrt(V), G, B); V2 = V * f ** 2; S, _ = mfilter(D, V2, B, P); G2 = maximum_filter(G, 3); h, c2 = rescale(S, G2, B); return V2 * h ** 2, S / h, (c1, c2)
