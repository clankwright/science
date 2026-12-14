# Extract all plan 5 (Oct 19-20) F213 stars in the central molecular zone, with F184 color where matched.
# Run on the Nexus: python 39_cloud_depth_extract.py -> roman_gc/cmz/stars.parquet
import glob, os
import numpy as np, pandas as pd
from scipy.spatial import cKDTree
W = '/home/jovyan/work/roman_gc'; O = f'{W}/cmz'; os.makedirs(O, exist_ok=True)
R = np.array([[-0.0548755604162154, -0.8734370902348850, -0.4838350155487132],
              [0.4941094278755837, -0.4448296299600112, 0.7469822444972189],
              [-0.8676661490190047, -0.1980763734312015, 0.4559837761750669]])
def lb(ra, dec):
    ra, dec = np.radians(ra), np.radians(dec)
    g = R @ np.stack([np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)])
    l = np.degrees(np.arctan2(g[1], g[0])); return np.where(l > 180, l - 360, l), np.degrees(np.arcsin(g[2]))
def load(f):
    T = pd.concat([pd.read_parquet(p, columns=['ra', 'dec', 'm5', 'e5']) for p in sorted(glob.glob(f'{W}/lc_out/{f}_*.parquet'))])
    l, b = lb(T.ra.values, T.dec.values); m = (abs(l) < 1.1) & (b > -0.5) & (b < 0.45)
    return l[m], b[m], T.m5.values[m], T.e5.values[m]
lk, bk, k, ek = load('F213'); lh, bh, h, eh = load('F184')
d, i = cKDTree(np.column_stack([lh, bh]) * 3600).query(np.column_stack([lk, bk]) * 3600, distance_upper_bound=0.1)
ok = np.isfinite(d); c = np.full(len(k), np.nan); c[ok] = h[i[ok]] - k[ok]
eh2 = np.full(len(k), np.nan); eh2[ok] = eh[i[ok]]
pd.DataFrame({'l': lk, 'b': bk, 'k': k.astype('f4'), 'ek': ek.astype('f4'), 'c': c.astype('f4'), 'eh': eh2.astype('f4')}).to_parquet(f'{O}/stars.parquet')
print('F213', len(k), 'matched', ok.sum())
