# Dust grid for viz/dust_terrain: median F184-F213 of stars with 14.5 < F213 < 18.5 in 1.5' cells,
# from the 662k-star sample (plan 5 + plan 3 gap fill, viz/color_depth/stars.json); light Gaussian smoothing.
# Height = reddening above the clearest cell; F213 dimming = 2.75 x reddening (extinction ratio from the red clump).
import json, base64, numpy as np
from scipy.ndimage import gaussian_filter
S = json.load(open('viz/color_depth/stars.json')); q = np.frombuffer(base64.b64decode(S['q']), '<i2').reshape(-1, 4)
l, b, k, c = q[:, 0] / 1e4, q[:, 1] / 1e4, q[:, 2] / 1000, q[:, 3] / 1e4
st = 1.5 / 60; L0, B0 = l.min(), b.min()
nx, ny = int(np.ceil((l.max() - L0) / st)), int(np.ceil((b.max() - B0) / st))
ix = np.minimum(((l - L0) / st).astype(int), nx - 1); iy = np.minimum(((b - B0) / st).astype(int), ny - 1)
m = (k > 14.5) & (k < 18.5)
H = np.full((ny, nx), np.nan); N = np.zeros((ny, nx))
cell = iy * nx + ix
order = np.argsort(cell[m]); cs = cell[m][order]; cc = c[m][order]
u, start, cnt = np.unique(cs, return_index=True, return_counts=True)
for j, s0, n in zip(u, start, cnt):
    if n >= 8: H.flat[j] = np.median(cc[s0:s0 + n])
    N.flat[j] = n
ok = np.isfinite(H)
w = gaussian_filter(ok.astype(float), 1.0); Hs = gaussian_filter(np.where(ok, H, 0), 1.0) / np.maximum(w, 1e-6)
Hs[w < 0.25] = np.nan
# keep the plan 5 field only (the plan 3 fill ring past its edge is sparse and biases the edge cells)
gl = L0 + (np.arange(nx) + .5) * st; gb = B0 + (np.arange(ny) + .5) * st
Hs[:, (gl < -1.27) | (gl > 1.70)] = np.nan; Hs[(gb < -2.03) | (gb > 1.20), :] = np.nan
Hs[w < 0.6] = np.nan
ref = np.nanpercentile(Hs, 0.5); E = Hs - ref
print('grid', nx, ny, 'cells', ok.sum(), 'E range', np.nanmin(E).round(2), np.nanpercentile(E, [50, 99]).round(2), np.nanmax(E).round(2), 'ref', round(ref, 3))
Nall = np.bincount(cell, minlength=nx * ny).reshape(ny, nx)
r = lambda a, d: [None if not np.isfinite(v) else round(float(v), d) for v in a.ravel()]
json.dump({'nx': nx, 'ny': ny, 'l0': float(L0), 'b0': float(B0), 'step': st, 'E': r(E, 3), 'n': Nall.ravel().tolist(), 'R': 2.75},
          open('viz/dust_terrain/dust.json', 'w'))
