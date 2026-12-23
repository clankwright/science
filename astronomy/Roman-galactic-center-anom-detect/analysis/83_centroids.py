"""Where is the added (or lost) light? Centroid of the PSF-matched difference image (Oct 19-20 minus Oct 7) of each of the twelve
candidates against the star's catalog position, F213 and F184. Images from 81 (out/checks/img), catalogs from 82's downloader.
Method: Oct 19 resampled onto the Oct 7 grid through both WCSs (as 68), one 7x7 kernel + constant fitted over 401x401 px with the
target masked. The same 2-D Gaussian fit (r < 2.5 px) gives every position.
Error: constant stars (within 1.5 mag, unflagged, isolated) treated the same way: their Oct 19 image scaled to the target's
flux change is added to the difference image at their place, fitted, and compared with their own catalog position. The median
of those offsets is the frame offset (removed); 1.4826 MAD is the error per axis.
Columns: off_cat19 / off_cat07 = difference centroid minus the Oct 19 / Oct 7 catalog position; off_faint = minus the star's own
centroid in the kernel-matched Oct 7 image. Output out/checks/centroids.csv and out/checks/centroid_stamps/<id>_<filter>.npz
Usage: python analysis/83_centroids.py CANDIDATE_NUMBER [FILTER]
"""
import io, os, sys, warnings, numpy as np, pandas as pd, roman_datamodels as rdm
from scipy.ndimage import map_coordinates
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
from rpaths import load as lod
C82 = lod('82_null_catalogs.py'); IMG = 'out/checks/img'; H, K = 200, 3; O = 'out/checks/centroid_stamps'; os.makedirs(O, exist_ok=True)
def image(fs):
    with rdm.open(io.BytesIO(open(f'{IMG}/{fs}_cal.asdf', 'rb').read())) as dm: return np.asarray(dm.data, 'f4').copy(), (np.asarray(dm.dq) & 1) > 0, dm.meta.wcs
def cat(fs): C82.slim(fs); return pd.read_parquet(f'{C82.A.SL}/{fs}.parquet')
def cen(I, x, y, r=2.5):
    """Gaussian + constant fit; the start is the given position; returns x, y, flux (any sign)"""
    for _ in range(2):
        ix, iy = int(round(x)), int(round(y)); v, u = np.mgrid[iy - 3:iy + 4, ix - 3:ix + 4]
        if ix < 4 or iy < 4 or iy + 4 >= I.shape[0] or ix + 4 >= I.shape[1]: return np.nan, np.nan, np.nan
        d = I[iy - 3:iy + 4, ix - 3:ix + 4]; k = (np.hypot(u - x, v - y) <= r + .5) & np.isfinite(d)
        if k.sum() < 12: return np.nan, np.nan, np.nan
        s = np.nanmax(np.abs(d[k])) or 1; g = np.sign(d[k][np.argmax(np.abs(d[k]))])
        f = lambda p: (p[2] * np.exp(-((u[k] - p[0]) ** 2 + (v[k] - p[1]) ** 2) / 2 / p[3] ** 2) + p[4] - d[k] / s)
        q = least_squares(f, [x, y, g, .9, 0], bounds=([x - 2, y - 2, -5, .4, -2], [x + 2, y + 2, 5, 2.5, 2])).x; x, y = q[0], q[1]
    return x, y, q[2] * s * 2 * np.pi * q[3] ** 2
