# Fixed side panel for the blink video: same layout, font and field widths on every frame, so
# nothing moves or resizes; only the values change. Written for a general audience.
# draw_panel(im, info, colors, thumb) overlays it on the left PW pixels of the frame: no background
# box, text with a dark outline so the exposure shows through.
import os
import numpy as np
from PIL import ImageDraw, ImageFont, Image

PW = 560                                   # panel width (px), overlaid on the image
PS = 0.11                                  # arcsec per image pixel
BG = (12, 12, 16); RULE = (60, 60, 70); HEAD = (150, 170, 200); TXT = (225, 225, 225); DIM = (135, 135, 145)


def _font(size, bold=False):
    import matplotlib
    d = os.path.join(matplotlib.get_data_path(), 'fonts', 'ttf')
    return ImageFont.truetype(os.path.join(d, 'DejaVuSansMono-Bold.ttf' if bold else 'DejaVuSansMono.ttf'), size)


F_H = _font(20, True); F_T = _font(20); F_S = _font(15)


def _num(v, w, fmt):
    """Right-aligned fixed-width number; '--' when missing."""
    return (format(v, fmt) if v is not None and np.isfinite(v) else '--').rjust(w)


def draw_panel(im, info, colors, thumb=None, view_box=None):
    """im: PIL frame. info: values. colors: swatches. thumb: PIL thumbnail of the whole area;
    view_box: (x0, y0, x1, y1) of the current view in thumbnail pixels."""
    W, H = im.size; x0 = 0                       # panel on the left edge
    d = ImageDraw.Draw(im)
    _text = d.text
    def text(xy, t, fill, font, anchor=None):              # outlined text, readable over stars
        _text(xy, t, fill=fill, font=font, anchor=anchor, stroke_width=3, stroke_fill=(0, 0, 0))
    d.text = text
    X = x0 + 20; R = x0 + PW - 20; y = [16]

    def head(t):
        y[0] += 8; d.text((X, y[0]), t, fill=HEAD, font=F_H); y[0] += 26
        d.line([X, y[0], R, y[0]], fill=(0, 0, 0), width=4); d.line([X, y[0], R, y[0]], fill=HEAD, width=1); y[0] += 6

    def row(label, value, note=None, sw=None, shape='box'):
        tx = X
        if sw is not None:
            yy = y[0]
            if shape == 'box': d.rectangle([X, yy + 4, X + 13, yy + 17], fill=sw)
            elif shape == 'ring': d.ellipse([X, yy + 3, X + 14, yy + 17], outline=sw, width=2)
            elif shape == 'square': d.rectangle([X, yy + 3, X + 14, yy + 17], outline=sw, width=2)
            elif shape == 'bracket':
                d.line([X, yy + 5, X + 14, yy + 5], fill=sw, width=2); d.line([X, yy + 16, X + 14, yy + 16], fill=sw, width=2)
            elif shape == 'tint': d.rectangle([X, yy + 4, X + 13, yy + 17], outline=sw, width=3)
            tx = X + 22
        d.text((tx, y[0]), label, fill=TXT, font=F_T)
        d.text((R, y[0]), value, fill=TXT, font=F_T, anchor='ra')
        y[0] += 24
        if note:
            d.text((tx, y[0] - 2), note, fill=DIM, font=F_S); y[0] += 19

    i = info
    d.text((X, y[0]), 'NANCY GRACE ROMAN SPACE TELESCOPE', fill=TXT, font=F_H); y[0] += 26
    d.text((X, y[0]), f"Wide Field Instrument, filter {i['filt']} ({i['band']})", fill=DIM, font=F_S); y[0] += 18
    d.text((X, y[0]), 'toward the center of the Milky Way', fill=DIM, font=F_S); y[0] += 18

    head('WHEN AND WHERE')
    row('photo taken', i['utc'] + ' UTC')
    row('shot here', f"{i['fi']:>2} of {i['fn']:>2}", f"{i['dt_min']:+6.1f} min from the first shot of the area")
    row('camera shift', f"{i['dith_x']:+7.1f}\" {i['dith_y']:+7.1f}\"", 'small pointing moves fill the detector gaps')
    row('sky position', f"RA {i['ra']:8.4f} Dec {i['dec']:+8.4f}")
    row('from galactic center', f"{i['gc_deg']:5.2f} deg", 'the center is ~26,000 light-years from us')

    head('DETECTOR AND SPACE EFFECTS')
    row('overexposed star centers', _num(i['n_core'], 5, 'd'), 'pixels filled up within seconds', colors[1])
    row('particle splashes', _num(i['n_hit'], 5, 'd'), 'heavy particles that saturate pixels', colors[2])
    row('cosmic-ray hits', _num(i['n_cr'], 5, 'd'), f"{_num(i['cr_rate'], 4, '.1f')} per cm2 per second, deep space at L2", colors[3], 'tint')
    row('bad pixels', _num(i['defect'], 5, '.2f') + '%', 'fixed to the detector, shift with the camera', colors[4])
    row('afterglow', _num(i['persist'], 5, '.2f') + '%', 'where a bright star sat in an earlier shot', colors[5], 'tint')
    row('guide-star strip', ('yes' if i['gw'] else 'no').rjust(5), 'pixels read fast to steer the telescope', colors[6], 'tint')
    row('no data', _num(i['nodata'], 5, '.1f') + '%', 'gaps between the 18 detectors (shown dim)', colors[0])

    head('MOVING AND CHANGING')
    row('known asteroids', _num(i['n_known'], 4, 'd'), 'arrow shows 5 minutes of motion', colors['known'], 'ring')
    row('unidentified movers', _num(i['n_cand'], 4, 'd'), 'moving, but not in any catalog', colors['cand'], 'ring')
    row('false alarms', _num(i['n_veto'], 4, 'd'), 'looked like movers, failed checks', colors['veto'], 'ring')
    row('fast streaks', _num(i['n_streak'], 4, 'd'), 'long trails within one 60-second shot', colors['streak'], 'bracket')
    row('changing stars', _num(i['n_var'], 4, 'd'), 'brightness changed by over 25%', colors['var'], 'square')

    head('THIS VIEW')
    row('stars visible', '~' + _num(int(float(f"{i['n_stars']:.2g}")), 7, ',d'), 'one of the most crowded skies there is')
    row('size', f"{i['view_w']:4.1f}' x {i['view_h']:3.1f}'", f"1/{i['moon_frac']:.0f} of the full Moon's width")
    row('background glow', _num(i['bkg'], 7, '.3f') + ' ' + i['unit'])

    # time strip: every shot of the area on one line; this view's shots brighter, current one lit
    tl = i.get('timeline')
    if tl:
        y[0] += 12; d.text((X, y[0]), 'SHOTS OF THIS AREA, 1 MINUTE EACH', fill=HEAD, font=F_S); y[0] += 22
        t0_, t1_ = tl['t0'], tl['t1']; L0, L1 = X + 6, R - 6; yy = y[0] + 12
        fx = lambda t: L0 + (L1 - L0) * (t - t0_) / max(t1_ - t0_, 1e-6)
        d.line([L0, yy, L1, yy], fill=(0, 0, 0), width=5); d.line([L0, yy, L1, yy], fill=DIM, width=1)
        for j, t in enumerate(tl['times']):
            xx = fx(t); cur = j == tl['cur']; inv = j in tl['inview']
            col = (255, 255, 0) if cur else (TXT if inv else (90, 90, 100))
            h_ = 12 if cur else (8 if inv else 5)
            d.line([xx, yy - h_, xx, yy + h_], fill=(0, 0, 0), width=6 if cur else 4); d.line([xx, yy - h_, xx, yy + h_], fill=col, width=3 if cur else 2)
        d.text((L0, yy + 16), f"{t0_:+.0f} min", fill=DIM, font=F_S); d.text((L1, yy + 16), f"{t1_:+.0f} min", fill=DIM, font=F_S, anchor='ra')
        d.text(((L0 + L1) / 2, yy + 16), 'lit: in this view', fill=DIM, font=F_S, anchor='ma')

    # bottom block: area map with the current view, compass, scale bar
    th_ = thumb.size[1] if thumb is not None else 200
    yb = H - 60 - th_ - 24
    d.text((X, yb), 'AREA MAP', fill=HEAD, font=F_S)
    if thumb is not None:
        tx0, ty0 = X, yb + 20
        region = im.crop((tx0, ty0, tx0 + thumb.size[0], ty0 + thumb.size[1]))
        im.paste(Image.blend(region, thumb, 0.75), (tx0, ty0))
        d.rectangle([tx0 - 1, ty0 - 1, tx0 + thumb.size[0], ty0 + thumb.size[1]], outline=DIM, width=1)
        for P_ in i.get('map_dets', []):                     # this shot's 18 detectors
            d.polygon([(tx0 + a_, ty0 + b_) for a_, b_ in P_], outline=(110, 150, 220))
        for bx in i.get('map_trail', []):                     # views already shown
            d.rectangle([tx0 + bx[0], ty0 + bx[1], tx0 + bx[2], ty0 + bx[3]], outline=(120, 110, 40), width=1)
        if view_box is not None:
            vx0, vy0, vx1, vy1 = view_box
            d.rectangle([tx0 + vx0, ty0 + vy0, tx0 + vx1, ty0 + vy1], outline=(255, 255, 0), width=2)
        tw = thumb.size[0]
    else:
        tw = 240
    cx = X + tw + 90; cy = yb + 90                               # compass: north up, east left
    d.line([cx, cy, cx, cy - 46], fill=TXT, width=2); d.polygon([(cx, cy - 54), (cx - 6, cy - 42), (cx + 6, cy - 42)], fill=TXT)
    d.line([cx, cy, cx - 46, cy], fill=TXT, width=2); d.polygon([(cx - 54, cy), (cx - 42, cy - 6), (cx - 42, cy + 6)], fill=TXT)
    d.text((cx, cy - 58), 'N', fill=TXT, font=F_S, anchor='md'); d.text((cx - 60, cy), 'E', fill=TXT, font=F_S, anchor='rm')
    bl = int(round(10 / PS))                                     # 10 arcsec scale bar
    sx, sy = cx - 70, yb + 150
    d.line([sx, sy, sx + bl, sy], fill=TXT, width=3); d.line([sx, sy - 6, sx, sy + 6], fill=TXT, width=2); d.line([sx + bl, sy - 6, sx + bl, sy + 6], fill=TXT, width=2)
    d.text((sx + bl + 10, sy), '10"', fill=TXT, font=F_S, anchor='lm')
    d.text((sx, sy + 14), 'Moon is 180x wider', fill=DIM, font=F_S)
    d.text((X, H - 40), 'Data: NASA Roman, public archive (MAST),', fill=DIM, font=F_S)
    d.text((X, H - 22), f"program 1054. Independent visualization.", fill=DIM, font=F_S)
    return im
