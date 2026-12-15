# Inputs for the cloud depth model (43_cloud_depth_model.py). Run on the Nexus after 39_cloud_depth_extract.py.
# NOT YET RUN (2026-12-14: Nexus login expired). Writes roman_gc/cmz/cloud_depth_data.json.
# Per cloud:
#  - robustness grid of the transmission floor: radius 2/3/4', cut 16.5/17.5, smoothing 1.0/1.5/2.5 cells,
#    darkest 5%/10% of cells (same split-half method as 41_cloud_floor.py);
#  - where the darkest cells sit: centroid offset from the catalog position, share within 1.5';
#  - detector coverage within 1' of the cloud center (the Brick center lies in a gap);
#  - color split of the survivors (F184-F213 = c): foreground-disk-like (c < c_fg), clear-sky-like,
#    and leaked from behind (redder than the clear-sky 97.5th percentile). Tfront = T x (1 - leak share).
#  - foreground-disk share of clear-sky stars: share with c < c_fg (c_fg set from the clear-sky color
#    histogram valley; printed for checking).
import json
import numpy as np, pandas as pd
from scipy.ndimage import gaussian_filter, binary_dilation
W = '/home/jovyan/work/roman_gc/cmz'
S = pd.read_parquet(f'{W}/stars.parquet')
k = S.k.values; c = S.c.values
st = 6 / 3600; le = np.arange(-1.1, 1.1 + st, st); be = np.arange(-0.5, 0.45 + st, st)
lc = (le[:-1] + le[1:]) / 2; bc = (be[:-1] + be[1:]) / 2; LL, BB = np.meshgrid(lc, bc, indexing='ij')
il = np.clip(np.digitize(S.l, le) - 1, 0, len(le) - 2); ib = np.clip(np.digitize(S.b, be) - 1, 0, len(be) - 2)
def H(m): return np.histogram2d(S.l[m], S.b[m], [le, be])[0]
A = H(np.ones(len(S), bool))
# 41_cloud_floor.py masked cells with < 0.2 x median stars (all magnitudes), dilated 2 cells. At ~7 stars per
# 6" cell that also masks opaque cloud cores (synthetic test: a 70%-deep 1.8' hole was masked entirely).
# Gentler mask here: a cell is a gap only if its 3x3 block holds no star at all; dilated 1 cell.
cov_old = ~binary_dilation(~(A > 0.2 * np.median(A[A > 0])), iterations=2)
from scipy.ndimage import uniform_filter
cov = ~binary_dilation(uniform_filter(A, 3) * 9 < 0.5, iterations=1)
half = (np.arange(len(S)) % 2 == 0)
def tmap(m, sm):
    N = H(m); Ns = gaussian_filter(N * cov, sm) / np.maximum(gaussian_filter(cov * 1., sm), 1e-3); w = cov.copy()
    for it in range(5):
        bg = gaussian_filter(N * w, 40) / np.maximum(gaussian_filter(w * 1., 40), 1e-3); w = cov & (Ns > 0.75 * bg)
    return Ns, bg
clouds = {'Sgr C': (-0.57, -0.09), '20 km/s': (-0.12, -0.08), '50 km/s': (-0.02, -0.07), 'Three Little Pigs': (0.10, -0.08),
          'Brick': (0.253, 0.016), 'dust ridge c/d': (0.40, 0.05), 'dust ridge e/f': (0.49, 0.015), 'Sgr B1': (0.50, -0.05),
          'Sgr B2': (0.667, -0.036)}
