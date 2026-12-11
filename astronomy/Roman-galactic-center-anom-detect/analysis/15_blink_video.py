# Blink video from the viewer pilot tiles (14_viewer_pilot.py): step across the area in
# full-resolution windows sized to a 3440x1440 display; in each window, blink through every
# exposure that covers it, with tracklet circles. Output: roman_gc/blink_area.mp4.
import os, json, time
import numpy as np
from scipy.ndimage import maximum_filter, uniform_filter
from PIL import Image, ImageDraw, ImageFont
import imageio_ffmpeg

SRC = '/tmp/viewer_pilot'
OUTF = globals().get('OUTF_OVERRIDE') or '/home/jovyan/work/roman_gc/blink_area_v7.mp4'
ONLY_WIN = globals().get('ONLY_WIN')  # optional list of window numbers to render (testing)
WW, WH = 3440, 1440
FPS, HOLD, LOOPS = 10, 5, 2          # each exposure shown 0.5 s; each window loops twice
# artifact colors: 1 saturated star core, 2 particle event (snowball / heavy hit), 3 cosmic-ray hit,
# 4 static detector defect
CLS_RGB = {1: (255, 0, 255), 2: (255, 220, 0), 3: (255, 40, 40), 4: (0, 170, 150), 6: (150, 255, 150)}
PERS_RGB = np.array([255, 120, 200], np.float32)  # 5 possible persistence: 50% pink tint (ghost stays visible)
STREAK_RGB = (255, 255, 255)
VAR_UP, VAR_DOWN = (255, 255, 255), (140, 140, 140)  # variable stars: brighter / fainter than median
ARROW_MIN = 5.0                      # motion arrows show 5 minutes of motion
MIN_COVER = 0.25                     # a frame must cover this fraction of the window
COL = dict(candidate=(57, 255, 20), known=(0, 191, 255), vetoed=(255, 165, 0))

t_start = time.time()
meta = json.load(open(f'{SRC}/meta.json'))
NX, NY, T, Z = meta['NX'], meta['NY'], meta['tile'], meta['zmax']
frames = meta['frames']
try:
    font = ImageFont.load_default(size=30); small = ImageFont.load_default(size=22)
except TypeError:
    font = small = ImageFont.load_default()

