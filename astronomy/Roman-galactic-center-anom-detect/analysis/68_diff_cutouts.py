# Proper difference cutouts for selected stars (argv: tids, comma-separated; output png path).
# Oct 19 (plan 5) F213 image resampled onto the Oct 7 (plan 3) F213 pixel grid through both WCSs (cubic spline),
# then a 7x7 pixel-basis convolution kernel plus constant fitted by least squares mapping Oct 7 -> Oct 19 over a
# 81x81 px stamp with the target (r < 5 px), NaN and very bright pixels masked. Difference = Oct19 - K*Oct7.
# Real variables leave one-signed residuals; registration / PSF mismatch is absorbed by the kernel.
import io, sys, numpy as np, pandas as pd, roman_datamodels as rdm, s3fs, matplotlib
from scipy.ndimage import map_coordinates
matplotlib.use('Agg'); import matplotlib.pyplot as plt
W = '/home/jovyan/work/roman_gc'; V = f'{W}/vet61'; H = 40; S = 20; K = 3
tids = [int(x) for x in sys.argv[1].split(',')]; labels = sys.argv[3].split('|') if len(sys.argv) > 3 else [''] * len(tids)
R = pd.read_parquet(f'{W}/lc/vet62_exposures.parquet'); P = pd.read_parquet(f'{V}/positions.parquet')
pos = P[P.kind == 't0'].set_index('id')[['ra', 'dec']]
fsys = s3fs.S3FileSystem(anon=True)
def load(fs):
    with rdm.open(io.BytesIO(fsys.cat(f'stpubdata/roman/public/1054/L2/{fs}_cal.asdf'))) as dm:
        return np.asarray(dm.data, float), dm.meta.wcs
def diff(tid):
    q = R[(R.tid == tid) & (R.filt == 'F213')]
    a = q[q.plan == 3].sort_values('nc').iloc[-1].fs; b = q[q.plan == 5].sort_values('nc').iloc[-1].fs
    ra, de = pos.loc[tid]
    dA, wA = load(a); dB, wB = load(b)
    x0, y0 = wA.invert(ra, de); ix, iy = int(round(float(x0))), int(round(float(y0)))
    yy, xx = np.mgrid[iy - H:iy + H + 1, ix - H:ix + H + 1]
    A = map_coordinates(dA, [yy.ravel(), xx.ravel()], order=0, cval=np.nan).reshape(yy.shape)
    r_, d_ = wA(xx.ravel().astype(float), yy.ravel().astype(float)); xb, yb = wB.invert(r_, d_)
    Bn = np.nan_to_num(dB, nan=np.nanmedian(dB))
    B = map_coordinates(Bn, [np.asarray(yb), np.asarray(xb)], order=3, cval=np.nan).reshape(yy.shape)
    bad = ~np.isfinite(map_coordinates(dB, [np.asarray(yb), np.asarray(xb)], order=1, cval=np.nan).reshape(yy.shape))
    A = A - np.nanmedian(A); B = B - np.nanmedian(B); A[~np.isfinite(A)] = 0
    # design matrix: shifted copies of A within kernel half-width K
    n = 2 * H + 1; c = slice(K, n - K)
    cols = [A[K + dy:n - K + dy, K + dx:n - K + dx].ravel() for dy in range(-K, K + 1) for dx in range(-K, K + 1)]
    X = np.c_[np.array(cols).T, np.ones(len(cols[0]))]
    yv = B[c, c].ravel(); rr = np.hypot(*(np.mgrid[c, c] - H)).ravel()
    sat = A[c, c].ravel() > np.nanpercentile(A, 99.7)
    ok = np.isfinite(yv) & ~bad[c, c].ravel() & (rr >= 5) & ~sat
    for _ in range(3):
        co, *_ = np.linalg.lstsq(X[ok], yv[ok], rcond=None); res = yv - X @ co
        s = 1.4826 * np.median(np.abs(res[ok])); ok &= np.abs(res) < 5 * s
    D = (yv - X @ co).reshape(n - 2 * K, n - 2 * K); D[bad[c, c]] = np.nan
    m = n // 2 - K
    return A[c, c][m - S:m + S + 1, m - S:m + S + 1], B[c, c][m - S:m + S + 1, m - S:m + S + 1], D[m - S:m + S + 1, m - S:m + S + 1], s
fig, ax = plt.subplots(len(tids), 3, figsize=(6.6, 2.35 * len(tids) + 0.4))
ax = np.atleast_2d(ax)
for i, t in enumerate(tids):
    for j in range(3): ax[i, j].axis('off')
    try:
        A, B, D, s = diff(t)
        v = (np.nanpercentile(A, 1), np.nanmax(A[S - 3:S + 4, S - 3:S + 4]) * 1.1)
        ax[i, 0].imshow(A, origin='lower', cmap='gray', vmin=v[0], vmax=v[1]); ax[i, 1].imshow(B, origin='lower', cmap='gray', vmin=v[0], vmax=v[1])
        lim = max(np.nanmax(np.abs(D[S - 4:S + 5, S - 4:S + 5])), 8 * s)
        ax[i, 2].imshow(D, origin='lower', cmap='RdBu_r', vmin=-lim, vmax=lim)
        ax[i, 0].set_title(f'{t}  {labels[i]}', fontsize=7.5, loc='left')
    except Exception as e:
        ax[i, 0].set_title(f'{t} error {type(e).__name__}: {str(e)[:40]}', fontsize=7, loc='left')
fig.suptitle('F213: Oct 7 | Oct 19 | PSF-matched difference (red = brighter Oct 19)', fontsize=8.5)
fig.tight_layout(); fig.savefig(sys.argv[2], dpi=110); print('saved', sys.argv[2])
