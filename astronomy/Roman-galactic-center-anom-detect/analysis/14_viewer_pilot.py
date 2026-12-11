# Full-resolution blink viewer for one area of sky (pilot for rendering the whole dataset).
# Area: the 18-detector footprint of one exposure. Frames: every same-filter exposure of the
# same plan that overlaps the area within +-DT_MIN minutes. Each detector image is reprojected
# onto one TAN grid (0.11"/px), stretched, and cut into a Leaflet tile pyramid (JPEG). Tracklet
# markers go to markers.json, keyed by frame. Output: a zip in roman_gc plus timing in stats.json.
# Run on the Nexus: exec(open('14_viewer_pilot.py').read()) with REF_EXPO set, or as is.
import sys, os, time, json, shutil, zipfile
sys.path.insert(0, '/home/jovyan/work/roman_gc')
import numpy as np, pandas as pd
from astropy.wcs import WCS
from scipy.ndimage import map_coordinates
from PIL import Image
import known_asteroids as ka, tracklets_v2 as tk

W = '/home/jovyan/work/roman_gc'
PLAN, FILT = 3, 'F062'
REF_EXPO = globals().get('REF_EXPO', 'r0105403003001001011_0001')   # contains candidate #29330
DT_MIN = 20.0
PS = 0.11                     # arcsec per output pixel (native)
TILE = 256
OUT = '/tmp/viewer_pilot'     # local disk; zipped to EFS at the end
STEP = 64                     # coarse grid step for the detector-pixel mapping

t_start = time.time(); stats = dict(ref=REF_EXPO, plan=PLAN, filt=FILT, det_times=[])
shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT)

a, polys = ka.load_footprints(PLAN)
a = a.reset_index(drop=True)
a['expo'] = a.fileSetName.str.rsplit('_', n=2).str[0]
ref = a[a.expo == REF_EXPO]
t0 = ref.t.min()
corners = np.vstack([np.asarray(polys[i]) for i in ref.index])        # (ra, dec) vertices
ra0, dec0 = np.mean(corners[:, 0]), np.mean(corners[:, 1])
from matplotlib.path import Path as _P
_refp = [_P(np.asarray(polys[i])) for i in ref.index]
_near = a[(a.optical_element == FILT) & (np.abs(a.t - t0) * 1440 < DT_MIN)]
_ov = {a.expo[i] for i in _near.index if any(rp.intersects_path(_P(np.asarray(polys[i])), filled=True) for rp in _refp)}
SEL_EXPOS = sorted(_ov)
corners = np.vstack([np.asarray(polys[i]) for i in _near.index if a.expo[i] in _ov])   # union of those shots
print('shots overlapping the reference shot', len(SEL_EXPOS), flush=True)

# output grid: TAN, rotated so the detector array's long side runs along x (fewest blank corners)
w = WCS(naxis=2); w.wcs.ctype = ['RA---TAN', 'DEC--TAN']; w.wcs.crval = [ra0, dec0]
w.wcs.cdelt = [-PS / 3600, PS / 3600]; w.wcs.crpix = [0, 0]
px, py = w.all_world2pix(corners[:, 0], corners[:, 1], 0)            # north-up pixel frame
best = None
for th_ in np.radians(np.arange(0, 180, 0.25)):                      # minimum-area bounding rectangle
    xr = px * np.cos(th_) + py * np.sin(th_); yr = -px * np.sin(th_) + py * np.cos(th_)
    ar = np.ptp(xr) * np.ptp(yr)
    if best is None or ar < best[0]: best = (ar, th_, np.ptp(xr), np.ptp(yr))
ROT = best[1] if best[2] >= best[3] else best[1] + np.pi / 2      # long side horizontal
ROT = (ROT + np.pi / 2) % np.pi - np.pi / 2                         # smallest turn, -90..90 deg
w.wcs.pc = [[np.cos(ROT), -np.sin(ROT)], [np.sin(ROT), np.cos(ROT)]]
px, py = w.all_world2pix(corners[:, 0], corners[:, 1], 0)
print('canvas rotation', round(float(np.degrees(ROT)), 2), 'deg', flush=True)
x0, y0 = np.floor(px.min()) - 50, np.floor(py.min()) - 50
NX, NY = int(np.ceil(px.max() - x0)) + 50, int(np.ceil(py.max() - y0)) + 50
w.wcs.crpix = [1 - x0, 1 - y0]                                          # shift so the grid starts at 0
NX = int(np.ceil(NX / TILE) * TILE); NY = int(np.ceil(NY / TILE) * TILE)
stats.update(NX=NX, NY=NY, ra0=ra0, dec0=dec0)
print('grid', NX, NY, f'{NX * NY / 1e6:.0f} Mpx', flush=True)