# clear-sky color histogram (whole field, cells near background) to set the foreground color cut
Ns0, bg0 = tmap(half & (k < 17.5), 1.5); clear = cov & (Ns0 / bg0 > 0.9) & (Ns0 / bg0 < 1.15)
cc = c[clear[il, ib] & ~half & (k < 17.5) & np.isfinite(c)]
h, e = np.histogram(cc, np.arange(-0.3, 1.6, 0.05)); print('clear-sky color histogram (F213<17.5):')
for a, n in zip(e, h): print(f'  {a:5.2f} {n}')
sub = (e[:-1] > 0.0) & (e[:-1] < 0.5); c_fg = float(e[:-1][sub][np.argmin(h[sub])] + 0.025)
print('c_fg (valley) =', c_fg, '| NaN color share among F213<17.5:', round(float(np.isnan(c[k < 17.5]).mean()), 3))
out = {'c_fg': c_fg, 'clouds': {}}
grid = [(R, cut, sm, q) for R in (2, 3, 4) for cut in (16.5, 17.5) for sm in (1.0, 1.5, 2.5) for q in (0.05, 0.10)]
cache = {}
for n, (L0, B0) in clouds.items():
    d = np.hypot(LL - L0, BB - B0) * 60; row = {'l': L0, 'b': B0, 'grid': [], 'cov_1arcmin': float(cov[d < 1].mean()), 'cov_old_1arcmin': float(cov_old[d < 1].mean())}
    for R, cut, sm, q in grid:
        key = (cut, sm)
        if key not in cache: cache[key] = (tmap(half & (k < cut), sm), tmap(~half & (k < cut), sm)[1])
        (NsA, bgA), bgB = cache[key]; Tsel = NsA / bgA
        reg = cov & (d < R); thr = np.quantile(Tsel[reg], q); cm = reg & (Tsel < thr)
        ins = cm[il, ib] & ~half & (k < cut); T = ins.sum() / bgB[cm].sum()
        g = {'R': R, 'cut': cut, 'sm': sm, 'q': q, 'T': round(float(T), 3), 'n': int(ins.sum()), 'exp': round(float(bgB[cm].sum()), 1),
             'cen_off_arcmin': round(float(np.hypot(LL[cm].mean() - L0, BB[cm].mean() - B0) * 60), 2),
             'share_within_1.5': round(float((d[cm] < 1.5).mean()), 2)}
        if (R, cut, sm, q) == (3, 17.5, 1.5, 0.05):
            ref = reg & (Tsel > 0.9) & (Tsel < 1.15); cr = c[ref[il, ib] & ~half & (k < cut)]
            cs = c[ins]; crf = cr[np.isfinite(cr)]
            if len(crf) < 200: crf = cc  # too few local clear-sky stars: use the whole-field clear sky
            hi = np.quantile(crf, 0.975)
            leak = float((cs[np.isfinite(cs)] > hi).mean() - 0.025) if np.isfinite(cs).any() else 0.
            leak = max(leak, 0.); nan_s = float(np.isnan(cs).mean()); nan_r = float(np.isnan(cr).mean())
            ffg = float((crf < c_fg).mean()); ffg_s = float((cs[np.isfinite(cs)] < c_fg).mean())
            row.update(T=g['T'], n=g['n'], leak_share=round(leak, 3), nan_surv=round(nan_s, 3), nan_ref=round(nan_r, 3),
                       ffg_ref=round(ffg, 3), fg_share_surv=round(ffg_s, 3), c_ref_med=round(float(np.median(crf)), 3),
                       c_surv_med=round(float(np.nanmedian(cs)), 3) if np.isfinite(cs).any() else None)
        row['grid'].append(g)
    Ts = np.array([g['T'] for g in row['grid']])
    row['T_grid_med'] = round(float(np.median(Ts)), 3); row['T_grid_16_84'] = np.percentile(Ts, [16, 84]).round(3).tolist()
    # inputs for 43_cloud_depth_model.py
    Tsys = (row['T_grid_16_84'][1] - row['T_grid_16_84'][0]) / 2; Tp = row['T'] / np.sqrt(max(row['n'], 1))
    row['Tfront'] = round(row['T'] * (1 - row['leak_share']), 3); row['Tfront_err'] = round(float(np.hypot(Tsys, Tp)), 3)
    row['ffg_lo'] = round(row['ffg_ref'] * 0.5, 3); row['ffg_hi'] = round(row['ffg_ref'] * 1.5, 3)
    out['clouds'][n] = row
    print(f"{n:17s} T {row['T']:.2f} (grid {row['T_grid_med']:.2f}, 16-84 {row['T_grid_16_84']}) leak {row['leak_share']:.2f} "
          f"Tfront {row['Tfront']:.2f}+-{row['Tfront_err']:.2f} ffg_ref {row['ffg_ref']:.2f} fg_surv {row['fg_share_surv']:.2f} "
          f"cov1' {row['cov_1arcmin']:.2f} (old mask {row['cov_old_1arcmin']:.2f}) cen_off {row['grid'][-1]['cen_off_arcmin']}'", flush=True)
json.dump(out, open(f'{W}/cloud_depth_data.json', 'w'), indent=1, default=float)
