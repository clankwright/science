"""Candidate 10 and the star 1.82" away (Skydex eclipsing-binary template list, trial period 0.19 d, depth 0.12 mag).
1. Forced photometry (r = 2 px, sky 6-10 px, as 61) of both on every downloaded image, against 40 comparison stars.
2. Neighbor light inside Candidate 10's aperture: the PSF wing measured on bright isolated stars at the same separation.
3. Effect of its 0.12 mag dips, and of its complete disappearance, on Candidate 10's magnitude (aperture and sky ring).
Usage: python analysis/84_c10_neighbor.py   (images from 81)
"""
import os, numpy as np, pandas as pd
from scipy.spatial import cKDTree
from rpaths import load
C = load('83_centroids.py'); os.environ['MASK_AP'] = '0'
ra, de = C.POS[10]; rn, dn = 266.81111613707486, -29.049441346744487; cd = np.cos(np.radians(de))
print('separation %.3f arcsec' % np.hypot((rn - ra) * cd * 3600, (dn - de) * 3600))
yy, xx = np.mgrid[-11:12, -11:12]; sub = (np.arange(5) - 2) / 5
def phot(d, bad, x, y, r=2.0):
    if not np.isfinite(x + y): return np.nan, np.nan, 0
    ix, iy = int(round(x)), int(round(y))
    if ix < 11 or iy < 11 or ix > d.shape[1] - 12 or iy > d.shape[0] - 12: return np.nan, np.nan, 0
    c = d[iy - 11:iy + 12, ix - 11:ix + 12].astype(float); b = bad[iy - 11:iy + 12, ix - 11:ix + 12]; X, Y = xx + ix - x, yy + iy - y; R = np.hypot(X, Y)
    w = sum((np.hypot(X + a, Y + e) <= r) for a in sub for e in sub) / 25; k = (R >= 6) & (R <= 10) & ~b & np.isfinite(c); s = np.median(c[k]); c = np.where(np.isfinite(c), c, s); return ((c - s) * w).sum(), s, int(((w > 0) & b).sum())
J = pd.read_csv('out/checks/jobs.csv'); J = J[(J.tid == 'Candidate 10') & np.array([os.path.exists(f'{C.IMG}/{f}_cal.asdf') for f in J.fs])]; REF = None; out = []; wings = []
E = pd.read_csv('out/vet4/vet61/exposures.csv').set_index('fs').t
for filt in ('F213', 'F184'):
    q = J[J.filt == filt].sort_values('plan', key=lambda p: p != 5)
    if not (q.plan == 5).any(): continue
    B = C.cat(q[q.plan == 5].fs.iloc[0]); e = np.c_[(B.ra - ra) * cd * 3600, (B.dec - de) * 3600]; t = cKDTree(e); m = B.m.values; near = np.hypot(*e.T) < 40; ic = t.query([0, 0])[1]; nb = t.query([(rn - ra) * cd * 3600, (dn - de) * 3600]); print(filt, 'positions on Sep 30 / Oct 7 / Oct 19 images below;', 'Oct 19 catalog: candidate', round(m[ic], 2), 'neighbor', round(m[nb[1]], 2), 'match', round(nb[0], 3))
    iso = lambda i, r, dm: all(z == i or m[z] > m[i] + dm for z in t.query_ball_point(e[i], r))
    cs = [i for i in np.where(near & (B.fl == 0).values & (abs(m - m[ic]) < 1.5))[0] if np.hypot(*e[i]) > 3 and iso(i, .8, 2.5)][:60]; cn = [i for i in np.where(near & (B.fl == 0).values & (abs(m - m[nb[1]]) < 1))[0] if np.hypot(*(e[i] - e[nb[1]])) > 2 and iso(i, .8, 2.5)][:60]
    F = {}
    for r in q.itertuples():
        d, bad, w = C.image(r.fs); p = lambda a, b: tuple(map(float, w.invert(a, b))); g = lambda i: phot(d, bad, *p(B.ra[i], B.dec[i]))
        c0, n0 = phot(d, bad, *p(ra, de)), phot(d, bad, *p(rn, dn)); F[r.fs] = (r.plan, c0, n0, np.array([g(i)[0] for i in cs]), np.array([g(i)[0] for i in cn]))
        # PSF wing at the neighbor's separation: bright isolated stars, 12 positions around each, contrast against median ring sky further out
        if r.plan == 5:
            for i in [i for i in np.where((B.fl == 0).values & (m < 16.8) & (m > 14.5))[0] if iso(i, 2.6, 2.5)][:150]:
                x, y = p(B.ra[i], B.dec[i]); f = g(i)[0]; sep = 1.82 / .11; v = [phot(d, bad, x + sep * np.cos(a), y + sep * np.sin(a)) for a in np.arange(12) * np.pi / 6]; far = np.nanmedian([phot(d, bad, x + 32 * np.cos(a), y + 32 * np.sin(a))[1] for a in np.arange(12) * np.pi / 6]); wings.append((filt, np.nanmedian([z[0] for z in v]) / f, (np.nanmedian([z[1] for z in v]) - far) * np.pi * 4 / f))
    f5 = [v for v in F.values() if v[0] == 5][0]
    for fs, (pl, c0, n0, a, b) in F.items():
        za, zb = 2.5 * np.log10(a / f5[3]), 2.5 * np.log10(b / f5[4]); za, zb = za[np.isfinite(za)], zb[np.isfinite(zb)]; mad = lambda z: 1.4826 * np.median(abs(z - np.median(z)))
        out.append(dict(filt=filt, plan=pl, fs=fs, t=E.get(fs), cand_dm=-2.5 * np.log10(c0[0] / f5[1][0]) + np.median(za), cand_err=mad(za), cand_flag=c0[2], cand_flux=c0[0], nbr_dm=-2.5 * np.log10(n0[0] / f5[2][0]) + np.median(zb), nbr_err=mad(zb), nbr_flag=n0[2], nbr_over_cand=n0[0] / c0[0]))
T = pd.DataFrame(out).sort_values(['filt', 't']); T.to_csv('out/checks/c10_neighbor.csv', index=False); print(T.drop(columns='fs').round(3).to_string())
Wg = pd.DataFrame(wings, columns=['filt', 'net', 'sky']); print(Wg.groupby('filt').agg(['median', 'std', 'size']).round(5).to_string())
for f, g in T.groupby('filt'):
    w = Wg[Wg.filt == f]; r = g[g.plan == 3].nbr_over_cand.iloc[0] if (g.plan == 3).any() else g.nbr_over_cand.iloc[0]; L = abs(w.net.median()) * r; up = (abs(w.net.median()) + 3 * 1.4826 * (w.net - w.net.median()).abs().median()) * r
    print(f, f'neighbor/candidate flux on Oct 7 {r:.3f}; its net light in the candidate aperture {100 * L:.3f}% (upper {100 * up:.2f}%) of the candidate; a 0.12 mag dip changes the candidate by {1.0857 * up * (1 - 10 ** (-.048)):.5f} mag, its disappearance by {1.0857 * up:.4f} mag')
