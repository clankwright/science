"""VVV Ks (2010-2019) forced photometry at the Roman positions of the strongest new relaxed-pool stars.
Each cutout (70_vvv_cutouts.py) is modeled as a sum of PSFs at every Roman plan 3 F213 catalog star brighter than
AB 20.5 within 12 arcsec, plus a tilted-plane background; all fluxes free, but faint neighbors carry a weak prior at their
Roman flux (30%, the target none), which breaks degeneracies between blended faint stars. PSF: elliptical Moffat
fitted per image on isolated bright stars (all their Roman neighbors modeled). Flux scale: median ratio of fitted to
Roman F213 flux of bright stars, so the target comes out directly on the Roman F213 AB scale ('m_eq').
Checks: the same fit on 6 comparison stars per target with similar Oct 7 brightness and isolation gives the real error.
Output: out/relaxed/vvv_forced.csv (per image), vvv_forced_summary.csv.
"""
import glob, os, sys, warnings, numpy as np, pandas as pd
from astropy.io import fits
from astropy.wcs import WCS
from scipy.optimize import least_squares, lsq_linear
from concurrent.futures import ProcessPoolExecutor
warnings.simplefilter('ignore')
os.environ.setdefault('OMP_NUM_THREADS', '1')
D = 'out/relaxed/vsa'; C = 'out/relaxed/new_nbr'
L = pd.read_csv('out/relaxed/vet_shortlist_pool.csv').set_index('tid')

def moffat(dx, dy, p):
    a, q, th, b = p; c, s = np.cos(th), np.sin(th)
    u = (c * dx + s * dy) / a; v = (-s * dx + c * dy) / (a * q)
    return (b - 1) / (np.pi * a * a * q) * (1 + u * u + v * v) ** -b

def fitbox(im, err, X, Y, F, x0, y0, p, prior, h):
    """linear fit in a box of half-size h px; prior: relative width per star (inf = free). Returns fluxes, errors, chi2/n"""
    ny, nx = im.shape; xa, xb = max(0, int(x0 - h)), min(nx, int(x0 + h) + 1); ya, yb = max(0, int(y0 - h)), min(ny, int(y0 + h) + 1)
    yy, xx = np.mgrid[ya:yb, xa:xb]; d = im[ya:yb, xa:xb].ravel(); ok = np.isfinite(d)
    A = np.stack([moffat(xx - x, yy - y, p).ravel() for x, y in zip(X, Y)] + [np.ones(d.size), (xx - x0).ravel(), (yy - y0).ravel()], 1)[ok] / err
    b = d[ok] / err; w = np.isfinite(prior); P = np.zeros((w.sum(), A.shape[1])); P[np.arange(w.sum()), np.where(w)[0]] = 1 / (prior[w] * F[w])
    M = np.vstack([A, P]); r = np.r_[b, 1 / prior[w]]; co, *_ = np.linalg.lstsq(M, r, rcond=None); cov = np.linalg.pinv(M.T @ M)
    return co, np.sqrt(np.diag(cov)), ((A @ co - b) ** 2).mean()