def run(n, filt):
    P = pd.read_csv('rnaas/roman_photometry.csv'); E = pd.read_csv('out/vet4/vet61/exposures.csv').set_index('fs').plan; J = P[(P.object == f'Candidate {n}') & (P['filter'] == filt)]
    J = J.assign(plan=E.reindex(J.exposure).values).sort_values('dmag_err'); a = J[J.plan == 3].exposure.iloc[0]; b = J[J.plan == 5].exposure.iloc[0]; ra, de = POS[n]
    dA, qA, wA = image(a); dB, qB, wB = image(b); cA, cB = cat(a), cat(b); cd = np.cos(np.radians(de))
    x0, y0 = map(float, wA.invert(ra, de)); ix, iy = int(round(x0)), int(round(y0)); vv, uu = np.mgrid[iy - H:iy + H + 1, ix - H:ix + H + 1]; sh = vv.shape; o = (vv.ravel(), uu.ravel())
    A = map_coordinates(dA, o, order=0, cval=np.nan).reshape(sh); r_, d_ = wA(uu.ravel().astype(float), vv.ravel().astype(float)); xb, yb = map(np.asarray, wB.invert(r_, d_))
    med = np.nanmedian(dB); B = map_coordinates(np.where(np.isfinite(dB), dB, med), [yb, xb], order=3, cval=np.nan).reshape(sh)
    bad = ~np.isfinite(map_coordinates(dB, [yb, xb], order=1, cval=np.nan).reshape(sh)) | ~np.isfinite(A); A = A - np.nanmedian(A); B = B - np.nanmedian(B); A[~np.isfinite(A)] = 0
    m = 2 * H + 1; c = slice(K, m - K); X = np.stack([A[K + j:m - K + j, K + i:m - K + i].ravel() for j in range(-K, K + 1) for i in range(-K, K + 1)] + [np.ones((m - 2 * K) ** 2)], 1).astype('f4')
    y = B[c, c].ravel(); rr = np.hypot(vv - y0, uu - x0)[c, c].ravel(); ok = np.isfinite(y) & ~bad[c, c].ravel() & (rr >= 5) & (A[c, c].ravel() < np.nanpercentile(A, 99.7))
    near = ok & (rr < 90)
    for _ in range(4):
        co = np.linalg.lstsq(X[near], y[near], rcond=None)[0]; res = y - X @ co; s = 1.4826 * np.median(np.abs(res[near])); near = ok & (rr < 90) & (np.abs(res) < 5 * s)
    M = (X @ co).reshape(m - 2 * K, -1); Bc = B[c, c]; D = Bc - M; D[bad[c, c]] = np.nan
    X0, Y0 = ix - H + K, iy - H + K                                         # stamp corner in Oct 7 pixels
    px = lambda r, d: tuple(np.asarray(q, float) - o_ for q, o_ in zip(wA.invert(np.asarray(r, float), np.asarray(d, float)), (X0, Y0)))
    # catalogs in the stamp; Oct 7 to Oct 19 frame offset from matched stars
    def loc(T): k = (abs(T.ra - ra) * cd * 3600 < 25) & (abs(T.dec - de) * 3600 < 25); return T[k].reset_index(drop=True)
    cA, cB = loc(cA), loc(cB); e = lambda T: np.c_[(T.ra - ra) * cd * 3600, (T.dec - de) * 3600]; g = lambda T: (T.fl == 0) & (T.e < .05); tB = cKDTree(e(cB)); dd, j = tB.query(e(cA), distance_upper_bound=.1); k = np.isfinite(dd) & g(cA).values
    fr = np.median(e(cB)[j[k]] - e(cA)[k], axis=0)                           # Oct 19 minus Oct 7 catalog positions, arcsec E, N
    i5 = tB.query([[0, 0]])[1][0]; p5 = e(cB)[i5]; d3, i3 = cKDTree(e(cA)).query([p5 - fr]); p3 = e(cA)[i3[0]] + fr
    sky = lambda x, y_: np.array([(float(wA(x + X0, y_ + Y0)[0]) - ra) * cd * 3600, (float(wA(x + X0, y_ + Y0)[1]) - de) * 3600])
    tx, ty = px(ra + p5[0] / cd / 3600, de + p5[1] / 3600); xD, yD, fD = cen(D, float(tx), float(ty)); xB, yB, fB = cen(Bc, float(tx), float(ty)); xM, yM, fM = cen(M, float(tx), float(ty))
    # comparison stars
    q = cKDTree(e(cB)).query_ball_point(e(cB), 0.8); mag = cB.m.values; iso = np.array([all(z == i or mag[z] > mag[i] + 2.5 for z in w) for i, w in enumerate(q)]); m0 = mag[i5]
    k = iso & (cB.fl == 0).values & (cB.e < .05).values & (abs(mag - min(m0, 18.5)) < 1.5) & (np.hypot(*e(cB).T) > 1.5) & (np.hypot(*e(cB).T) < 20); rows = []
    for z in np.where(k)[0]:
        sx, sy = px(cB.ra[z], cB.dec[z]); sx, sy = float(sx), float(sy)
        if not (8 < sx < D.shape[1] - 8 and 8 < sy < D.shape[0] - 8): continue
        q1 = cen(Bc, sx, sy); f = abs(fD) / q1[2] if q1[2] > 0 else np.nan; iz, jz = int(round(sx)), int(round(sy)); w = slice(jz - 6, jz + 7), slice(iz - 6, iz + 7); F = np.zeros((13, 13)); loc_ = Bc[w] - np.nanpercentile(Bc[w], 20)
        t = D[w] + np.sign(fD) * f * loc_; u = cen(t, sx - iz + 6, sy - jz + 6)
        if not np.isfinite(u[0]) or abs(cen(D, sx, sy)[2]) > .15 * q1[2]: continue     # the comparison itself changed or is badly subtracted
        rows.append(np.r_[sky(u[0] + iz - 6, u[1] + jz - 6) - e(cB)[z], sky(q1[0], q1[1]) - e(cB)[z], sky(u[0] + iz - 6, u[1] + jz - 6) - sky(*cen(M, sx, sy)[:2])])
    R = np.array(rows); R = R[np.isfinite(R).all(1)]; off = np.median(R, 0); mad = 1.4826 * np.median(np.abs(R - off), 0); N = len(R); se = mad / np.sqrt(N) * 1.25
    v19 = sky(xD, yD) - p5 - off[:2]; v07 = sky(xD, yD) - p3 - off[:2]; vf = sky(xD, yD) - sky(xM, yM); err = np.hypot(mad[:2], se[:2]); ann = np.hypot(*(np.mgrid[:D.shape[0], :D.shape[1]] - np.array([ty, tx])[:, None, None])); pk = np.nanmax(np.abs(D[ann < 2.5]))
    np.savez_compressed(f'{O}/{n}_{filt}.npz', A=M[int(ty) - 25:int(ty) + 26, int(tx) - 25:int(tx) + 26], B=Bc[int(ty) - 25:int(ty) + 26, int(tx) - 25:int(tx) + 26], D=D[int(ty) - 25:int(ty) + 26, int(tx) - 25:int(tx) + 26])
    h = lambda v: float(np.hypot(*v)); rad = np.sort(np.hypot(*(R[:, :2] - off[:2]).T))
    return dict(cand=n, filt=filt, oct7=a, oct19=b, m19=m0, dmag=-2.5 * np.log10(fB / fM), flux_ratio=fD / fB, n_comp=N, dE=v19[0], dN=v19[1], eE=err[0], eN=err[1], off_cat19=h(v19), off_cat07=h(v07), cat07_sep=float(d3[0]), cat07_dm=float(cA.m[i3[0]] - m0), off_faint=h(vf), f_dE=vf[0], f_dN=vf[1], f_eE=mad[4], f_eN=mad[5], f_p=float((np.hypot(*R[:, 4:6].T) >= h(vf)).mean()),
                chi2=float(((v19 / err) ** 2).sum()), p_comp=float((rad >= h(v19)).mean()), comp_med=float(np.median(rad)), comp_p95=float(np.percentile(rad, 95)), frame_E=fr[0], frame_N=fr[1], resid_1_3arcsec=float(np.nanmax(np.abs(D[(ann > 5) & (ann < 10)])) / pk), nbad=int((qB[int(round(float(wB.invert(ra, de)[1]))) - 2:, :][:5, int(round(float(wB.invert(ra, de)[0]))) - 2:][:, :5]).sum()))
POS = {1: (265.60401, -28.25924), 2: (267.65977, -30.27733), 3: (268.68558, -29.54384), 4: (268.63926, -28.25534), 5: (266.17380, -29.21464), 6: (264.99535, -28.76947), 7: (266.27648, -29.82689), 8: (266.81044, -27.59163), 9: (265.40538, -28.82965), 10: (266.81142, -29.04987), 11: (265.38028, -29.40392), 12: (265.67063, -29.48275)}
if __name__ == '__main__':
    warnings.filterwarnings('ignore'); n = int(sys.argv[1])
    for f in sys.argv[2:] or ['F213', 'F184']:
        r = run(n, f); pd.DataFrame([r]).to_csv(f'{O}/{n}_{f}.csv', index=False); print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items() if k not in ('oct7', 'oct19')}, flush=True)
