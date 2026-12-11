# Survey of long straight streaks (fast movers, glints, grazing cosmic rays) in one plan/filter.
# For each detector image A: reproject two other same-filter exposures covering the same sky
# (B1, B2) onto A's pixel grid, take D = min(A - B1, A - B2) in units of A's noise, so stars,
# spikes and nebulosity cancel and only light present in A alone survives. Straight lines of at
# least MIN_AS arcsec are found with a probabilistic Hough transform and merged.
# Output (appended per image, resumable): roman_gc/streak_survey_plan{P}_{F}.csv
# Run on the Nexus: PLAN, FILT globals optional.
import sys, os, time
sys.path.insert(0, '/home/jovyan/work/roman_gc')
import numpy as np, pandas as pd
from scipy.ndimage import map_coordinates
from skimage.transform import probabilistic_hough_line
from matplotlib.path import Path
import known_asteroids as ka, tracklets_v2 as tk

PLAN = globals().get('PLAN', 3); FILT = globals().get('FILT', 'F062')
OUT = f'/home/jovyan/work/roman_gc/streak_survey_plan{PLAN}_{FILT}.csv'
DONE = OUT.replace('.csv', '.done.txt')
MIN_AS, PS, NSIG, DT_MIN, STEP = 15.0, 0.11, 5.0, 40.0, 64
t0 = time.time()

a, polys = ka.load_footprints(PLAN)
a = a[a.optical_element == FILT].copy()
a['expo'] = a.fileSetName.str.rsplit('_', n=2).str[0]
paths = {i: Path(np.asarray(polys[i])) for i in a.index}
done = set(open(DONE).read().split()) if os.path.exists(DONE) else set()
todo = [i for i in a.sort_values('t').index if a.fileSetName[i] not in done]
if globals().get('ONLY'): todo = [i for i in a.index if a.fileSetName[i] in ONLY]
print(f'{len(a)} images, {len(done)} done, {len(todo)} to do', flush=True)

def stats(x):
    s = x[::16, ::16]; s = s[np.isfinite(s)]
    bk = np.median(s); return bk, 1.4826 * np.median(np.abs(s - bk))

def reproject_onto(dmA, dmB, shape):
    """B's data on A's pixel grid (NaN where B has no data)."""
    ny, nx = shape
    cy, cx = np.arange(0, ny + STEP, STEP), np.arange(0, nx + STEP, STEP)
    CX, CY = np.meshgrid(cx, cy)
    ra, de = dmA.meta.wcs(CX.astype(float), CY.astype(float))
    bx, by = dmB.meta.wcs.invert(ra, de, with_bounding_box=False)
    bx = np.asarray(bx, float).reshape(CX.shape); by = np.asarray(by, float).reshape(CX.shape)
    B = np.asarray(dmB.data, np.float32)
    out = np.full(shape, np.nan, np.float32)
    for y0 in range(0, ny, 1024):
        y1 = min(y0 + 1024, ny); gy, gx = np.mgrid[y0:y1, 0:nx]
        sx = map_coordinates(bx, [gy / STEP, gx / STEP], order=1, mode='nearest')
        sy = map_coordinates(by, [gy / STEP, gx / STEP], order=1, mode='nearest')
        v = map_coordinates(B, [sy, sx], order=1, cval=np.nan)
        v[(sx < 0) | (sy < 0) | (sx > B.shape[1] - 1) | (sy > B.shape[0] - 1)] = np.nan
        out[y0:y1] = v
    return out