def window(k, x0, y0):
    """Native-resolution crop [y0:y0+WH, x0:x0+WW] of frame k (rows from the top), from tiles."""
    out = np.zeros((WH, WW), np.uint8); sat = np.zeros((WH, WW), np.uint8)
    for ty in range(y0 // T, (y0 + WH - 1) // T + 1):
        for tx in range(x0 // T, (x0 + WW - 1) // T + 1):
            p = f'{SRC}/f{k}/{Z}/{tx}/{ty}.jpg'
            if not os.path.exists(p): continue
            t = np.asarray(Image.open(p))
            ys, xs = ty * T - y0, tx * T - x0
            a0, b0 = max(ys, 0), max(xs, 0); a1, b1 = min(ys + T, WH), min(xs + T, WW)
            out[a0:a1, b0:b1] = t[a0 - ys:a1 - ys, b0 - xs:b1 - xs]
            ps = p.replace('.jpg', '_cls.png')
            if os.path.exists(ps):
                m = np.asarray(Image.open(ps))
                sat[a0:a1, b0:b1] = m[a0 - ys:a1 - ys, b0 - xs:b1 - xs]
    return out, sat

def lin(c):
    """8-bit stretched value -> sky-subtracted flux in noise units (inverse of the render stretch)."""
    u = (c.astype(np.float32) - 1) / 254
    return 3 * np.sinh(u * np.arcsinh(50.0)) - 2

def find_variables(crops, box=5, min_peak=30.0, max_peak=110.0, thresh=0.25, min_frames=3):
    """Stars whose 5x5 box flux differs from their median over the covering frames by more than
    thresh in some frame. Only unsaturated, unclipped stars fully covered in >= min_frames frames."""
    L = np.stack([lin(c) for _, c, _ in crops]); ok = np.stack([(c > 1) & (sm == 0) for _, c, sm in crops])
    Lm = np.where(ok, L, np.nan); med = np.nanmedian(Lm, axis=0); med = np.nan_to_num(med)
    pk = (med == maximum_filter(med, 9)) & (med > min_peak) & (med < max_peak)
    ys, xs = np.nonzero(pk[8:-8, 8:-8]); ys += 8; xs += 8
    if len(ys) == 0: return {}
    S = np.stack([uniform_filter(np.where(o, l, 0), box)[ys, xs] for l, o in zip(L, ok)]) * box * box
    full = np.stack([uniform_filter(o.astype(np.float32), box)[ys, xs] > 0.999 for o in ok])
    out = {}
    for j in range(len(ys)):
        fr = np.nonzero(full[:, j])[0]
        if len(fr) < min_frames: continue
        m = np.median(S[fr, j]); 
        if m <= 0: continue
        r = S[fr, j] / m
        up, dn = int((r >= 1 + thresh).sum()), int((r <= 1 - thresh).sum())
        if max(up, dn) < 2: continue                  # change seen in at least 2 frames, same direction
        for i_, rr in zip(fr, r):
            if abs(rr - 1) >= thresh: out.setdefault(crops[i_][0], []).append((int(ys[j]), int(xs[j]), float(rr)))
    return out

smarks = {}
for st in meta.get('streaks', []): smarks.setdefault(st['f'], []).append(st)
marks = {}
for m in meta['markers']:
    if m['c'] in COL: marks.setdefault(m['f'], []).append(m)

xs = list(range(0, max(NX - WW, 0) + 1, WW)); ys = list(range(0, max(NY - WH, 0) + 1, WH))
if xs[-1] + WW < NX: xs.append(NX - WW)
if ys[-1] + WH < NY: ys.append(NY - WH)
w = imageio_ffmpeg.write_frames(OUTF, (WW, WH), fps=FPS, codec='libx264', pix_fmt_in='rgb24',
                                output_params=['-crf', '24', '-preset', 'faster', '-pix_fmt', 'yuv420p'],
                                macro_block_size=8)
w.send(None)
nwin = nvid = 0
for wi, y0 in enumerate(ys):
    for x0 in xs:
        crops = []
        for k in range(len(frames)):
            c, sm = window(k, x0, y0)
            if (c > 0).mean() >= MIN_COVER: crops.append((k, c, sm))
        if len(crops) < 2: continue
        nwin += 1
        if ONLY_WIN and nwin not in ONLY_WIN: continue
        # static sky: median of the exposures covering each pixel; shown dimmed and blue-tinted
        # where an exposure has no data, so detector gaps do not jump between frames
        S = np.stack([c for _, c, _ in crops]).astype(np.float32); S[S == 0] = np.nan
        Tm = np.nan_to_num(np.nanmedian(S, axis=0)); del S
        tint = (Tm[..., None] * np.array([0.42, 0.48, 0.62], np.float32)).astype(np.uint8)
        vars_ = find_variables(crops); nvar = len({(y_, x_) for v in vars_.values() for y_, x_, _ in v})
        imgs = []
        for k, c, sm in crops:
            rgb = np.repeat(c[..., None], 3, axis=2); gap = c == 0
            rgb[gap] = tint[gap]
            for cv, col in CLS_RGB.items():      # artifact classes, solid colors
                rgb[(sm == cv) & ~gap] = col
            pm = (sm == 5) & ~gap
            rgb[pm] = (0.5 * rgb[pm] + 0.5 * PERS_RGB).astype(np.uint8)
            im = Image.fromarray(rgb); d = ImageDraw.Draw(im)
            for st in smarks.get(k, []):         # streak brackets: two lines either side, plus length
                ax_, ay_, bx_, by_ = st['x0'] - x0, st['y0'] - y0, st['x1'] - x0, st['y1'] - y0
                if max(ax_, bx_) < 0 or min(ax_, bx_) >= WW or max(ay_, by_) < 0 or min(ay_, by_) >= WH: continue
                L = np.hypot(bx_ - ax_, by_ - ay_) or 1; nx_, ny_ = -(by_ - ay_) / L * 14, (bx_ - ax_) / L * 14
                for sgn in (1, -1):
                    d.line([ax_ + sgn * nx_, ay_ + sgn * ny_, bx_ + sgn * nx_, by_ + sgn * ny_], fill=STREAK_RGB, width=2)
                d.text((max(ax_, bx_) + 18, min(ay_, by_) - 10), f'streak {st["len"]:.0f}"', fill=STREAK_RGB, font=small)
            for (vy_, vx_, ratio) in vars_.get(k, []):
                col = VAR_UP if ratio > 1 else VAR_DOWN
                d.rectangle([vx_ - 14, vy_ - 14, vx_ + 14, vy_ + 14], outline=col, width=2)
                d.text((vx_ + 18, vy_ - 10), f'{(ratio - 1) * 100:+.0f}%', fill=col, font=small)
            for m in marks.get(k, []):
                x, y = m['x'] - x0, m['y'] - y0
                if 0 <= x < WW and 0 <= y < WH:
                    d.ellipse([x - 16, y - 16, x + 16, y + 16], outline=COL[m['c']], width=2)
                    vx_, vy_ = m.get('vx', 0) * ARROW_MIN, m.get('vy', 0) * ARROW_MIN
                    Lv = np.hypot(vx_, vy_)
                    if Lv > 2:                   # motion arrow from the circle edge
                        ux_, uy_ = vx_ / Lv, vy_ / Lv; sx_, sy_ = x + ux_ * 18, y + uy_ * 18; ex_, ey_ = sx_ + vx_, sy_ + vy_
                        d.line([sx_, sy_, ex_, ey_], fill=COL[m['c']], width=2)
                        d.polygon([(ex_, ey_), (ex_ - ux_ * 10 - uy_ * 6, ey_ - uy_ * 10 + ux_ * 6), (ex_ - ux_ * 10 + uy_ * 6, ey_ - uy_ * 10 - ux_ * 6)], fill=COL[m['c']])
                    if m['c'] == 'candidate':
                        d.text((x + 20, y - 12), f"#{m['id']}", fill=COL['candidate'], font=small)
            f = frames[k]
            label = (f"Roman 1054 plan 3 F062   exposure {f['expo']}   "
                     f"t {f['dt_min']:+.1f} min   window {nwin} (x {x0}, y {y0})")
            d.rectangle([0, 0, WW, 84], fill=(0, 0, 0)); d.text((12, 24), label, fill=(230, 230, 230), font=font)
            d.text((WW - 1720, 3), 'circles + arrows (5 min of motion): green candidate, blue known, orange vetoed', fill=(200, 200, 200), font=small)
            d.text((WW - 1720, 29), 'pixels: magenta star core, yellow saturated hit, red cosmic ray, teal defect/empty, pink tint persistence', fill=(200, 200, 200), font=small)
            d.text((WW - 1720, 55), 'white brackets fast streak, squares variable star (white brighter, gray fainter), light green guide window, dim blue no data', fill=(200, 200, 200), font=small)
            imgs.append(np.asarray(im))
        # group exposures with nearly the same coverage of this window (Jaccard >= 0.8 on a
        # coarse mask); each group blinks in time order, LOOPS times, then the next group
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
        print(f'window {nwin} at ({x0},{y0}): {len(crops)} frames in {len(groups)} groups, {nvar} variable, {time.time() - t_start:.0f}s', flush=True)
w.close()
st = dict(windows=nwin, video_frames=nvid, seconds=nvid / FPS, mb=round(os.path.getsize(OUTF) / 1e6, 1),
          build_s=round(time.time() - t_start, 1))
json.dump(st, open('/home/jovyan/work/roman_gc/blink_area_v7_stats.json', 'w'))
print('DONE', st, flush=True)
