# Sample of plan 5 (Oct 19-20) stars with F184 and F213, for a 3D view with depth from color (dust).
# Run on the Nexus: python 36_color_depth.py  -> roman_gc/cdepth/stars.json
import glob, os, json, base64
import numpy as np, pandas as pd
from scipy.spatial import cKDTree
W = '/home/jovyan/work/roman_gc'; O = f'{W}/cdepth'; os.makedirs(O, exist_ok=True)
R = np.array([[-0.0548755604162154, -0.8734370902348850, -0.4838350155487132],
              [0.4941094278755837, -0.4448296299600112, 0.7469822444972189],
              [-0.8676661490190047, -0.1980763734312015, 0.4559837761750669]])
def lb(ra, dec):
    ra, dec = np.radians(ra), np.radians(dec)
    g = R @ np.stack([np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)])
    l = np.degrees(np.arctan2(g[1], g[0])); return np.where(l > 180, l - 360, l), np.degrees(np.arcsin(g[2]))
def load(f):
    T = pd.concat([pd.read_parquet(p, columns=['ra', 'dec', 'm5', 'e5']) for p in sorted(glob.glob(f'{W}/lc_out/{f}_*.parquet'))])
    T = T[T.e5 < 0.05]; l, b = lb(T.ra.values, T.dec.values); return l, b, T.m5.values
lh, bh, h = load('F184'); lk, bk, k = load('F213')
d, i = cKDTree(np.column_stack([lh, bh]) * 3600).query(np.column_stack([lk, bk]) * 3600, distance_upper_bound=0.1)
ok = np.isfinite(d); l, b, k, c = lk[ok], bk[ok], k[ok], h[i[ok]] - k[ok]
print('matched', ok.sum())
s = np.random.default_rng(1).choice(len(l), 450000, replace=False)
q = np.column_stack([l[s] * 1e4, b[s] * 1e4, k[s] * 1000, np.clip(c[s], -3, 3) * 1e4]).round().astype('<i2')
json.dump({'n': len(s), 'q': base64.b64encode(q.tobytes()).decode()}, open(f'{O}/stars.json', 'w'))
print('pct c', np.percentile(c, [1, 5, 25, 50, 75, 95, 99]).round(2), 'pct k', np.percentile(k, [1, 50, 99]).round(2))
