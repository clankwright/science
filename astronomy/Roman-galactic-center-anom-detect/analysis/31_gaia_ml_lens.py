"""Feasibility: can Roman commissioning images separate lens and source of 2014-2020 Gaia DR4 microlensing events?

For each Gaia DR4 vari_microlensing event in the program 1054 footprint (out/gaia_ml/events.csv):
1. Find the plan 3 F062 and F213 L3 sky-cell coadds covering it (MAST), download from the public S3 copy.
2. Measure shape (elliptical Gaussian fit: FWHM, ellipticity) of the target and of comparison stars of
   similar brightness within 11" in F062, and the F062-F213 centroid offset relative to the comparison stars.
3. Injection test: add a shifted, scaled copy of each comparison star (separation 40/60/90 mas, flux ratio
   0.3 and 1.0) and measure how often the shape moves beyond the 95th percentile of the unmodified stars.

Output: out/gaia_ml/lens_shapes.csv (per event), out/gaia_ml/injection.csv.
Usage: .venv/bin/python analysis/31_gaia_ml_lens.py [max_events]
"""
import os, sys, warnings
import numpy as np, pandas as pd, requests
from concurrent.futures import ThreadPoolExecutor
from scipy.optimize import least_squares
from scipy.ndimage import shift as ndshift
warnings.filterwarnings('ignore')

OUT = 'out/gaia_ml'; CACHE = f'{OUT}/cache'; os.makedirs(CACHE, exist_ok=True)
S3 = 'https://stpubdata.s3.amazonaws.com/roman/public/1054/L3/'
PIX = 0.055                     # sky-cell pixel, arcsec
HALF = 200                      # cutout half size, px (11")
rng = np.random.default_rng(3)


def coadds(ra, dec):
    from astroquery.mast import MastMissions
    import astropy.units as u
    t = MastMissions(mission='roman').query_region(f'{ra} {dec}', radius=1 * u.arcsec, limit=500,
        select_cols=['execution_plan', 'optical_element', 'productLevel']).to_pandas()
    t = t[t.productLevel.astype(str).str.startswith('3') & (t.execution_plan.astype(int) == 3)]
    out = {}
    for f in ('F062', 'F213'):
        s = t[t.optical_element == f]
        if len(s): out[f] = sorted(s.fileSetName)[0]
    return out


def fetch(name):
    p = f'{CACHE}/{name}_coadd.asdf'
    if not os.path.exists(p):
        r = requests.get(S3 + name + '_coadd.asdf', timeout=600); r.raise_for_status()
        open(p + '.tmp', 'wb').write(r.content); os.rename(p + '.tmp', p)
    return p


def cutout(path, ra, dec):
    import roman_datamodels as rdm
    m = rdm.open(path)
    x, y = m.meta.wcs.invert(ra, dec)
    xi, yi = int(round(float(x))), int(round(float(y)))
    d = np.asarray(m.data, dtype=float)
    if not (HALF <= xi < d.shape[1] - HALF and HALF <= yi < d.shape[0] - HALF): return None
    return d[yi - HALF:yi + HALF + 1, xi - HALF:xi + HALF + 1], float(x) - xi + HALF, float(y) - yi + HALF


def gfit(img, x0, y0, r=4):
    """Elliptical Gaussian + flat background on a (2r+1)^2 stamp. Returns x, y, fwhm, ellipticity, flux."""
    xi, yi = int(round(x0)), int(round(y0))
    st = img[yi - r:yi + r + 1, xi - r:xi + r + 1]
    if st.shape != (2 * r + 1, 2 * r + 1) or not np.isfinite(st).all(): return None
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    def model(p):
        a, dx, dy, sx, sy, th, b = p
        c, s = np.cos(th), np.sin(th)
        u = (xx - dx) * c + (yy - dy) * s; v = -(xx - dx) * s + (yy - dy) * c
        return a * np.exp(-0.5 * (u ** 2 / sx ** 2 + v ** 2 / sy ** 2)) + b
    p0 = [st.max() - np.median(st), x0 - xi, y0 - yi, 1.0, 1.0, 0.0, np.median(st)]
    try:
        res = least_squares(lambda p: (model(p) - st).ravel(), p0,
                            bounds=([0, -2, -2, 0.3, 0.3, -np.pi, -np.inf], [np.inf, 2, 2, 4, 4, np.pi, np.inf]))
    except ValueError:
        return None
    a, dx, dy, sx, sy, th, b = res.x
    big, small = max(sx, sy), min(sx, sy)
    return xi + dx, yi + dy, 2.355 * np.sqrt(sx * sy) * PIX, 1 - small / big, 2 * np.pi * a * sx * sy


def stars(img):
    from photutils.detection import find_peaks
    bg = np.nanmedian(img); sd = 1.4826 * np.nanmedian(np.abs(img - bg))
    pk = find_peaks(np.nan_to_num(img, nan=bg), bg + 10 * sd, box_size=5, border_width=6)
    return pk.to_pandas() if pk is not None else pd.DataFrame(columns=['x_peak', 'y_peak', 'peak_value'])


def isolated(pk, x, y, peak):
    d = np.hypot(pk.x_peak - x, pk.y_peak - y)
    return not ((d > 0.5) & (d < 6) & (pk.peak_value > 0.3 * peak)).any()   # no neighbor > 30% within 0.33"