def merge(lines):
    """Merge collinear, overlapping Hough segments into streaks (pixel coords)."""
    L = []
    for (xa, ya), (xb, yb) in lines:
        L.append([xa, ya, xb, yb, np.degrees(np.arctan2(yb - ya, xb - xa)) % 180, np.hypot(xb - xa, yb - ya)])
    L = np.array(L, float); n = len(L); par = list(range(n))
    def root(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for i in range(n):
        u = np.array([np.cos(np.radians(L[i, 4])), np.sin(np.radians(L[i, 4]))]); nr = np.array([-u[1], u[0]])
        for j in range(i + 1, n):
            da = abs(L[i, 4] - L[j, 4]); da = min(da, 180 - da)
            if da > 5: continue
            P = np.array([[L[j, 0] - L[i, 0], L[j, 1] - L[i, 1]], [L[j, 2] - L[i, 0], L[j, 3] - L[i, 1]]])
            if np.abs(P @ nr).max() > 5: continue
            al = P @ u
            if al.min() > L[i, 5] + 60 or al.max() < -60: continue
            par[root(j)] = root(i)
    out = []
    for g in set(root(i) for i in range(n)):
        idx = [i for i in range(n) if root(i) == g]
        P = np.r_[L[idx, :2], L[idx, 2:4]]; c = P.mean(0)
        _, _, Vt = np.linalg.svd(P - c); u = Vt[0]; al = (P - c) @ u
        out.append((c + al.min() * u, c + al.max() * u, len(idx)))
    return out

for n_, i in enumerate(todo):
    fs = a.fileSetName[i]; ti = time.time()
    try:
        cx, cy = np.asarray(polys[i]).mean(0)
        others = a[(a.expo != a.expo[i]) & (np.abs(a.t - a.t[i]) * 1440 < DT_MIN)]
        cand = [j for j in others.index if paths[j].contains_point((cx, cy))]
        cand = sorted(cand, key=lambda j: abs(a.t[j] - a.t[i]))[:2]
        rows = []
        if cand:
            dmA = tk.calimg(fs, cache={}); A = np.asarray(dmA.data, np.float32)
            bkA, sgA = stats(A)
            Ds = []
            for j in cand:
                dmB = tk.calimg(a.fileSetName[j], cache={}); Bp = reproject_onto(dmA, dmB, A.shape)
                bkB, _ = stats(np.asarray(dmB.data, np.float32))
                Ds.append(((A - bkA) - (Bp - bkB)) / sgA); del dmB, Bp
            D = Ds[0] if len(Ds) == 1 else np.fmin(Ds[0], Ds[1])
            cover = np.isfinite(D)
            mask = np.nan_to_num(D, nan=0) > NSIG
            lines = probabilistic_hough_line(mask, threshold=25, line_length=int(MIN_AS / PS * 0.6), line_gap=15, rng=1) if mask.sum() > 100 else []
            if lines:
                for pa_, pb_, nseg in merge(lines):
                    Lpx = np.hypot(*(pb_ - pa_))
                    if Lpx * PS < MIN_AS: continue
                    u = (pb_ - pa_) / Lpx
                    s = np.arange(0, Lpx + 1)
                    pts = pa_[None, :] + s[:, None] * u[None, :]
                    xi = np.clip(pts[:, 0].round().astype(int), 0, A.shape[1] - 1); yi = np.clip(pts[:, 1].round().astype(int), 0, A.shape[0] - 1)
                    # brightest of +-2 px across the track
                    nr = np.array([-u[1], u[0]]); best = np.full(len(s), -np.inf)
                    for o in (-2, -1, 0, 1, 2):
                        xo = np.clip((pts[:, 0] + o * nr[0]).round().astype(int), 0, A.shape[1] - 1)
                        yo = np.clip((pts[:, 1] + o * nr[1]).round().astype(int), 0, A.shape[0] - 1)
                        best = np.fmax(best, np.nan_to_num(D[yo, xo], nan=-np.inf))
                    lit = best > NSIG
                    # empty (saturated/masked) pixels in A along the line's extension -> likely spike of a bright star
                    ext = np.r_[np.arange(-300, -10), np.arange(Lpx + 10, Lpx + 300)]
                    pe = pa_[None, :] + ext[:, None] * u[None, :]
                    ok = (pe[:, 0] >= 0) & (pe[:, 1] >= 0) & (pe[:, 0] < A.shape[1]) & (pe[:, 1] < A.shape[0])
                    star = 0
                    for xq, yq in pe[ok][::3].astype(int):
                        blk = A[max(yq - 3, 0):yq + 4, max(xq - 3, 0):xq + 4]
                        if (~np.isfinite(blk)).any() or np.nanmax(blk) > bkA + 2000 * sgA: star += 1
                    ra_a, de_a = [float(v) for v in dmA.meta.wcs(*pa_)]; ra_b, de_b = [float(v) for v in dmA.meta.wcs(*pb_)]
                    cosd = np.cos(np.radians(de_a))
                    rows.append(dict(fs=fs, expo=a.expo[i], t=a.t[i], x0=pa_[0], y0=pa_[1], x1=pb_[0], y1=pb_[1],
                                     ra=(ra_a + ra_b) / 2, dec=(de_a + de_b) / 2, len_as=Lpx * PS,
                                     pa=np.degrees(np.arctan2((ra_b - ra_a) * cosd, de_b - de_a)) % 180,
                                     nseg=nseg, fill=float(lit.mean()), snr_med=float(np.median(best[lit])) if lit.any() else np.nan,
                                     snr_max=float(best.max()), star_ext=star, nref=len(cand)))
            del dmA, A, D, Ds, mask
        else:
            cover = None
        if rows:
            pd.DataFrame(rows).to_csv(OUT, mode='a', header=not os.path.exists(OUT), index=False)
        with open(DONE, 'a') as f: f.write(fs + '\n')
        with open(OUT.replace('.csv', '.cover.csv'), 'a') as f: f.write(f"{fs},{float(cover.mean()) if cand else 0.0:.3f}\n")
        print(f'{n_ + 1}/{len(todo)} {fs} refs {len(cand)} streaks {len(rows)} {time.time() - ti:.1f}s total {time.time() - t0:.0f}s', flush=True)
    except Exception as e:
        print('ERR', fs, type(e).__name__, str(e)[:120], flush=True)
print('DONE', time.time() - t0, flush=True)
