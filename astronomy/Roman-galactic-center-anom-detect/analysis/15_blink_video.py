# Blink video from the viewer pilot tiles (14_viewer_pilot.py): step across the area in
# full-resolution windows sized to a 3440x1440 display; in each window, blink through every
# exposure that covers it, with tracklet circles. Output: roman_gc/blink_area.mp4.
import os, json, time
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import imageio_ffmpeg

SRC = '/tmp/viewer_pilot'
OUTF = '/home/jovyan/work/roman_gc/blink_area_v6.mp4'
WW, WH = 3440, 1440
FPS, HOLD, LOOPS = 10, 5, 2          # each exposure shown 0.5 s; each window loops twice
# artifact colors: 1 saturated star core, 2 particle event (snowball / heavy hit), 3 cosmic-ray hit,
# 4 static detector defect
CLS_RGB = {1: (255, 0, 255), 2: (255, 220, 0), 3: (255, 40, 40), 4: (0, 170, 150)}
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
        # static sky: median of the exposures covering each pixel; shown dimmed and blue-tinted
        # where an exposure has no data, so detector gaps do not jump between frames
        S = np.stack([c for _, c, _ in crops]).astype(np.float32); S[S == 0] = np.nan
        Tm = np.nan_to_num(np.nanmedian(S, axis=0)); del S
        tint = (Tm[..., None] * np.array([0.42, 0.48, 0.62], np.float32)).astype(np.uint8)
        imgs = []
        for k, c, sm in crops:
            rgb = np.repeat(c[..., None], 3, axis=2); gap = c == 0
            rgb[gap] = tint[gap]
            for cv, col in CLS_RGB.items():      # artifact classes, solid colors
                rgb[(sm == cv) & ~gap] = col
            im = Image.fromarray(rgb); d = ImageDraw.Draw(im)
            for m in marks.get(k, []):
                x, y = m['x'] - x0, m['y'] - y0
                if 0 <= x < WW and 0 <= y < WH:
                    d.ellipse([x - 16, y - 16, x + 16, y + 16], outline=COL[m['c']], width=2)
                    if m['c'] == 'candidate':
                        d.text((x + 20, y - 12), f"#{m['id']}", fill=COL['candidate'], font=small)
            f = frames[k]
            label = (f"Roman 1054 plan 3 F062   exposure {f['expo']}   "
                     f"t {f['dt_min']:+.1f} min   window {nwin} (x {x0}, y {y0})")
            d.rectangle([0, 0, WW, 58], fill=(0, 0, 0)); d.text((12, 12), label, fill=(230, 230, 230), font=font)
            d.text((WW - 1720, 3), 'circles: green candidate, blue known, orange vetoed', fill=(200, 200, 200), font=small)
            d.text((WW - 1720, 30), 'pixels: magenta star core, yellow saturated hit, red cosmic ray, teal defect/empty, dim blue no data', fill=(200, 200, 200), font=small)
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
        print(f'window {nwin} at ({x0},{y0}): {len(crops)} frames in {len(groups)} groups, {time.time() - t_start:.0f}s', flush=True)
w.close()
st = dict(windows=nwin, video_frames=nvid, seconds=nvid / FPS, mb=round(os.path.getsize(OUTF) / 1e6, 1),
          build_s=round(time.time() - t_start, 1))
json.dump(st, open('/home/jovyan/work/roman_gc/blink_area_v6_stats.json', 'w'))
print('DONE', st, flush=True)