# frames: same-filter exposures overlapping the grid within DT_MIN
from matplotlib.path import Path
gpoly = Path(np.c_[[0, NX, NX, 0], [0, 0, NY, NY]])
cand = a[(a.optical_element == FILT) & (np.abs(a.t - t0) * 1440 < DT_MIN) & a.expo.isin(SEL_EXPOS)].copy()
keep = []
for i in cand.index:
    vx, vy = w.all_world2pix(np.asarray(polys[i])[:, 0], np.asarray(polys[i])[:, 1], 0)
    inside = gpoly.contains_points(np.c_[vx, vy]).any() or Path(np.c_[vx, vy]).contains_points([[NX / 2, NY / 2]]).any() \
        or ((vx.max() > 0) & (vx.min() < NX) & (vy.max() > 0) & (vy.min() < NY))
    if inside: keep.append(i)
cand = cand.loc[keep]
expos = cand.groupby('expo').t.min().sort_values()
frames = list(expos.index)
stats['frames'] = [dict(expo=e, t=float(expos[e]), dt_min=float((expos[e] - t0) * 1440),
                        ndet=int((cand.expo == e).sum())) for e in frames]
print('frames', len(frames), 'detector images', len(cand), flush=True)

CANVAS = {}; SAT = {}
DETINFO = []; FRINFO = {}                          # per detector image / per frame metadata for the panel
# pixel classes: 1 saturated star core, 2 particle event (snowball / heavy hit: saturated blob on plain
# background), 3 cosmic-ray hit (own jump detection on the raw ramp), 4 static detector defect
STATIC_BITS = (1 << 10) | (1 << 11)            # DEAD, HOT (plus any empty pixel not saturated, below)
CLS_STATS = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0, 6: 0}
# streaks from the plan 3 survey (analysis/17_streak_survey.py, filtered), plus two studied by hand
STREAKS = pd.read_csv(f'{W}/streak_survey_plan{PLAN}_{FILT}_final.csv') if os.path.exists(f'{W}/streak_survey_plan{PLAN}_{FILT}_final.csv') else pd.DataFrame(columns=['fs', 'x0', 'y0', 'x1', 'y1', 'len_as'])
STREAKS = pd.concat([STREAKS[['fs', 'x0', 'y0', 'x1', 'y1', 'len_as']], pd.DataFrame([
    dict(fs='r0105403003001001011_0003_wfi02_f062', x0=1357.0, y0=2445.0, x1=891.0, y1=2357.0, len_as=51.2),
    dict(fs='r0105403003001001011_0003_wfi06_f062', x0=1191.0, y0=944.0, x1=1302.0, y1=833.0, len_as=22.3)])], ignore_index=True)
SMARK = []                                        # streak markers on the output grid
from scipy.ndimage import label as _label, find_objects as _fobj, binary_dilation as _dil
import jumps as _jp

PERS = {}                                         # detector -> union of earlier saturated pixels
from scipy.ndimage import binary_erosion as _ero