def image(path):
    tid = int(os.path.basename(path).split('_')[0]); mf = os.path.basename(path)[:-5]
    try:
        h = fits.open(path)[1]; im = h.data.astype(float); w = WCS(h.header); N = pd.read_parquet(f'{C}/{tid}.parquet')
        mjd = h.header.get('MJD-OBS', np.nan); X, Y = w.all_world2pix(N.ra, N.dec, 0); X, Y = np.array(X), np.array(Y); F = 10 ** (-0.4 * (N.m.values - 20)); ny, nx = im.shape
        sky = np.nanmedian(im); err = 1.4826 * np.nanmedian(np.abs(im[im < sky] - sky)); inb = (X > 8) & (X < nx - 8) & (Y > 8) & (Y < ny - 8)
        # PSF stars: Ks ~ 12.3-14.5 (AB 14.3-16.5), at least 1.7 mag brighter than anything within 2.5"
        px = 3600 * np.sqrt(abs(np.linalg.det(w.pixel_scale_matrix))); R = np.hypot(X[:, None] - X, Y[:, None] - Y) * px
        nb = np.array([N.m.values[(R[i] < 2.5) & (R[i] > 0)].min(initial=99) for i in range(len(N))])
        k = np.where(inb & N.m.between(14.3, 16.5).values & (nb > N.m.values + 1.7))[0]; k = k[np.argsort(N.m.values[k])][:12]
        if len(k) < 4: return None
        sh = np.zeros(2); st = []
        def resid(q, full=False):
            out = []; fl = []
            for i in k:
                j = np.where((R[i] < 4.5) & (N.m.values < 19.5))[0]; x, y = X[j] + q[4], Y[j] + q[5]; pr = np.where(j == i, np.inf, .3)
                hh = 6; xa, ya = int(round(X[i])) - hh, int(round(Y[i])) - hh
                if xa < 0 or ya < 0 or xa + 2 * hh + 1 > nx or ya + 2 * hh + 1 > ny: continue
                yy, xx = np.mgrid[ya:ya + 2 * hh + 1, xa:xa + 2 * hh + 1]; d = im[ya:ya + 2 * hh + 1, xa:xa + 2 * hh + 1].ravel()
                e = np.sqrt(err ** 2 + (0.03 * np.clip(d - sky, 0, None)) ** 2)
                m = sum(f * moffat(xx - a, yy - b, q[:4]).ravel() for a, b, f in zip(x, y, F[j]))
                A = np.stack([m, np.ones(d.size)], 1) / e[:, None]; co, *_ = np.linalg.lstsq(A, d / e, rcond=None); out.append(np.arcsinh((A @ co - d / e) / 3)); fl.append(co[0])
            return (np.concatenate(out), np.array(fl)) if full else np.concatenate(out)
        s = least_squares(resid, [2.5, 1, 0, 2.8, 0, 0], bounds=([1, .6, -2, 1.5, -2, -2], [8, 1.67, 2, 8, 2, 2]), max_nfev=40)
        _, fl = resid(s.x, True); g = np.median(fl); gs = 1.4826 * np.median(np.abs(fl / g - 1)); p = s.x[:4]; X, Y = X + s.x[4], Y + s.x[5]
        fwhm = 2 * p[0] * np.sqrt(p[1]) * np.sqrt(2 ** (1 / p[3]) - 1) * px; rows = []
        t = L.loc[tid]; it = int(np.argmin(np.hypot((N.ra - t.ra) * .88, N.dec - t.dec)))
        # comparison stars: Oct 7 magnitude within 0.5, nearest neighbors no brighter/closer than the target's within 0.4 mag of light at 1"
        def crowd(i): r = R[i]; o = r > 0; return -2.5 * np.log10((F[o] * np.exp(-(r[o] / 1.0) ** 2)).sum() / F[i] + 1e-3)
        q = np.where(inb & (np.abs(N.m.values - N.m.values[it]) < .5) & (R[it] > 3))[0]; q = q[np.argsort([abs(crowd(i) - crowd(it)) for i in q])][:8] if len(q) else q
        for i, kind in [(it, 'target')] + [(i, 'comp') for i in q]:
            j = np.where((R[i] < 5) & (N.m.values < 20.5) | (np.arange(len(N)) == i))[0]; pr = np.where(j == i, np.inf, np.where(N.m.values[j] < 17, .2, .3))
            co, ce, c2 = fitbox(im, err, X[j], Y[j], F[j] * g, X[i], Y[i], p, pr, 3.0 / px); z = int(np.where(j == i)[0][0])
            rows.append(dict(tid=tid, img=mf, mjd=mjd, kind=kind, cid=i, m_roman=N.m.values[i], f=co[z] / g, fe=ce[z] * np.sqrt(max(1, c2)) / g, f_roman=F[i], fwhm=fwhm, zp_sd=gs, chi2=c2, npsf=len(fl)))
        return rows
    except Exception as e: return [dict(tid=tid, img=mf, kind=f'error {type(e).__name__} {str(e)[:50]}')]

