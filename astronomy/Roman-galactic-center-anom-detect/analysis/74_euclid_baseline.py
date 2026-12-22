"""Brightness of Candidates 2, 3 and 4 in the Euclid Galactic Bulge Survey (VIS, 2025 March 23-24), relative to 2026 October 7.
Euclid Q2 covers only these three of the nine (IRSA SIA collection euclid_q2). 16 dithers of 400 s each, 0.1" pixels.
VIS (0.55-0.90 um) is not a Roman filter, so the VIS magnitude a star of the target's color would have at its Oct 7
brightness is predicted from comparison stars: VIS = a + b1 F062 + b2 F106 + b3 F158 (Oct 12) and, as a second version,
VIS = a + b1 F062 + b2 F184 (Oct 7). Target F106/F158 are moved from Oct 12 to Oct 7 with the measured Oct 12 change DM12.
All fluxes are 0.2" apertures. Error = robust scatter of comparison stars of similar brightness and color around the fit.
dVIS > 0: fainter in March 2025 than on 2026 Oct 7. Only partial files are read (HTTP ranges, about 20 MB per dither).
Usage: python analysis/74_euclid_baseline.py    Output: out/archive_check/euclid_baseline.csv, euclid_dithers.csv
"""
import csv, io, os, warnings, requests, numpy as np, pandas as pd, pyarrow.parquet as pq, pyarrow.fs as pf
from concurrent.futures import ThreadPoolExecutor
from astropy.io import fits
from astropy.wcs import WCS
from scipy.spatial import cKDTree
warnings.filterwarnings('ignore')
O = 'out/archive_check'; os.makedirs(O, exist_ok=True); FS = pf.S3FileSystem(anonymous=True, region='us-east-1')
S3 = 'https://nasa-irsa-euclid-q2.s3.amazonaws.com/'; H0, HL, EXT, NX, NY = 17280, 8640, 16934400, 2048, 2066
C = {'Candidate 2': (267.65977, -30.27733, -0.34, 'wfi10', '3001001006', '5001001006', '7001001006', '8001001006'),
     'Candidate 3': (268.68558, -29.54384, -0.106, 'wfi07', '3001001003', '5001001003', '7001001003', '8001001003'),
     'Candidate 4': (268.63926, -28.25534, -0.295, None, None, None, None, None)}
R4 = {'F062': 'r0105403003001001001_0001_wfi17_f062', 'F184': 'r0105403008001001001_0001_wfi17_f184',
      'F106': 'r0105404005001001001_0003_wfi15_f106', 'F158': 'r0105404007001001001_0003_wfi15_f158'}
S = requests.Session(); S.mount('https://', requests.adapters.HTTPAdapter(pool_maxsize=40, max_retries=3))

def rng(u, a, n):
    r = S.get(u, headers={'Range': f'bytes={a}-{a + n - 1}'}, timeout=60); r.raise_for_status(); return r.content

def roman(fs, ra, de):
    T = pq.read_table(f'stpubdata/roman/public/1054/L4/{fs}_cat.parquet', filesystem=FS, columns=['ra', 'dec', 'aper02_flux', 'psf_flags']).to_pandas()
    T = T[(np.hypot((T.ra - ra) * np.cos(np.radians(de)), T.dec - de) < 70 / 3600) & (T.aper02_flux > 0)]
    return T.assign(m=31.4 - 2.5 * np.log10(T.aper02_flux))

GEO = {}      # quadrant centers relative to the telescope pointing, read once from the first dither (same roll angle in all)

def head(u, q): return fits.Header.fromstring(rng(u, H0 + 3 * q * EXT, HL).decode('ascii', 'replace').split('END' + ' ' * 77)[0])

def point(u): h = fits.Header.fromstring(rng(u, 0, H0).decode('ascii', 'replace').split('END' + ' ' * 77)[0]); return h['RA'], h['DEC']

def geometry(u):
    p = point(u)
    with ThreadPoolExecutor(24) as ex: GEO['c'] = np.array([(h['CRVAL1'] - p[0], h['CRVAL2'] - p[1]) for h in ex.map(lambda q: head(u, q), range(144))])