def classify_pixels(fs, dm, data, bk, sg):
    """Classes: 1 star core, 2 saturated hit, 3 cosmic ray, 4 defect/empty, 5 possible persistence
    (pixels saturated in an earlier exposure on the same detector), 6 guide-window strip."""
    dq = np.asarray(dm.dq).astype(np.int64)
    cls = np.zeros(data.shape, np.uint8)
    sat = (dq & 2) > 0
    cls[((dq & STATIC_BITS) > 0) | (~np.isfinite(data) & ~sat)] = 4
    try:                                            # cosmic rays: single-interval jumps on the raw ramp
        u = _jp.open_uncal(fs)
        if u is not None:
            J = _jp.jumps(u, nsig=8.0)
            R = np.asarray(u.data, np.float32); tot = R[-1] - R[0]; del R
            # a cosmic ray puts most of the pixel's charge into one interval; stars accumulate steadily
            m = (J['flag'] & (J['size'] > 0.6 * np.maximum(tot, 1)))[4:-4, 4:-4]
            cls[m & (cls == 0)] = 3
            del u, J
        else:
            print('  no raw file for', fs, flush=True)
    except Exception as e:
        print('  jump check failed', fs, type(e).__name__, str(e)[:80], flush=True)
    lab, n = _label(sat, structure=np.ones((3, 3)))
    for j, sl in enumerate(_fobj(lab)):
        if sl is None: continue
        y0, y1 = max(sl[0].start - 10, 0), min(sl[0].stop + 10, data.shape[0])
        x0, x1 = max(sl[1].start - 10, 0), min(sl[1].stop + 10, data.shape[1])
        blob = lab[y0:y1, x0:x1] == j + 1
        ring = _dil(blob, iterations=2) & ~blob               # immediate neighbors of the blob
        rv = data[y0:y1, x0:x1][ring]; rv = rv[np.isfinite(rv)]
        star = rv.size > 0 and np.median(rv) > bk + 20 * sg     # star cores: neighbors >= ~70 sigma; hits: ~0
        cls[y0:y1, x0:x1][blob] = 1 if star else 2
    det = fs.split('_')[-2]; satnow = cls == 1
    if det in PERS:
        cls[_dil(PERS[det], iterations=2) & (cls == 0)] = 5
        PERS[det] |= satnow
    else:
        PERS[det] = satnow.copy()
    gw = ((dq >> 4) & 1).astype(bool)
    if gw.any(): cls[gw & (cls == 0)] = 6                 # whole guide-window strip (tinted in the video)
    for c in CLS_STATS: CLS_STATS[c] = CLS_STATS.get(c, 0) + int((cls == c).sum())
    return cls
for k, e in enumerate(frames):
    canvas = np.lib.format.open_memmap(f'/tmp/frame{k}.npy', mode='w+', dtype=np.uint8, shape=(NY, NX))
    satmap = np.lib.format.open_memmap(f'/tmp/sat{k}.npy', mode='w+', dtype=np.uint8, shape=(NY, NX))
    for i in cand.index[cand.expo == e]:
        td = time.time()
        fs = a.fileSetName[i]
        dm = tk.calimg(fs, cache={})
        if dm is None:
            print('  missing', fs, flush=True); continue
        data = np.asarray(dm.data, dtype=np.float32)
        samp = data[::16, ::16]; samp = samp[np.isfinite(samp)]
        bk = np.median(samp); sg = 1.4826 * np.median(np.abs(samp - bk))
        # Pixels are drawn as the pipeline left them (empty = black). Artifacts are classified per
        # pixel into a separate lossless map that the video colors (see classify_pixels).
        satpix = classify_pixels(fs, dm, data, bk, sg)
        unit = str(getattr(dm.data, 'unit', '') or 'DN/s')
        vxp, vyp = w.all_world2pix(np.asarray(polys[i])[:, 0], np.asarray(polys[i])[:, 1], 0)
        DETINFO.append(dict(f=k, det=fs.split('_')[-2][3:], bk=float(bk), sg=float(sg), unit=unit,
                            poly=[[round(float(px_), 1), round(float(NY - py_), 1)] for px_, py_ in zip(vxp, vyp)]))
        if k not in FRINFO:
            ex = dm.meta.exposure; wi = dm.meta.wcsinfo
            FRINFO[k] = dict(utc=str(ex.start_time.isot)[:19].replace('T', ' '),
                             ra_ref=float(getattr(wi, 'ra_ref', np.nan)), dec_ref=float(getattr(wi, 'dec_ref', np.nan)))
        for _, st in STREAKS[STREAKS.fs == fs].iterrows():
            ra_, de_ = dm.meta.wcs([st.x0, st.x1], [st.y0, st.y1])
            gx_, gy_ = w.all_world2pix(np.asarray(ra_, float), np.asarray(de_, float), 0)
            SMARK.append(dict(f=k, x0=round(float(gx_[0]), 1), y0=round(float(NY - gy_[0]), 1), x1=round(float(gx_[1]), 1),
                              y1=round(float(NY - gy_[1]), 1), len=round(float(st.len_as), 1)))
        # bounding box of this detector on the grid
        vx, vy = w.all_world2pix(np.asarray(polys[i])[:, 0], np.asarray(polys[i])[:, 1], 0)
        bx0, bx1 = max(int(vx.min()) - 8, 0), min(int(vx.max()) + 8, NX)
        by0, by1 = max(int(vy.min()) - 8, 0), min(int(vy.max()) + 8, NY)
        if bx1 <= bx0 or by1 <= by0: continue
        # coarse mapping grid -> detector pixels, then interpolate to full resolution
        cx = np.arange(bx0, bx1 + STEP, STEP); cy = np.arange(by0, by1 + STEP, STEP)
        CX, CY = np.meshgrid(cx, cy)
        ra, de = w.all_pix2world(CX.ravel(), CY.ravel(), 0)
        dx, dy = dm.meta.wcs.invert(ra, de, with_bounding_box=False)
        dx = np.asarray(dx, float).reshape(CX.shape); dy = np.asarray(dy, float).reshape(CX.shape)
        for ys in range(by0, by1, 1024):                       # strips keep memory low
            ye = min(ys + 1024, by1)
            gy, gx = np.mgrid[ys:ye, bx0:bx1]
            fy = (gy - by0) / STEP; fx = (gx - bx0) / STEP
            sx = map_coordinates(dx, [fy, fx], order=1, mode='nearest')
            sy = map_coordinates(dy, [fy, fx], order=1, mode='nearest')
            v = map_coordinates(data, [sy, sx], order=1, cval=np.nan)
            ok = (sx >= 0) & (sy >= 0) & (sx <= data.shape[1] - 1) & (sy <= data.shape[0] - 1)
            u = np.arcsinh(((v - bk) / sg + 2) / 3) / np.arcsinh(150 / 3)
            u = (np.clip(np.nan_to_num(u, nan=0.0), 0, 1) * 254 + 1).astype(np.uint8)   # empty pixels -> 1 (black)
            blk = canvas[ys:ye, bx0:bx1]
            blk[ok] = u[ok]
            ix = np.clip(np.rint(sx), 0, data.shape[1] - 1).astype(np.int32); iy = np.clip(np.rint(sy), 0, data.shape[0] - 1).astype(np.int32)
            sb = satmap[ys:ye, bx0:bx1]
            sb[ok] = satpix[iy[ok], ix[ok]]       # class map (nearest pixel)
        del data, dm
        stats['det_times'].append(round(time.time() - td, 1))
        print(f'  frame {k} {fs} {time.time() - td:.1f}s', flush=True)
    canvas.flush(); CANVAS[k] = canvas; satmap.flush(); SAT[k] = satmap

