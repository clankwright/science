# Find straight streaks (fast movers, glints, cosmic-ray tracks) in the viewer-pilot area and
# test each with the raw readouts: a cosmic ray deposits its whole track at one instant; a moving
# object lights the track progressively, so the readout in which charge arrives steps along it.
# Input: /tmp/viewer_pilot tiles + meta.json (14_viewer_pilot.py). Output: roman_gc/streaks_area.csv
import sys, os, json, time
sys.path.insert(0, '/home/jovyan/work/roman_gc')
import numpy as np, pandas as pd
from PIL import Image
from astropy.wcs import WCS
from matplotlib.path import Path
from skimage.transform import probabilistic_hough_line
from scipy import ndimage
import known_asteroids as ka, tracklets_v2 as tk, asdf

SRC = '/tmp/viewer_pilot'
meta = json.load(open(f'{SRC}/meta.json'))
NX, NY, T, Z = meta['NX'], meta['NY'], meta['tile'], meta['zmax']
frames = meta['frames']; nf = len(frames)
m = meta['wcs']
w = WCS(naxis=2); w.wcs.ctype = ['RA---TAN', 'DEC--TAN']; w.wcs.crval = [m['ra0'], m['dec0']]
w.wcs.cdelt = [-m['ps'] / 3600, m['ps'] / 3600]; w.wcs.crpix = m['crpix']
B = 2048                    # block size (px)
DIFF = 45                   # threshold on the 0-255 asinh display scale
t0 = time.time()