def quad(u, ra, de):
    """(distance of the target from the quadrant edge in px, extension index, WCS) of the best of the 4 nearest quadrants"""
    p = point(u); d = np.hypot((GEO['c'][:, 0] + p[0] - ra) * np.cos(np.radians(de)), GEO['c'][:, 1] + p[1] - de); o = []
    for q in np.argsort(d)[:4]:
        w = WCS(head(u, q)); x, y = w.all_world2pix(ra, de, 0); o.append((float(min(x, NX - x, y, NY - y)), int(q), w))
    return max(o, key=lambda z: z[0])

def aper(d, x, y, r=2.0):
    out = np.full(len(x), np.nan); H = 11; yy, xx = np.mgrid[-H:H + 1, -H:H + 1]; sub = (np.arange(5) - 2) / 5
    for n, (a, b) in enumerate(zip(x, y)):
        i, j = int(round(a)), int(round(b))
        if i < H or j < H or i + H >= d.shape[1] or j + H >= d.shape[0]: continue
        c = d[j - H:j + H + 1, i - H:i + H + 1]; dx, dy = xx + i - a, yy + j - b; R = np.hypot(dx, dy); s = np.nanmedian(c[(R > 6) & (R < 10)])
        w = sum((np.hypot(dx + p, dy + q) <= r) for p in sub for q in sub) / 25.0
        if np.isfinite(c[w > 0]).all(): out[n] = np.nansum((c - s) * w)      # pixels outside the aperture may be flagged
    return out

def centroid(d, x, y):
    o = []
    for a, b in zip(x, y):
        i, j = int(round(a)), int(round(b))
        if i < 5 or j < 5 or i + 5 >= d.shape[1] or j + 5 >= d.shape[0]: continue
        c = d[j - 3:j + 4, i - 3:i + 4]
        if not np.isfinite(c).all(): continue
        c = np.clip(c - np.median(d[j - 5:j + 6, i - 5:i + 6]), 0, None); yy, xx = np.mgrid[-3:4, -3:4]; o.append(((c * xx).sum() / c.sum() + i - a, (c * yy).sum() / c.sum() + j - b))
    return np.nanmedian(np.array(o), 0)

def dither(a):
    u, ra, de, RA, DE = a; edge, q, w = quad(u, ra, de)
    print(u.split('-DET-')[1][:12], 'px from edge', round(edge), flush=True)
    if edge < 40: return None      # target off the detector or at its edge in this dither
    _, y0 = w.all_world2pix(ra, de, 0); lo, hi = max(0, int(y0) - 650), min(NY, int(y0) + 650); g = []
    for k in (0, 2):
        b = rng(u, H0 + (3 * q + k) * EXT + HL + lo * NX * 4, (hi - lo) * NX * 4); g.append(np.frombuffer(b, '>f4' if k == 0 else '>i4').reshape(-1, NX))
    d = g[0].astype(float); d[(g[1] & 1) > 0] = np.nan      # bit 0 = invalid pixel (cosmic rays, saturation, bad columns)
    x, y = w.all_world2pix(RA, DE, 0); y = y - lo; br = np.arange(len(x)) > 0; s = centroid(d, x[br][:150], y[br][:150]); s2 = centroid(d, x[br][:150] + s[0], y[br][:150] + s[1])
    f = aper(d, x + s[0] + s2[0], y + s[1] + s2[1]); return u.split('-DET-')[1][:12], edge, s + s2, f

