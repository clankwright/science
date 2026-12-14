# Cloud depth, unbiased: choose dark cells with half the stars, measure transmission with the other half.
# An opaque cloud flattens to a floor = share of stars in front of it. Run on the Nexus after 40_cloud_depth.py.
import numpy as np, pandas as pd, json
from scipy.ndimage import gaussian_filter, binary_dilation
W = '/home/jovyan/work/roman_gc/cmz'
S = pd.read_parquet(f'{W}/stars.parquet')
st = 6 / 3600; le = np.arange(-1.1, 1.1 + st, st); be = np.arange(-0.5, 0.45 + st, st)
def H(m): return np.histogram2d(S.l[m], S.b[m], [le, be])[0]
A = H(np.ones(len(S), bool)); cov = A > 0.2 * np.median(A[A > 0]); cov = ~binary_dilation(~cov, iterations=2)
half = (np.arange(len(S)) % 2 == 0)
def tmap(m, sm=1.5):
    N = H(m); Ns = gaussian_filter(N * cov, sm) / np.maximum(gaussian_filter(cov * 1., sm), 1e-3); w = cov.copy()
    for it in range(5):
        bg = gaussian_filter(N * w, 40) / np.maximum(gaussian_filter(w * 1., 40), 1e-3); w = cov & (Ns > 0.75 * bg)
    return N, Ns, bg
k = S.k.values; c = S.c.values
Ns_sel = tmap(half & (k < 17.5))[1:]; Tsel = Ns_sel[0] / Ns_sel[1]
il = np.clip(np.digitize(S.l, le) - 1, 0, len(le) - 2); ib = np.clip(np.digitize(S.b, be) - 1, 0, len(be) - 2)
lc = (le[:-1] + le[1:]) / 2; bc = (be[:-1] + be[1:]) / 2; LL, BB = np.meshgrid(lc, bc, indexing='ij')
clouds = {'Sgr C': (-0.57, -0.09), '20 km/s': (-0.12, -0.08), '50 km/s': (-0.02, -0.07), 'Three Little Pigs': (0.10, -0.08),
          'Brick': (0.253, 0.016), 'dust ridge c/d': (0.40, 0.05), 'dust ridge e/f': (0.49, 0.015), 'Sgr B1': (0.50, -0.05), 'Sgr B2': (0.667, -0.036)}
out = {}
for n, (L, B) in clouds.items():
    reg = cov & (np.hypot(LL - L, BB - B) * 60 < 3)
    t = Tsel[reg]; q = np.quantile(t, [0.05, 0.15, 0.3, 0.5]); row = {'cells': int(reg.sum())}
    for name, lo, hi in [('d05', 0, q[0]), ('d05_15', q[0], q[1]), ('d15_30', q[1], q[2]), ('d30_50', q[2], q[3])]:
        cm = reg & (Tsel >= lo) & (Tsel < hi) if lo > 0 else reg & (Tsel < hi)
        ins = cm[il, ib] & ~half
        r = {}
        for kc in (16.5, 17.5):
            m = ins & (k < kc); bgm = tmap(~half & (k < kc))[2]
            exp = bgm[cm].sum(); r[f'T{kc}'] = round(m.sum() / exp, 3); r[f'n{kc}'] = int(m.sum())
        cc = c[ins & (k < 17.5) & np.isfinite(c)]; r['c_med'] = round(float(np.median(cc)), 3) if len(cc) else None
        row[name] = r
    ref = reg & (Tsel > 0.9) & (Tsel < 1.15); cr = c[ref[il, ib] & ~half & (k < 17.5) & np.isfinite(c)]
    row['c_ref_med'] = round(float(np.median(cr)), 3)
    out[n] = row
for n, r in out.items():
    print(f"{n:18s} cells {r['cells']:5d} c_ref {r['c_ref_med']:.2f} | " + ' | '.join(
        f"{d}: T17.5 {r[d]['T17.5']:.2f} (n{r[d]['n17.5']}) T16.5 {r[d]['T16.5']:.2f} c {r[d]['c_med']}" for d in ['d05', 'd05_15', 'd15_30', 'd30_50']))
json.dump(out, open(f'{W}/cloud_floor.json', 'w'), indent=1, default=float)
