# Blink video from the viewer pilot tiles (14_viewer_pilot.py): step across the area in
# full-resolution views; in each view, blink through every exposure that covers it. Each frame is
# 3440x1440 of sky with a fixed, see-through information panel overlaid on the right
# (analysis/panel.py). Output: roman_gc/blink_area_v7.mp4.
import os, json, time, sys
sys.path.insert(0, '/home/jovyan/work/roman_gc')
import numpy as np
from scipy.ndimage import maximum_filter, uniform_filter, label, binary_dilation
from PIL import Image, ImageDraw, ImageFont
from matplotlib.path import Path
from astropy.wcs import WCS
from astropy.coordinates import SkyCoord
import astropy.units as u
import imageio_ffmpeg
import importlib, panel; importlib.reload(panel)

SRC = '/tmp/viewer_pilot'
OUTF = globals().get('OUTF_OVERRIDE') or '/home/jovyan/work/roman_gc/blink_area_v7.mp4'
ONLY_WIN = globals().get('ONLY_WIN')  # optional list of window numbers to render (testing)
WW, WH = 3440, 1440                  # video frame
IW = WW                              # sky image fills the frame; the panel is overlaid
FPS, HOLD, LOOPS = 10, 5, 2          # each exposure shown 0.5 s; each window loops twice
FILT, BAND = 'F062', '0.48-0.76 um'
EXPTIME, PIX_CM2 = 60.0, 1e-6        # s; one 10 um pixel in cm2 (output pixels are native size)
# pixel classes from 14_viewer_pilot.classify_pixels: 1 star core, 2 particle splash, 3 cosmic ray,
# 4 bad pixel / empty, 5 afterglow (tint), 6 guide-window strip (faint tint)
CLS_RGB = {1: (255, 230, 0), 2: (255, 40, 40), 4: (150, 90, 255)}     # star core yellow, splash red, defect violet
TINT = {3: (np.array([0, 220, 255], np.float32), 0.85), 5: (np.array([255, 0, 200], np.float32), 0.55),   # cosmic ray cyan, afterglow magenta
}           # (color, strength); guide-window strip (class 6) left untinted
STREAK_RGB = (255, 255, 255)
VAR_UP, VAR_DOWN = (255, 255, 255), (140, 140, 140)
ARROW_MIN = 5.0                      # motion arrows show 5 minutes of motion
MIN_COVER = 0.6                      # a frame must cover this fraction of the view
COL = dict(candidate=(57, 255, 20), known=(255, 140, 0), vetoed=(255, 165, 0))   # asteroid rings: unknown green, known orange
GAP_TINT = np.array([0.42, 0.48, 0.62], np.float32)
PCOL = {0: (60, 70, 100), 1: CLS_RGB[1], 2: CLS_RGB[2], 3: (0, 220, 255), 4: CLS_RGB[4], 5: (255, 0, 200), 6: (150, 255, 150),
        'cand': COL['candidate'], 'known': COL['known'], 'veto': COL['vetoed'], 'streak': STREAK_RGB, 'var': VAR_UP}

t_start = time.time()
meta = json.load(open(f'{SRC}/meta.json'))
NX, NY, T, Z = meta['NX'], meta['NY'], meta['tile'], meta['zmax']
frames = meta['frames']
small = panel._font(18)
mw = meta['wcs']; wcs = WCS(naxis=2); wcs.wcs.ctype = ['RA---TAN', 'DEC--TAN']; wcs.wcs.crval = [mw['ra0'], mw['dec0']]
wcs.wcs.cdelt = [-mw['ps'] / 3600, mw['ps'] / 3600]; wcs.wcs.crpix = mw['crpix']
ROT = np.radians(mw.get('rot_deg', 0.0)); wcs.wcs.pc = [[np.cos(ROT), -np.sin(ROT)], [np.sin(ROT), np.cos(ROT)]]


