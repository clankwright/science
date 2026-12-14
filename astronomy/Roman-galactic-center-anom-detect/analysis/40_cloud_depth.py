# Cloud depth from star counts: in each dark cloud, the stars that survive are the ones in front of it.
# Run on the Nexus after 39_cloud_depth_extract.py. Input roman_gc/cmz/stars.parquet.
import numpy as np, pandas as pd, json
from scipy.ndimage import gaussian_filter, binary_dilation, label
W = '/home/jovyan/work/roman_gc/cmz'
S = pd.read_parquet(f'{W}/stars.parquet')
st = 6 / 3600; le = np.arange(-1.1, 1.1 + st, st); be = np.arange(-0.5, 0.45 + st, st)
def H(m, w=None): return np.histogram2d(S.l[m], S.b[m], [le, be], weights=w)[0]
A = H(np.ones(len(S), bool))
cov = A > 0.2 * np.median(A[A > 0]); cov = ~binary_dilation(~cov, iterations=2)   # detector gaps and bright-star masks out
KC = 17.5
bright = (S.k < KC).values
N = H(bright)
def smooth(X, s): return gaussian_filter(X * cov, s) / np.maximum(gaussian_filter(cov * 1., s), 1e-3)
# background: large-scale smooth, iteratively ignoring obscured cells
w = cov.copy(); Ns = smooth(N, 2)
for it in range(5):
    bg = gaussian_filter(N * w, 40) / np.maximum(gaussian_filter(w * 1., 40), 1e-3)   # sigma 4 arcmin
    w = cov & (Ns > 0.75 * bg)
T = np.where(cov, Ns / bg, np.nan)
# reference color: median color of bright matched stars in unobscured cells near each cloud
il = np.clip(np.digitize(S.l, le) - 1, 0, len(le) - 2); ib = np.clip(np.digitize(S.b, be) - 1, 0, len(be) - 2)
Ts = T[il, ib]; c = S.c.values; k = S.k.values
clouds = {'Sgr C': (-0.57, -0.09), '20 km/s': (-0.12, -0.08), '50 km/s': (-0.02, -0.07), 'Three Little Pigs': (0.10, -0.08),
          'Brick': (0.253, 0.016), 'dust ridge c/d': (0.40, 0.05), 'dust ridge e/f': (0.49, 0.015), 'Sgr B1': (0.50, -0.05), 'Sgr B2': (0.667, -0.036)}
out = {}
for n, (L, B) in clouds.items():
    r = np.hypot(S.l - L, S.b - B).values * 60
    near = (r < 3) & bright
    ref = near & (Ts > 0.9) & (Ts < 1.2)            # clear cells near the cloud
    core = near & (Ts < 0.45)                        # darkest cells near the cloud
    if core.sum() < 20: out[n] = {'core_stars': int(core.sum())}; continue
    # area-normalized densities
    cells = lambda m: np.unique(il[m] * 10000 + ib[m])
    iL, iB = np.divmod(cells(near), 10000)
    ca = (T[iL, iB] < 0.45).sum(); ra = ((T[iL, iB] > 0.9) & (T[iL, iB] < 1.2)).sum()
    bgc = bg[iL, iB][T[iL, iB] < 0.45].mean(); bgr = bg[iL, iB][(T[iL, iB] > 0.9) & (T[iL, iB] < 1.2)].mean()
    dcore = core.sum() / ca / bgc; dref = ref.sum() / ra / bgr
    cr = c[ref & np.isfinite(c)]; cc = c[core & np.isfinite(c)]
    p84 = np.percentile(cr, 84)
    front = core & np.isfinite(c) & (c < p84)       # surviving stars not redder than the clear-sky spread
    f_front = (front.sum() / ca / bgc) / (dref * (cr < p84).mean() * np.isfinite(c[ref]).mean())
    fg = (cr < 0.15).mean()                          # blue foreground disk share in clear cells
    out[n] = dict(core_cells=int(ca), core_stars=int(core.sum()), ref_stars=int(ref.sum()), T_core=round(dcore / dref, 3),
                  f_front=round(f_front, 3), f_front_err=round(f_front / np.sqrt(max(front.sum(), 1)), 3),
                  c_ref_med=round(np.median(cr), 3), c_core_med=round(np.median(cc), 3), fg_share=round(fg, 3),
                  red_in_core=round((cc > p84 + 0.5).mean(), 3))
print(json.dumps(out, indent=1, default=float))
np.save(f'{W}/T6.npy', T); json.dump(out, open(f'{W}/clouds.json', 'w'), indent=1, default=float)
print('bright per 6" cell median', np.median(N[cov]))