def measure(ev):
    try:
        names = coadds(ev.ra, ev.dec)
        if 'F062' not in names: return None, []
        c = cutout(fetch(names['F062']), ev.ra, ev.dec)
        if c is None: return None, []
        img, tx, ty = c
        pk = stars(img)
        # target = brightest peak within 2 px (0.11") of the Gaia position
        d = np.hypot(pk.x_peak - tx, pk.y_peak - ty)
        if not (d < 2.5).any(): return dict(source_id=ev.source_id, status='no peak'), []
        t = pk[d < 2.5].sort_values('peak_value').iloc[-1]
        T = gfit(img, t.x_peak, t.y_peak)
        if T is None: return dict(source_id=ev.source_id, status='fit failed'), []
        comp = pk[(pk.peak_value.between(0.4 * t.peak_value, 2.5 * t.peak_value)) & (np.hypot(pk.x_peak - tx, pk.y_peak - ty) > 5)]
        comp = comp[[isolated(pk, r.x_peak, r.y_peak, r.peak_value) for r in comp.itertuples()]]
        C = [gfit(img, r.x_peak, r.y_peak) for r in comp.itertuples()]
        C = np.array([c for c in C if c is not None])
        row = dict(source_id=ev.source_id, status='ok', f062=names['F062'], n_comp=len(C), iso=isolated(pk, t.x_peak, t.y_peak, t.peak_value),
                   fwhm=T[2], ell=T[3], fwhm_pct=(C[:, 2] < T[2]).mean() * 100 if len(C) else np.nan,
                   ell_pct=(C[:, 3] < T[3]).mean() * 100 if len(C) else np.nan,
                   fwhm_comp_med=np.median(C[:, 2]) if len(C) else np.nan, ell_comp_p95=np.percentile(C[:, 3], 95) if len(C) else np.nan)
        # F062 - F213 centroid offset relative to comparison stars
        if 'F213' in names:
            c2 = cutout(fetch(names['F213']), ev.ra, ev.dec)
            if c2 is not None:
                img2 = c2[0]
                off = []
                for r in comp.itertuples():
                    a, b = gfit(img, r.x_peak, r.y_peak), gfit(img2, r.x_peak, r.y_peak)
                    if a and b: off.append((a[0] - b[0], a[1] - b[1]))
                a, b = T, gfit(img2, t.x_peak, t.y_peak)
                if b and len(off) >= 5:
                    off = np.array(off); med = np.median(off, 0)
                    dd = np.hypot(*(off - med).T) * PIX * 1000
                    row.update(col_off_mas=np.hypot(a[0] - b[0] - med[0], a[1] - b[1] - med[1]) * PIX * 1000,
                               col_off_comp_med_mas=np.median(dd), col_off_pct=(dd < np.hypot(a[0] - b[0] - med[0], a[1] - b[1] - med[1]) * PIX * 1000).mean() * 100)
        # injection on comparison stars
        inj = []
        p95 = np.percentile(C[:, 3], 95) if len(C) >= 10 else np.nan
        f95 = np.percentile(C[:, 2], 95) if len(C) >= 10 else np.nan
        for r in comp.head(40).itertuples():
            xi, yi = int(r.x_peak), int(r.y_peak)
            st = img[yi - 10:yi + 11, xi - 10:xi + 11]
            if st.shape != (21, 21) or not np.isfinite(st).all(): continue
            for sep in (40, 60, 90):
                for q in (0.3, 1.0):
                    ang = rng.uniform(0, 2 * np.pi); s = sep / 1000 / PIX
                    mod = img.copy()
                    mod[yi - 10:yi + 11, xi - 10:xi + 11] = st + q * ndshift(st - np.median(st), (s * np.sin(ang), s * np.cos(ang)), order=3)
                    g = gfit(mod, r.x_peak, r.y_peak)
                    if g: inj.append(dict(source_id=ev.source_id, sep=sep, q=q, ell=g[3], fwhm=g[2], det=(g[3] > p95) or (g[2] > f95)))
        return row, inj
    except Exception as ex:
        return dict(source_id=ev.source_id, status=f'error {type(ex).__name__}: {str(ex)[:80]}'), []


def main(nmax):
    E = pd.read_csv(f'{OUT}/events.csv')
    E['year'] = 2010.0 + E.paczynski0_tmax / 365.25
    E = E.sort_values('year').head(nmax)
    with ThreadPoolExecutor(4) as ex:
        res = list(ex.map(measure, [r for r in E.itertuples()]))
    R = pd.DataFrame([r for r, _ in res if r]).merge(E[['source_id', 'ra', 'dec', 'year', 'paczynski0_te', 'phot_g_mean_mag']], on='source_id', how='left')
    I = pd.DataFrame([i for _, inj in res for i in inj])
    R.to_csv(f'{OUT}/lens_shapes.csv', index=False); I.to_csv(f'{OUT}/injection.csv', index=False)
    print(R.status.value_counts().to_string())
    ok = R[R.status == 'ok']
    pd.set_option('display.width', 220)
    print(ok[['source_id', 'year', 'phot_g_mean_mag', 'n_comp', 'iso', 'fwhm', 'fwhm_pct', 'ell', 'ell_pct', 'col_off_mas', 'col_off_pct']].round(2).to_string())
    if len(I): print(I.groupby(['sep', 'q']).det.mean().round(2).to_string())


if __name__ == '__main__':
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 999)