def block(k, x0, y0):
    out = np.zeros((B, B), np.uint8)
    for ty in range(y0 // T, (y0 + B - 1) // T + 1):
        for tx in range(x0 // T, (x0 + B - 1) // T + 1):
            p = f'{SRC}/f{k}/{Z}/{tx}/{ty}.jpg'
            if os.path.exists(p):
                out[ty * T - y0:ty * T - y0 + T, tx * T - x0:tx * T - x0 + T] = np.asarray(Image.open(p))[:B, :B]
    return out

segs = []
for y0 in range(0, NY, B):
    for x0 in range(0, NX, B):
        St = np.stack([block(k, x0, y0) for k in range(nf)]).astype(np.float32)
        cov = St > 0
        n = cov.sum(0)
        S = St.copy(); S[~cov] = np.nan
        with np.errstate(all='ignore'):
            med = np.nanmedian(S, axis=0)
        for k in range(nf):
            ok = cov[k] & (n >= 3)
            if ok.sum() < 1000: continue
            D = np.where(ok, St[k] - med, 0)
            mask = D > DIFF
            if mask.sum() < 60: continue
            lines = probabilistic_hough_line(mask, threshold=12, line_length=60, line_gap=8, rng=1)
            for (xa, ya), (xb, yb) in lines:
                segs.append(dict(f=k, x0=x0 + xa, y0=y0 + ya, x1=x0 + xb, y1=y0 + yb))
        print(f'block ({x0},{y0}) segments so far {len(segs)}  {time.time() - t0:.0f}s', flush=True)

S = pd.DataFrame(segs)
print('raw segments', len(S), flush=True)
if len(S) == 0:
    raise SystemExit
S['len'] = np.hypot(S.x1 - S.x0, S.y1 - S.y0)
S['ang'] = np.degrees(np.arctan2(S.y1 - S.y0, S.x1 - S.x0)) % 180
# merge collinear overlapping segments of the same frame into streaks
S = S.sort_values(['f', 'ang']).reset_index(drop=True)
parent = list(range(len(S)))
def root(i):
    while parent[i] != i: parent[i] = parent[parent[i]]; i = parent[i]
    return i
for k, g in S.groupby('f'):
    idx = g.index.tolist()
    for a_ in range(len(idx)):
        i = idx[a_]; ri = S.loc[i]
        u = np.array([np.cos(np.radians(ri.ang)), np.sin(np.radians(ri.ang))]); nrm = np.array([-u[1], u[0]])
        for j in idx[a_ + 1:]:
            rj = S.loc[j]
            dang = abs(ri.ang - rj.ang); dang = min(dang, 180 - dang)
            if dang > 6: continue
            pts = np.array([[rj.x0 - ri.x0, rj.y0 - ri.y0], [rj.x1 - ri.x0, rj.y1 - ri.y0]])
            if np.abs(pts @ nrm).max() > 6: continue
            al = pts @ u
            if al.min() > ri.len + 40 or al.max() < -40: continue
            parent[root(j)] = root(i)
S['grp'] = [root(i) for i in range(len(S))]
rows = []
for gid, g in S.groupby('grp'):
    P = np.r_[g[['x0', 'y0']].values, g[['x1', 'y1']].values].astype(float)
    c = P.mean(0); U, s_, Vt = np.linalg.svd(P - c); u = Vt[0]
    al = (P - c) @ u; a, b = c + al.min() * u, c + al.max() * u
    rows.append(dict(f=int(g.f.iloc[0]), xa=a[0], ya=a[1], xb=b[0], yb=b[1], len_px=al.max() - al.min(), nseg=len(g)))
R = pd.DataFrame(rows)
R = R[R.len_px >= 80].reset_index(drop=True)
print('streaks after merge', len(R), flush=True)

# sky positions, exposure, detector, and readout timing
a_tab, polys = ka.load_footprints(meta.get('plan', 3) if 'plan' in meta else 3)
a_tab['expo'] = a_tab.fileSetName.str.rsplit('_', n=2).str[0]
out = []
for i, r in R.iterrows():
    e = frames[int(r.f)]['expo']
    def sky(x, y): return [float(v) for v in w.all_pix2world(x, NY - y, 0)]
    ra_a, de_a = sky(r.xa, r.ya); ra_b, de_b = sky(r.xb, r.yb); ra_c, de_c = sky((r.xa + r.xb) / 2, (r.ya + r.yb) / 2)
    cosd = np.cos(np.radians(de_c))
    pa = np.degrees(np.arctan2((ra_b - ra_a) * cosd, de_b - de_a)) % 360
    res = dict(id=i, frame=int(r.f), expo=e, dt_min=frames[int(r.f)]['dt_min'], ra=ra_c, dec=de_c,
               len_as=r.len_px * m['ps'], pa=pa, nseg=int(r.nseg), fs='', timing='', slope=np.nan, rho=np.nan)
    for j in a_tab.index[a_tab.expo == e]:
        if Path(np.asarray(polys[j])).contains_point((ra_c, de_c)): res['fs'] = a_tab.fileSetName[j]
    if res['fs']:
        try:
            dm = tk.calimg(res['fs'], cache={})
            xa, ya = [float(v) for v in dm.meta.wcs.invert(ra_a, de_a, with_bounding_box=False)]
            xb, yb = [float(v) for v in dm.meta.wcs.invert(ra_b, de_b, with_bounding_box=False)]
            data = np.asarray(dm.data, float)
            Ld = int(np.hypot(xb - xa, yb - ya)); ud = np.array([xb - xa, yb - ya]) / max(Ld, 1); nd = np.array([-ud[1], ud[0]])
            pts = []
            for s in range(0, Ld + 1):
                cands = [np.array([xa, ya]) + s * ud + o * nd for o in (-2, -1, 0, 1, 2)]
                cands = [q for q in cands if 0 <= q[0] < 4088 and 0 <= q[1] < 4088]
                if not cands: continue
                vals = [data[int(round(q[1])), int(round(q[0]))] for q in cands]
                q = cands[int(np.nanargmax(vals))]; pts.append((s, int(round(q[0])), int(round(q[1])), np.nanmax(vals)))
            Pp = np.array(pts)
            bk = np.nanmedian(data[::8, ::8]); sg = 1.4826 * np.nanmedian(np.abs(data[::8, ::8] - bk))
            on = Pp[(Pp[:, 3] - bk) > 6 * sg]
            res['peak_snr'] = float(np.median((on[:, 3] - bk) / sg)) if len(on) else np.nan
            res['fill'] = len(on) / max(len(Pp), 1)          # < 1: dashed or broken
            # diffraction-spike check: a saturated star on the line's extension (up to 40")
            ext = [np.array([xa, ya]) + s * ud for s in np.r_[np.arange(-360, -5), np.arange(Ld + 5, Ld + 360)]]
            hot = 0
            for q in ext:
                xq, yq = int(round(q[0])), int(round(q[1]))
                if 3 <= xq < 4085 and 3 <= yq < 4085:
                    blk = data[yq - 3:yq + 4, xq - 3:xq + 4]
                    if np.isnan(blk).any() or np.nanmax(blk) > bk + 1000 * sg: hot += 1
            res['star_on_line'] = hot
            u_ = tk.fetch(res['fs'] + '_uncal.asdf')
            if u_ is not None and len(on) >= 10:
                d = asdf.open(u_)['roman']['data']
                X = on[:, 1].astype(int) + 4; Y = on[:, 2].astype(int) + 4
                ramp = np.stack([np.asarray(d[k_])[Y, X] for k_ in range(d.shape[0])]).astype(float)
                inc = np.clip(np.diff(ramp, axis=0), 0, None); tot = inc.sum(0)
                good = tot > 0
                tmean = (inc * np.arange(inc.shape[0])[:, None]).sum(0) / np.where(good, tot, 1)   # charge-weighted interval
                from scipy.stats import spearmanr
                rho = spearmanr(on[good, 0], tmean[good]).correlation if good.sum() > 5 else np.nan
                q = np.array_split(np.argsort(on[:, 0]), 4)
                res['timing'] = ' | '.join(f'{tmean[qq].mean():.2f}' for qq in q)
                res['rho'] = rho
                res['spread'] = float(np.ptp([tmean[qq].mean() for qq in q]))
        except Exception as ex:
            res['err'] = f'{type(ex).__name__}: {str(ex)[:80]}'
    out.append(res)
    print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in res.items() if k not in ('fs',)}, flush=True)
O = pd.DataFrame(out)
O.to_csv('/home/jovyan/work/roman_gc/streaks_area.csv', index=False)
print('DONE', len(O), 'streaks;', f'{time.time() - t0:.0f}s', flush=True)