# tile pyramid, Leaflet CRS.Simple layout: OUT/f{k}/{z}/{x}/{y}.jpg, y down
t_tiles = time.time()
ZMAX = int(np.ceil(np.log2(max(NX, NY) / TILE)))
ntiles = 0
for k in CANVAS:
    img = np.asarray(CANVAS[k])[::-1]          # flip so north is up (row 0 = top)
    sm = np.asarray(SAT[k])[::-1]              # artifact class map: full-resolution PNG tiles only
    for ty in range(int(np.ceil(sm.shape[0] / TILE))):
        for tx in range(int(np.ceil(sm.shape[1] / TILE))):
            t = sm[ty * TILE:(ty + 1) * TILE, tx * TILE:(tx + 1) * TILE]
            if not t.any(): continue
            p = np.zeros((TILE, TILE), np.uint8); p[:t.shape[0], :t.shape[1]] = t
            d = f'{OUT}/f{k}/{ZMAX}/{tx}'; os.makedirs(d, exist_ok=True)
            Image.fromarray(p).save(f'{d}/{ty}_cls.png', optimize=True)
    for z in range(ZMAX, -1, -1):
        H, Wd = img.shape
        for ty in range(int(np.ceil(H / TILE))):
            for tx in range(int(np.ceil(Wd / TILE))):
                t = img[ty * TILE:(ty + 1) * TILE, tx * TILE:(tx + 1) * TILE]
                if not t.any(): continue
                if t.shape != (TILE, TILE):
                    p = np.zeros((TILE, TILE), np.uint8); p[:t.shape[0], :t.shape[1]] = t; t = p
                d = f'{OUT}/f{k}/{z}/{tx}'; os.makedirs(d, exist_ok=True)
                Image.fromarray(t).save(f'{d}/{ty}.jpg', quality=85); ntiles += 1
        if z > 0:   # 2x2 mean downsample
            H2, W2 = (H + 1) // 2 * 2, (Wd + 1) // 2 * 2
            p = np.zeros((H2, W2), np.float32); p[:H, :Wd] = img
            img = ((p[0::2, 0::2] + p[1::2, 0::2] + p[0::2, 1::2] + p[1::2, 1::2]) / 4).astype(np.uint8)
    print('tiles frame', k, ntiles, flush=True)