def run(k):
    ra, de, dm12, det, a, b, c, e = C[k]; i = k[-1]
    fs = {f: f'r010540{"3" if f in ("F062", "F184") else "4"}00{v}_0001_{det}_{f.lower()}' for f, v in zip(('F062', 'F106', 'F158', 'F184'), (a, b, c, e))} if det else R4
    with ThreadPoolExecutor(4) as ex: T = dict(zip(fs, ex.map(lambda z: roman(z, ra, de), fs.values())))
    B = T['F062']; cd = np.cos(np.radians(de)) * 3600; xy = lambda t: np.c_[(t.ra - ra) * cd, (t.dec - de) * 3600]; X = xy(B); r = np.hypot(*X.T); t = r.argmin(); M = {'F062': B.m.values}
    for f in ('F106', 'F158', 'F184'): d, j = cKDTree(xy(T[f])).query(X); M[f] = np.where(d < .08, T[f].m.values[j], np.nan)
    M = pd.DataFrame(M); tr = cKDTree(X); m = M.F062.values; col = (M.F062 - M.F184).values
    iso = np.array([all(m[z] > m[n] + 1.5 for z in tr.query_ball_point(X[n], .7) if z != n) for n in range(len(m))])
    ok = iso & (r > 1) & (r < 60) & (abs(m - m[t]) < 1.2) & (abs(col - col[t]) < 1.0) & M.notna().all(axis=1).values & (B.psf_flags.values == 0); ix = np.r_[t, np.where(ok)[0]]
    print(f'{k}: target {r[t]:.3f}" from position, F062 {m[t]:.2f}, F062-F184 {col[t]:.2f}, {ok.sum()} comparison stars', flush=True)
    us = [S3 + x['access_url'].split('/euclid/')[1] for x in csv.DictReader(io.StringIO(S.get(f'https://irsa.ipac.caltech.edu/SIA?COLLECTION=euclid_q2&POS=circle+{ra}+{de}+0.0001&RESPONSEFORMAT=CSV', timeout=90).text)) if x['dataproduct_subtype'] == 'science']
    geometry(us[0])
    with ThreadPoolExecutor(4) as ex: Q = [q for q in ex.map(dither, [(u, ra, de, B.ra.values[ix], B.dec.values[ix]) for u in us]) if q]
    if not Q: print(k, 'is off the Euclid detectors in every image'); return [], []
    F = np.array([q[3] for q in Q]); V = -2.5 * np.log10(np.where(F > 0, F, np.nan)); V -= np.nanmedian(V[:, 1:] - np.nanmedian(V[:, 1:], 0), 1)[:, None]
    v = np.nanmedian(V, 0); n = np.isfinite(V).sum(0); sd = 1.4826 * np.nanmedian(abs(V - v), 0); W = M.iloc[ix].reset_index(drop=True); W.loc[0, ['F106', 'F158']] -= dm12; out = []
    for nm, fl in (('F062+F106+F158', ['F062', 'F106', 'F158']), ('F062+F184', ['F062', 'F184'])):
        A = np.c_[np.ones(len(W)), W[fl]]; g = np.isfinite(v) & (n >= 4); g[0] = False; w = g.copy()
        for _ in range(4): p = np.linalg.lstsq(A[w], v[w], rcond=None)[0]; z = v - A @ p; s = 1.4826 * np.median(abs(z[g] - np.median(z[g]))); w = g & (abs(z) < 3 * s)
        out.append(dict(target=k, model=nm, n_dither=int(n[0]), n_comp=int(w.sum()), dVIS=z[0], err=s, dither_sd=sd[0], comp_sd=np.nanmedian(sd[1:]), F062=m[t],
                        frac_as_large=np.mean(abs(z[g]) >= abs(z[0])), n_all=int(g.sum()), nn50=np.median(z[g][np.argsort(np.hypot(m[ix][g] - m[t], col[ix][g] - col[t]))[:50]])))
    return out, [dict(target=k, dither=q[0], edge=q[1], dx=q[2][0], dy=q[2][1], vis=V[h, 0] - v[0]) for h, q in enumerate(Q)]

if __name__ == '__main__':
    import sys
    R = [run(k) for k in ([f'Candidate {sys.argv[1]}'] if len(sys.argv) > 1 else C)]; sfx = f'_{sys.argv[1]}' if len(sys.argv) > 1 else ''
    D = pd.DataFrame([x for r in R for x in r[0]]); print(D.round(3).to_string()); D.to_csv(f'{O}/euclid_baseline{sfx}.csv', index=False)
    Z = pd.DataFrame([x for r in R for x in r[1]]); print(Z.round(3).to_string()); Z.to_csv(f'{O}/euclid_dithers{sfx}.csv', index=False)