def window(k, x0, y0):
    """Native-resolution crop [y0:y0+WH, x0:x0+IW] of frame k (rows from the top) and its class map."""
    out = np.zeros((WH, IW), np.uint8); cls = np.zeros((WH, IW), np.uint8)
    for ty in range(y0 // T, (y0 + WH - 1) // T + 1):
        for tx in range(x0 // T, (x0 + IW - 1) // T + 1):
            p = f'{SRC}/f{k}/{Z}/{tx}/{ty}.jpg'
            if not os.path.exists(p): continue
            t = np.asarray(Image.open(p))
            ys_, xs_ = ty * T - y0, tx * T - x0
            a0, b0 = max(ys_, 0), max(xs_, 0); a1, b1 = min(ys_ + T, WH), min(xs_ + T, IW)
            out[a0:a1, b0:b1] = t[a0 - ys_:a1 - ys_, b0 - xs_:b1 - xs_]
            ps = p.replace('.jpg', '_cls.png')
            if os.path.exists(ps):
                m = np.asarray(Image.open(ps))
                cls[a0:a1, b0:b1] = m[a0 - ys_:a1 - ys_, b0 - xs_:b1 - xs_]
    return out, cls


def lin(c):
    """8-bit stretched value -> sky-subtracted flux in noise units (inverse of the render stretch)."""
    v = (c.astype(np.float32) - 1) / 254
    return 3 * np.sinh(v * np.arcsinh(50.0)) - 2


def find_variables(crops, box=5, min_peak=30.0, max_peak=110.0, thresh=0.25, min_frames=3):
    """Stars whose 5x5 box flux differs from their median over the covering frames by more than
    thresh in at least 2 frames (same direction). Unsaturated, unclipped, fully covered stars only."""
    L = np.stack([lin(c) for _, c, _ in crops]); ok = np.stack([(c > 1) & (sm == 0) for _, c, sm in crops])
    med = np.nan_to_num(np.nanmedian(np.where(ok, L, np.nan), axis=0))
    pk = (med == maximum_filter(med, 9)) & (med > min_peak) & (med < max_peak)
    ys_, xs_ = np.nonzero(pk[8:-8, 8:-8]); ys_ += 8; xs_ += 8
    if len(ys_) == 0: return {}
    S = np.stack([uniform_filter(np.where(o, l, 0), box)[ys_, xs_] for l, o in zip(L, ok)]) * box * box
    full = np.stack([uniform_filter(o.astype(np.float32), box)[ys_, xs_] > 0.999 for o in ok])
    out = {}
    for j in range(len(ys_)):
        fr = np.nonzero(full[:, j])[0]
        if len(fr) < min_frames: continue
        m = np.median(S[fr, j])
        if m <= 0: continue
        r = S[fr, j] / m
        if max(int((r >= 1 + thresh).sum()), int((r <= 1 - thresh).sum())) < 2: continue
        for i_, rr in zip(fr, r):
            if abs(rr - 1) >= thresh: out.setdefault(crops[i_][0], []).append((int(ys_[j]), int(xs_[j]), float(rr)))
    return out


def thumbnail(width=240):
    """Whole-area thumbnail (max over frames) from a low zoom level of the tile pyramid."""
    zt = max(Z - int(np.ceil(np.log2(NX / width))), 0); sc = 2 ** (Z - zt)
    tw, th = int(np.ceil(NX / sc)), int(np.ceil(NY / sc))
    A = np.zeros((th, tw), np.uint8)
    for k in range(len(frames)):
        dz = f'{SRC}/f{k}/{zt}'
        if not os.path.isdir(dz): continue
        for tx in os.listdir(dz):
            for f in os.listdir(f'{dz}/{tx}'):
                if not f.endswith('.jpg'): continue
                ty = int(f[:-4]); t = np.asarray(Image.open(f'{dz}/{tx}/{f}'))
                y0_, x0_ = ty * T, int(tx) * T
                if y0_ >= th or x0_ >= tw: continue
                h_, w_ = min(T, th - y0_), min(T, tw - x0_)
                A[y0_:y0_ + h_, x0_:x0_ + w_] = np.maximum(A[y0_:y0_ + h_, x0_:x0_ + w_], t[:h_, :w_])
    im = Image.fromarray(A).convert('RGB')
    return im.resize((width, int(round(th * width / tw)))), width / NX


smarks = {}
for st in meta.get('streaks', []): smarks.setdefault(st['f'], []).append(st)
marks = {}
for m in meta['markers']:
    if m['c'] in COL and m['c'] != 'vetoed': marks.setdefault(m['f'], []).append(m)   # false alarms not drawn
dets = {}
for dd in meta.get('dets', []): dets.setdefault(dd['f'], []).append(dd)
for dd_list in dets.values():
    for dd in dd_list: P_ = np.asarray(dd['poly']); dd['bb'] = (P_[:, 0].min(), P_[:, 1].min(), P_[:, 0].max(), P_[:, 1].max())
THUMB, TSC = thumbnail()
GC = SkyCoord(0 * u.deg, 0 * u.deg, frame='galactic').icrs                 # Milky Way center (Sgr A*)
TIMES = [float(f['dt_min']) for f in frames]
MOON_AS = 31.0 * 60
GC_RGB = (255, 200, 120)


def edge_arrow(d, x0, y0, label):
    """Arrow at the frame edge pointing from the view center toward the galactic center."""
    gx, gy = [float(v) for v in wcs.all_world2pix(GC.ra.deg, GC.dec.deg, 0)]; gy = NY - gy
    cx, cy = x0 + IW / 2, y0 + WH / 2; vx, vy = gx - cx, gy - cy; L = np.hypot(vx, vy)
    if L < 1: return
    ux, uy = vx / L, vy / L
    # where the ray leaves the frame (inset 40 px), in frame coordinates
    hx, hy = IW / 2 - 40, WH / 2 - 40
    s_ = min(hx / abs(ux) if ux else 1e9, hy / abs(uy) if uy else 1e9)
    ex, ey = IW / 2 + ux * s_, WH / 2 + uy * s_
    if ex < panel.PW + 20: ex = panel.PW + 20                       # keep clear of the panel text
    sx_, sy_ = ex - ux * 90, ey - uy * 90
    for col, wd in (((0, 0, 0), 7), (GC_RGB, 3)):
        d.line([sx_, sy_, ex, ey], fill=col, width=wd)
    d.polygon([(ex + ux * 6, ey + uy * 6), (ex - ux * 16 - uy * 10, ey - uy * 16 + ux * 10), (ex - ux * 16 + uy * 10, ey - uy * 16 - ux * 10)], fill=GC_RGB)
    tx_, ty_ = sx_ - ux * 14, sy_ - uy * 14
    anchor = ('r' if ux > 0.3 else ('l' if ux < -0.3 else 'm')) + ('d' if uy > 0.3 else ('a' if uy < -0.3 else 'm'))
    d.text((tx_, ty_), label, fill=GC_RGB, font=small, anchor=anchor, stroke_width=3, stroke_fill=(0, 0, 0))


TRAIL = []

xs = list(range(0, max(NX - IW, 0) + 1, IW)); ys = list(range(0, max(NY - WH, 0) + 1, WH))
if xs[-1] + IW < NX: xs.append(NX - IW)
if ys[-1] + WH < NY: ys.append(NY - WH)


def tile_cover(k, x0, y0):
    """Approximate fraction of the view covered by frame k (from tile existence)."""
    n = tot = 0
    for ty in range(y0 // T, (y0 + WH - 1) // T + 1):
        for tx in range(x0 // T, (x0 + IW - 1) // T + 1):
            tot += 1; n += os.path.exists(f'{SRC}/f{k}/{Z}/{tx}/{ty}.jpg')
    return n / tot


# snake order: rows alternate direction (no jumps), ending at the side nearest the Milky Way center
_gx, _gy = [float(v) for v in wcs.all_world2pix(*[float(q) for q in (SkyCoord(0 * u.deg, 0 * u.deg, frame='galactic').icrs.ra.deg,
                                                                      SkyCoord(0 * u.deg, 0 * u.deg, frame='galactic').icrs.dec.deg)], 0)]
_gy = NY - _gy
rows = [[(x0, y0) for x0 in xs if sum(tile_cover(k, x0, y0) >= MIN_COVER for k in range(len(frames))) >= 2] for y0 in ys]
rows = [r for r in rows if r]
if abs(_gy - NY / 2) >= abs(_gx - NX / 2) * WH / IW:                # center lies above/below: rows march toward it
    if _gy < NY / 2: rows = rows[::-1]
    last_lr = _gx > NX / 2
else:                                                               # center lies left/right: rows still go top->bottom
    last_lr = _gx > NX / 2
VIEWS = []
for ri, r in enumerate(rows):
    lr = last_lr if (len(rows) - 1 - ri) % 2 == 0 else not last_lr
    VIEWS += r if lr else r[::-1]
NVIEW = len(VIEWS)
print('views', NVIEW, flush=True)
ncomp = lambda m: int(label(m, structure=np.ones((3, 3)))[1]) if m.any() else 0

w = imageio_ffmpeg.write_frames(OUTF, (WW, WH), fps=FPS, codec='libx264', pix_fmt_in='rgb24',
                                output_params=['-crf', '24', '-preset', 'faster'], macro_block_size=8)
w.send(None)
nvid = 0
for vi, (x0, y0) in enumerate(VIEWS, start=1):
    if ONLY_WIN and vi not in ONLY_WIN: continue
    crops = []
    for k in range(len(frames)):
        c, sm = window(k, x0, y0)
        if (c > 0).mean() >= MIN_COVER: crops.append((k, c, sm))
    if len(crops) < 2: continue
    # static sky: median of the exposures covering each pixel, shown dimmed and blue-tinted where an
    # exposure has no data, so detector gaps do not jump between frames
    S = np.stack([c for _, c, _ in crops]).astype(np.float32); S[S == 0] = np.nan
    Tm = np.nan_to_num(np.nanmedian(S, axis=0)); del S
    tint = (Tm[..., None] * GAP_TINT).astype(np.uint8)
    vars_ = find_variables(crops)
    cx_, cy_ = x0 + IW / 2, y0 + WH / 2
    ra_c, de_c = [float(v) for v in wcs.all_pix2world(cx_, NY - cy_, 0)]
    gal = SkyCoord(ra_c * u.deg, de_c * u.deg).galactic
    gl, gb = ((gal.l.deg + 180) % 360) - 180, gal.b.deg
    vbox = (x0 * TSC, y0 * TSC, (x0 + IW) * TSC, (y0 + WH) * TSC)
    rect = Path([[x0, y0], [x0 + IW, y0], [x0 + IW, y0 + WH], [x0, y0 + WH]])
    first = frames[crops[0][0]]
    # stars visible in this view: local maxima of the median image above 5 noise units
    Lm_ = lin(Tm.astype(np.uint8)); n_stars = int(((Lm_ == maximum_filter(Lm_, 5)) & (Lm_ > 5)).sum())
    inview_k = {k for k, _, _ in crops}
    imgs = []
    Lmed = lin(Tm.astype(np.uint8))
    for fi, (k, c, sm) in enumerate(crops, start=1):
        gap = c == 0
        # afterglow: keep the pink only where this shot shows extra light over the median of the
        # covering shots (3x3 mean >= 3 noise units); elsewhere it is only where afterglow could be
        # saturated blobs touching a bad-pixel patch belong to the defect, not a particle splash
        if ((sm == 2) & ~gap).any() and (sm == 4).any():
            lab_, nl_ = label(sm == 2, structure=np.ones((3, 3)))
            near4 = binary_dilation(sm == 4, iterations=2)
            hit = np.unique(lab_[near4 & (lab_ > 0)])
            if len(hit): sm = sm.copy(); sm[np.isin(lab_, hit)] = 4
        p5 = (sm == 5) & ~gap
        if p5.any():
            ex = uniform_filter(np.where(gap, 0, lin(c) - Lmed), 3) >= 3.0
            sm = sm.copy(); sm[p5 & ~ex] = 0
        rgb = np.repeat(c[..., None], 3, axis=2); rgb[gap] = tint[gap]
        for cv, col in CLS_RGB.items(): rgb[(sm == cv) & ~gap] = col
        for cv, (col, a_) in TINT.items():
            m_ = (sm == cv) & ~gap; rgb[m_] = ((1 - a_) * rgb[m_] + a_ * col).astype(np.uint8)
        frame = np.zeros((WH, WW, 3), np.uint8); frame[:, :IW] = rgb
        im = Image.fromarray(frame); d = ImageDraw.Draw(im)
        nst = 0
        for st in smarks.get(k, []):         # streak brackets: two lines either side
            ax_, ay_, bx_, by_ = st['x0'] - x0, st['y0'] - y0, st['x1'] - x0, st['y1'] - y0
            if max(ax_, bx_) < 0 or min(ax_, bx_) >= IW or max(ay_, by_) < 0 or min(ay_, by_) >= WH: continue
            nst += 1
            L = np.hypot(bx_ - ax_, by_ - ay_) or 1; nx_, ny_ = -(by_ - ay_) / L * 14, (bx_ - ax_) / L * 14
            for sgn in (1, -1):
                d.line([ax_ + sgn * nx_, ay_ + sgn * ny_, bx_ + sgn * nx_, by_ + sgn * ny_], fill=STREAK_RGB, width=2)
        vk = vars_.get(k, [])
        for (vy_, vx_, ratio) in vk:
            col = VAR_UP if ratio > 1 else VAR_DOWN
            d.rectangle([vx_ - 14, vy_ - 14, vx_ + 14, vy_ + 14], outline=col, width=2)
            d.text((vx_ + 18, vy_ - 10), f'{(ratio - 1) * 100:+.0f}%', fill=col, font=small)
        cnt = dict(candidate=0, known=0, vetoed=0)
        for m in marks.get(k, []):
            x, y = m['x'] - x0, m['y'] - y0
            if not (0 <= x < IW and 0 <= y < WH): continue
            cnt[m['c']] += 1
            d.ellipse([x - 16, y - 16, x + 16, y + 16], outline=COL[m['c']], width=2)
            vx_, vy_ = m.get('vx', 0) * ARROW_MIN, m.get('vy', 0) * ARROW_MIN; Lv = np.hypot(vx_, vy_)
            if Lv > 2:
                ux_, uy_ = vx_ / Lv, vy_ / Lv; sx_, sy_ = x + ux_ * 18, y + uy_ * 18; ex_, ey_ = sx_ + vx_, sy_ + vy_
                d.line([sx_, sy_, ex_, ey_], fill=COL[m['c']], width=2)
                d.polygon([(ex_, ey_), (ex_ - ux_ * 10 - uy_ * 6, ey_ - uy_ * 10 + ux_ * 6), (ex_ - ux_ * 10 + uy_ * 6, ey_ - uy_ * 10 - ux_ * 6)], fill=COL[m['c']])
        f = frames[k]
        cov = ~gap; ncov = int(cov.sum())
        n_cr = ncomp((sm == 3) & cov)
        inview = [dd for dd in dets.get(k, []) if dd['bb'][0] < x0 + IW and dd['bb'][2] > x0 and dd['bb'][1] < y0 + WH and dd['bb'][3] > y0]
        cosd = np.cos(np.radians(de_c))
        dx = (f.get('ra_ref', np.nan) - first.get('ra_ref', np.nan)) * cosd * 3600
        dy = (f.get('dec_ref', np.nan) - first.get('dec_ref', np.nan)) * 3600
        info = dict(filt=FILT, band=BAND, utc=f.get('utc', '----'), fi=fi, fn=len(crops),
                    dt_min=float(f['dt_min'] - first['dt_min']), dith_x=float(dx), dith_y=float(dy),
                    ra=ra_c, dec=de_c, gc_deg=float(np.hypot(gl, gb)),
                    n_core=ncomp((sm == 1) & cov), n_hit=ncomp((sm == 2) & cov), n_cr=n_cr,
                    cr_rate=(n_cr / (ncov * PIX_CM2) / EXPTIME) if ncov else np.nan,
                    defect=100 * float(((sm == 4) & cov).sum()) / max(ncov, 1),
                    persist=100 * float(((sm == 5) & cov).sum()) / max(ncov, 1),
                    gw=bool(((sm == 6) & cov).any()), nodata=100 * float(gap.mean()),
                    n_known=cnt['known'], n_cand=cnt['candidate'], n_veto=cnt['vetoed'], n_streak=nst, n_var=len(vk),
                    bkg=float(np.median([dd['bk'] for dd in inview])) if inview else np.nan,
                    unit=(inview[0]['unit'] if inview else 'DN/s'))
        info.update(rot_deg=float(np.degrees(ROT)), n_stars=n_stars, view_w=IW * mw['ps'] / 60, view_h=WH * mw['ps'] / 60, moon_frac=MOON_AS / (IW * mw['ps']),
                    timeline=dict(t0=min(TIMES), t1=max(TIMES), times=TIMES, cur=k, inview=inview_k),
                    map_trail=TRAIL, map_dets=[[(a_ * TSC, b_ * TSC) for a_, b_ in dd['poly']] for dd in dets.get(k, [])])
        panel.draw_panel(im, info, PCOL, THUMB, vbox)
        imgs.append(np.asarray(im))
    # group exposures with nearly the same coverage of this view (Jaccard >= 0.8 on a coarse mask);
    # each group blinks in time order, LOOPS times, then the next group
    cm = [(c[::16, ::16] > 0) for _, c, _ in crops]
    groups = []
    for i_ in range(len(crops)):
        for g in groups:
            j_ = g[0]; inter = (cm[i_] & cm[j_]).sum(); uni = (cm[i_] | cm[j_]).sum()
            if uni and inter / uni >= 0.8: g.append(i_); break
        else:
            groups.append([i_])
    for g in groups:
        for _ in range(LOOPS if len(g) > 1 else 1):
            for i_ in g:
                for _ in range(HOLD):
                    w.send(np.ascontiguousarray(imgs[i_])); nvid += 1
    TRAIL.append(vbox)
    print(f'view {vi}/{NVIEW} at ({x0},{y0}): {len(crops)} frames, {len(groups)} groups, {time.time() - t_start:.0f}s', flush=True)
w.close()
st = dict(views=NVIEW, video_frames=nvid, seconds=nvid / FPS, mb=round(os.path.getsize(OUTF) / 1e6, 1),
          build_s=round(time.time() - t_start, 1))
json.dump(st, open(OUTF.replace('.mp4', '_stats.json'), 'w'))
print('DONE', st, flush=True)