stats['tile_s'] = round(time.time() - t_tiles, 1); stats['ntiles'] = ntiles; stats['zmax'] = ZMAX

# markers: tracklet detections, by frame and class
V = pd.read_csv(f'{W}/tracklets_plan{PLAN}_{FILT}_vetted.csv.gz', index_col=0)
F = pd.read_csv(f'{W}/tracklets_plan{PLAN}_{FILT}_final.csv', index_col=0); F['known'] = F.known.fillna('')
C = pd.read_csv(f'{W}/plan{PLAN}_{FILT}_candidates_all.csv', index_col=0); C['id_name'] = C.id_name.fillna('')
line = set(C.index[C.get('line', pd.Series(False, index=C.index)).fillna(False).astype(bool)])
cand_ids = set(C.index[C.id_name == '']) - line; ident = set(C.index[C.id_name != ''])
def cls(i):
    if i in cand_ids: return 'candidate'
    if i in line: return 'vetoed'
    if i in F.index: return 'known' if (F.known[i] != '' or i in ident) else 'vetoed'
    return 'rejected'
fidx = {e: k for k, e in enumerate(frames)}
V['e1'] = V.f1.str.rsplit('_', n=2).str[0]; V['e2'] = V.f2.str.rsplit('_', n=2).str[0]
V = V[V.e1.isin(fidx) | V.e2.isin(fidx)]
M = []
for i, r in V.iterrows():
    c = cls(i)
    name = C.id_name.get(i, '') or (F.known[i] if i in F.index else '')
    xa, ya = w.all_world2pix(r.ra1, r.dec1, 0); xb, yb = w.all_world2pix(r.ra2, r.dec2, 0)
    dtm = (r.t2 - r.t1) * 1440 if 't1' in r and 't2' in r and r.t2 != r.t1 else np.nan
    vx, vy = (float(xb - xa) / dtm, -float(yb - ya) / dtm) if np.isfinite(dtm) else (0.0, 0.0)   # px/min, y down
    for n, (e, ra, de) in enumerate(((r.e1, r.ra1, r.dec1), (r.e2, r.ra2, r.dec2))):
        if e not in fidx: continue
        x, y = w.all_world2pix(ra, de, 0)
        if not (0 <= x < NX and 0 <= y < NY): continue
        M.append(dict(id=int(i), f=fidx[e], x=round(float(x), 1), y=round(float(NY - y), 1), c=c, n=n + 1,
                      mag=round(float(r.mag1), 2), rate=round(float(r.rate), 2), name=str(name),
                      vx=round(vx, 2), vy=round(vy, 2)))
stats['cls_px'] = CLS_STATS; stats['n_streaks'] = len(SMARK)
for k_, fi_ in FRINFO.items(): stats['frames'][k_].update(fi_)
json.dump(dict(NX=NX, NY=NY, tile=TILE, zmax=ZMAX, frames=stats['frames'], markers=M, streaks=SMARK, dets=DETINFO,
               wcs=dict(ra0=ra0, dec0=dec0, ps=PS, crpix=list(map(float, w.wcs.crpix)), rot_deg=float(np.degrees(ROT)))),
          open(f'{OUT}/meta.json', 'w'))
stats['n_markers'] = len(M)
stats['total_s'] = round(time.time() - t_start, 1)
du = sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fs_ in os.walk(OUT) for f in fs_)
stats['out_mb'] = round(du / 1e6, 1)
json.dump(stats, open(f'{OUT}/stats.json', 'w'), indent=1)
zf = f'{W}/viewer_pilot.zip'
with zipfile.ZipFile(zf, 'w', zipfile.ZIP_STORED) as z:
    for dp, _, fs_ in os.walk(OUT):
        for f in fs_: z.write(os.path.join(dp, f), os.path.relpath(os.path.join(dp, f), OUT))
for k in CANVAS: os.remove(f'/tmp/frame{k}.npy')
print('DONE', json.dumps({k: v for k, v in stats.items() if k != 'det_times'}), flush=True)
print('det time median', np.median(stats['det_times']), 'n', len(stats['det_times']), flush=True)