def neighbors():
    import importlib.util; sp = importlib.util.spec_from_file_location('a69', 'analysis/69_new11_absphot.py'); a = importlib.util.module_from_spec(sp); sp.loader.exec_module(a)
    from concurrent.futures import ThreadPoolExecutor
    os.makedirs(C, exist_ok=True); R = pd.read_csv('out/relaxed/new_absphot.csv')
    R = R[(R.plan == 3) & (R.filt == 'F213')].drop_duplicates('tid')
    def f(r):
        p = f'{C}/{r.tid}.parquet'
        if os.path.exists(p): return
        T = a.cat(r.fs, ['ra', 'dec', 'psf_flux']); t = L.loc[r.tid]; T = T[(T.psf_flux > 0) & ((T.ra - t.ra).abs() * .88 < .0105) & ((T.dec - t.dec).abs() < .0105)]
        T = T.assign(m=31.4 - 2.5 * np.log10(T.psf_flux)); T = T[T.m < 21]; T.to_parquet(p)
    with ThreadPoolExecutor(7) as ex: list(ex.map(f, R.itertuples()))

if __name__ == '__main__':
    neighbors(); P = sorted(p for p in glob.glob(f'{D}/*.fits') if len(sys.argv) < 2 or os.path.basename(p).split('_')[0] in sys.argv[1].split(','))
    with ProcessPoolExecutor(4) as ex: R = pd.DataFrame([x for y in ex.map(image, P) if y for x in y])
    print('images', len(P), 'fitted', R[R.kind == 'target'].img.nunique()); print(R[R.kind.str.startswith('error')].kind.value_counts().head()); R = R[~R.kind.str.startswith('error')]
    R.to_csv('out/relaxed/vvv_forced.csv', index=False); o = []
    AP = pd.read_csv('out/relaxed/new_absphot.csv'); AP = AP[AP.filt == 'F213'].groupby(['tid', 'plan']).m.median().unstack()
    for t, g in R.groupby('tid'):
        q = g[g.kind == 'target']; ok = q.fwhm < q.fwhm.quantile(.7) + 1e-6; q = q[ok]; fm = np.average(q.f, weights=1 / q.fe ** 2); e = max(1 / np.sqrt((1 / q.fe ** 2).sum()), 1.4826 * (q.f - q.f.median()).abs().median() / np.sqrt(len(q)))
        c = g[(g.kind == 'comp') & g.img.isin(q.img)]; rr = c.groupby('cid').apply(lambda x: np.average(x.f, weights=1 / x.fe ** 2) / x.f_roman.iloc[0], include_groups=False)
        s = np.sqrt(((rr - 1) ** 2).mean()) if len(rr) else np.nan; f7, f19 = (10 ** (-0.4 * (AP.loc[t, k] - 20)) for k in (3, 5))
        ff = lambda x: 20 - 2.5 * np.log10(x) if x > 0 else np.nan
        o.append(dict(tid=t, nimg=len(q), fwhm=q.fwhm.median(), m_oct7=AP.loc[t, 3], m_oct19=AP.loc[t, 5], m_vvv=ff(fm), m_lo=ff(fm + 2 * np.hypot(e, s * f7)), m_hi=ff(fm - 2 * np.hypot(e, s * f7)), stat=e / f7, comp_bias=rr.median() if len(rr) else np.nan, comp_rms=s, ncomp=len(rr), f_vvv_over_oct7=fm / f7, f_oct19_over_oct7=f19 / f7))
    O = pd.DataFrame(o); O.to_csv('out/relaxed/vvv_forced_summary.csv', index=False); print(O.round(2).to_string(index=False))
