"""Near-infrared colors, binarity and short lightcurves of the dataset K Kuiper belt candidates.

Input: out/orion/k_kbo_tracks.csv (68 candidates: detector, F106 binned start pixel x,y and total
displacement dx,dy over the F106 block, from 24_k_shiftstack.py), uploaded to {W}/kcolors/tracks.csv.

Per detector and filter (F106, F158, F146), at native resolution (0.11"):
  1. read every cal frame; for each candidate cut a 121 px box fixed on the sky (aligned to the
     filter's first frame by the WCS, subpixel shifts with a cubic spline, bad pixels masked);
  2. subtract the per-pixel median over frames (static sky; the object moves 15-35 px per block);
  3. refine the motion: 7x7 grid of rate offsets (+-1.5 px/h), keep the one whose stack has the
     highest PSF-matched peak near the prediction;
  4. stack along the refined track (inverse-variance weights), aperture photometry r = 3 px with a
     sky annulus 8-12 px, calibrated to nJy with isolated catalog stars measured the same way in the
     first frame (catalog psf_flux is total flux, so the aperture correction cancels);
  5. fit one PSF and two PSFs (empirical PSF from the same stars) to the stack; the same fit on a
     fake single mover injected 25 px away along a parallel track, with the same flux, measures what
     the stacking alone does to a point source;
  6. per-frame aperture fluxes along the track (lightcurve).
Runs on the Nexus. Writes {W}/kcolors/colors.csv, lc.csv, stamps_<id>_<filt>.npz.
"""
import io, os, time, glob
import pyarrow.parquet as pq
import numpy as np, pandas as pd
from scipy.ndimage import shift as nd_shift, convolve
from scipy.optimize import least_squares
exec(open('/home/jovyan/work/roman_gc/_24.py').read())   # frames, _FS, W, rdm, pq via peak_per_njy

OUTC = f'{W}/kcolors'; os.makedirs(OUTC, exist_ok=True)
S = 121; H = S // 2            # sky box (native px)
ST = 41; HS = ST // 2          # stamp around the object
R_AP = 3.0; ANN = (8.0, 12.0)
FILTS = ('F106', 'F158', 'F146')
yy, xx = np.mgrid[-HS:HS + 1, -HS:HS + 1]


def read_native(fs):
    for k in range(3):
        try:
            with rdm.open(io.BytesIO(_FS.cat(f'stpubdata/roman/public/1083/L2/{fs}_cal.asdf'))) as dm:
                d = np.array(dm.data, np.float32); dq = np.asarray(dm.dq)
                d[(dq & 3) > 0] = np.nan
                return d, dm.meta.wcs
        except Exception as e:
            print('  retry', fs, type(e).__name__, str(e)[:80], flush=True); time.sleep(3)
    return None


def subshift(a, dy, dx, order=3):
    """Shift with NaN handling: spline on zero-filled data, mask shifted linearly."""
    m = np.isfinite(a)
    s = nd_shift(np.where(m, a, 0), (dy, dx), order=order, mode='constant', cval=0)
    ms = nd_shift(m.astype(np.float32), (dy, dx), order=1, mode='constant', cval=0)
    s[ms < 0.99] = np.nan
    return s


def cut(d, x, y, half):
    """Box of half-size `half` centered at float (x, y), resampled so (x, y) lands on the center pixel."""
    ix, iy = int(round(x)), int(round(y)); p = half + 3
    if not (p <= ix < d.shape[1] - p and p <= iy < d.shape[0] - p): return None
    b = d[iy - p:iy + p + 1, ix - p:ix + p + 1]
    b = subshift(b, -(y - iy), -(x - ix))
    return b[3:-3, 3:-3]


def aper(st, x0=0.0, y0=0.0):
    r = np.hypot(xx - x0, yy - y0)
    ap, an = r <= R_AP, (r >= ANN[0]) & (r <= ANN[1])
    v = st[an][np.isfinite(st[an])]
    if v.size < 20 or not np.isfinite(st[ap]).all(): return np.nan, np.nan
    bg = np.median(v); s = 1.4826 * np.median(np.abs(v - bg))
    return float(st[ap].sum() - bg * ap.sum()), float(s * np.sqrt(ap.sum() * (1 + np.pi / 2 * ap.sum() / v.size)))


def stars(fs, w, d):
    """Isolated catalog stars of one frame: calibration (nJy per aperture unit) and empirical PSF."""
    T = pq.ParquetFile(_FS.open(f'stpubdata/roman/public/1083/L4/{fs}_cat.parquet')).read(
        columns=['ra', 'dec', 'psf_flux', 'psf_flags']).to_pandas()
    T = T[T.psf_flux > 0]
    from scipy.spatial import cKDTree
    x, y = (np.asarray(v, float) for v in w.invert(T.ra.values, T.dec.values))
    ok = np.isfinite(x) & np.isfinite(y)
    T, x, y = T[ok], x[ok], y[ok]
    nn = cKDTree(np.c_[x, y]).query(np.c_[x, y], 2)[0][:, 1]
    m = 31.4 - 2.5 * np.log10(T.psf_flux.values)
    sel = (T.psf_flags.values == 0) & (m > 18.5) & (m < 21.5) & (nn > 25)
    cal, psf = [], []
    for X, Y, F in zip(x[sel], y[sel], T.psf_flux.values[sel]):
        st = cut(d, X, Y, HS)
        if st is None: continue
        f, e = aper(st)
        if not np.isfinite(f) or f <= 0: continue
        cal.append(F / f)
        r = np.hypot(xx, yy); bg = np.nanmedian(st[(r >= ANN[0]) & (r <= ANN[1])])
        psf.append((st - bg) / f)
        if len(cal) >= 80: break
    P = np.nanmedian(np.array(psf), 0); P[~np.isfinite(P)] = 0
    return float(np.median(cal)), float(1.4826 * np.median(np.abs(np.array(cal) - np.median(cal))) / np.sqrt(len(cal))) / float(np.median(cal)), P, len(cal)


def psf_model(P, a, x0, y0):
    return a * nd_shift(P, (y0, x0), order=3, mode='constant', cval=0)


def fit_psf(st, P, sig, r=10):
    m = (np.hypot(xx, yy) <= r) & np.isfinite(st)
    f1 = lambda p: ((psf_model(P, p[0], p[1], p[2]) + p[3] - st)[m]) / sig
    a0 = max(np.nansum(st[np.hypot(xx, yy) <= R_AP]), 1e-3)
    s1 = least_squares(f1, [a0, 0, 0, 0], bounds=([0, -3, -3, -np.inf], [np.inf, 3, 3, np.inf]))
    res = st - psf_model(P, *s1.x[:3]) - s1.x[3]
    best = None
    for ang in np.arange(0, 180, 30):                      # two-PSF fits from several starting separations
        for sep in (1.0, 2.0, 3.5):
            dx, dy = sep / 2 * np.cos(np.radians(ang)), sep / 2 * np.sin(np.radians(ang))
            f2 = lambda p: ((psf_model(P, p[0], p[1], p[2]) + psf_model(P, p[3], p[4], p[5]) + p[6] - st)[m]) / sig
            p0 = [0.7 * s1.x[0], s1.x[1] + dx, s1.x[2] + dy, 0.3 * s1.x[0], s1.x[1] - dx, s1.x[2] - dy, s1.x[3]]
            s2 = least_squares(f2, p0, bounds=([0, -5, -5, 0, -5, -5, -np.inf], [np.inf, 5, 5, np.inf, 5, 5, np.inf]))
            if best is None or s2.cost < best.cost: best = s2
    p = best.x
    sep = np.hypot(p[1] - p[4], p[2] - p[5]) * 0.11
    ratio = min(p[0], p[3]) / max(p[0], p[3], 1e-9)
    return dict(chi2_1=2 * s1.cost, chi2_2=2 * best.cost, npix=int(m.sum()), sep_as=sep, comp_ratio=ratio)


def centroid(st, P, sig, r=6):
    """Single-PSF fit for the position (stamp px, relative to the center) with 1-sigma errors."""
    m = (np.hypot(xx, yy) <= r) & np.isfinite(st)
    f1 = lambda p: ((psf_model(P, p[0], p[1], p[2]) + p[3] - st)[m]) / sig
    a0 = max(np.nansum(st[np.hypot(xx, yy) <= R_AP]), 1e-3)
    s = least_squares(f1, [a0, 0, 0, 0], bounds=([0, -3, -3, -np.inf], [np.inf, 3, 3, np.inf]))
    J = s.jac; cov = np.linalg.pinv(J.T @ J) * max(1.0, 2 * s.cost / max(m.sum() - 4, 1))
    return s.x[1], s.x[2], float(np.sqrt(cov[1, 1])), float(np.sqrt(cov[2, 2]))


def stack_track(R, sigk, pos, order=1, half=HS):
    acc = np.zeros((2 * half + 1,) * 2); wsum = np.zeros_like(acc)
    for k in range(len(R)):
        st = cut(R[k], pos[k, 0], pos[k, 1], half) if order == 3 else None
        if order != 3:
            ix, iy = pos[k]; p = half + 3
            i0, j0 = int(round(ix)), int(round(iy))
            if not (p <= i0 < R.shape[2] - p and p <= j0 < R.shape[1] - p): continue
            b = R[k, j0 - p:j0 + p + 1, i0 - p:i0 + p + 1]
            st = subshift(b, -(iy - j0), -(ix - i0), order=1)[3:-3, 3:-3]
        if st is None: continue
        v = np.isfinite(st); w = 1 / sigk[k] ** 2
        acc[v] += st[v] * w; wsum[v] += w
    with np.errstate(all='ignore'):
        return acc / wsum, 1 / np.sqrt(np.nanmax(wsum))


def process(R, sigk, pos_fn, P, th):
    """Refine the rate, stack, measure. pos_fn(dvx, dvy) -> per-frame (x, y) in the box."""
    Pm = P[HS - 4:HS + 5, HS - 4:HS + 5]
    best = None
    for dvx in np.linspace(-1.5, 1.5, 7):
        for dvy in np.linspace(-1.5, 1.5, 7):
            st, _ = stack_track(R, sigk, pos_fn(dvx, dvy), order=1, half=8)
            c = convolve(np.nan_to_num(st), Pm, mode='constant')[8 - 3:8 + 4, 8 - 3:8 + 4]
            if best is None or c.max() > best[0]: best = (c.max(), dvx, dvy)
    _, cx, cy = best
    for dvx in cx + np.linspace(-0.5, 0.5, 9):            # fine pass, 0.125 px/h steps
        for dvy in cy + np.linspace(-0.5, 0.5, 9):
            st, _ = stack_track(R, sigk, pos_fn(dvx, dvy), order=1, half=8)
            c = convolve(np.nan_to_num(st), Pm, mode='constant')[8 - 3:8 + 4, 8 - 3:8 + 4]
            if c.max() > best[0]: best = (c.max(), dvx, dvy)
    _, dvx, dvy = best
    pos = pos_fn(dvx, dvy)
    st, s_mean = stack_track(R, sigk, pos, order=3)
    # recenter on the PSF-matched peak within 3 px
    c = convolve(np.nan_to_num(st), Pm, mode='constant')
    sub = c[HS - 3:HS + 4, HS - 3:HS + 4]; j = np.unravel_index(np.argmax(sub), sub.shape)
    dy0, dx0 = j[0] - 3, j[1] - 3
    pos = pos + np.array([dx0, dy0])
    st, s_mean = stack_track(R, sigk, pos, order=3)
    f, e = aper(st)
    lc = []
    for k in range(len(R)):
        s1 = cut(R[k], pos[k, 0], pos[k, 1], HS)
        lc.append(aper(s1) if s1 is not None else (np.nan, np.nan))
    return st, f, e, (dvx, dvy, dx0, dy0), np.array(lc), pos


def do_det(det, T):
    out_rows, lc_rows = [], []
    # F106 frame-0 WCS defines the tracks
    a6 = frames('F106', det); t0 = a6.t.min(); T_h = (a6.t.max() - t0) * 24
    _, _, w0 = _read(a6.fileSetName[0])
    tr = {}
    for _, p in T.iterrows():
        r0, d0 = (float(v) for v in w0((p.x + 0.5) * BIN - 0.5, (p.y + 0.5) * BIN - 0.5))
        r1, d1 = (float(v) for v in w0((p.x + p.dx + 0.5) * BIN - 0.5, (p.y + p.dy + 0.5) * BIN - 0.5))
        tr[p.id] = (r0, d0, (r1 - r0) / T_h, (d1 - d0) / T_h)
    for filt in FILTS:
        tt = time.time()
        a = frames(filt, det)
        first = read_native(a.fileSetName[0]); wref = first[1]
        cal, cal_err, P, nstar = stars(a.fileSetName[0], wref, first[0])
        th = (a.t.values - t0) * 24
        tm = th.mean()
        cen = {}
        for oid, (r0, d0, vr, vd) in tr.items():
            Xc, Yc = (float(v) for v in wref.invert(r0 + vr * tm, d0 + vd * tm))
            if not (np.isfinite(Xc) and np.isfinite(Yc)): continue
            Xi, Yi = int(round(Xc)), int(round(Yc))
            cen[oid] = (Xi, Yi, *(float(v) for v in wref(Xi, Yi)))

        def boxes(fs):
            r = first if fs == a.fileSetName[0] else read_native(fs)
            out = {}
            for oid, (Xi, Yi, rr, dd) in cen.items():
                b = None
                if r is not None:
                    xk, yk = (float(v) for v in r[1].invert(rr, dd))
                    if np.isfinite(xk) and np.isfinite(yk): b = cut(r[0], xk, yk, H)
                out[oid] = b if b is not None else np.full((S, S), np.nan, np.float32)
            return out
        with ThreadPoolExecutor(3) as ex:
            B = list(ex.map(boxes, a.fileSetName))
        del first
        for oid, (Xi, Yi, rr, dd) in cen.items():
            r0, d0, vr, vd = tr[oid]
            cube = np.array([b[oid] for b in B])
            with np.errstate(all='ignore'):
                med = np.nanmedian(cube, 0); R = cube - med[None]
            sigk = np.array([1.4826 * np.nanmedian(np.abs(r[np.isfinite(r)])) if np.isfinite(r).sum() > 100 else np.inf for r in R])
            # object pixel position in the box at each frame, given rate offsets (px/h in box axes)
            xy = np.array([[float(v) for v in wref.invert(r0 + vr * t, d0 + vd * t)] for t in th]) - [Xi - H, Yi - H]

            def pos_fn(dvx, dvy, base=xy):
                return base + np.c_[dvx * (th - tm), dvy * (th - tm)]
            st, f, e, ref, lc, pos = process(R, sigk, pos_fn, P, th)
            # fake: same flux, parallel track 25 px away perpendicular to the motion
            mv = xy[-1] - xy[0]; nrm = np.array([-mv[1], mv[0]]) / max(np.hypot(*mv), 1e-6)
            rng = np.random.default_rng(abs(hash((oid, filt))) % 2**32)
            frate = rng.uniform(-0.4, 0.4, 2)                 # off the rate grid, like a real object
            fpos = pos + 25 * nrm + np.c_[frate[0] * (th - tm), frate[1] * (th - tm)]
            Rf = R.copy(); amp = f if np.isfinite(f) and f > 0 else 0
            for k in range(len(Rf)):
                fx, fy = fpos[k]; ix, iy = int(round(fx)), int(round(fy))
                if HS <= ix < S - HS and HS <= iy < S - HS:
                    Rf[k, iy - HS:iy + HS + 1, ix - HS:ix + HS + 1] += psf_model(P, amp, fx - ix, fy - iy)
            stf, ff, fe, _, _, _ = process(Rf, sigk, lambda dvx, dvy: pos + 25 * nrm + np.c_[dvx * (th - tm), dvy * (th - tm)], P, th)
            sig_st = 1.4826 * np.nanmedian(np.abs(st[np.hypot(xx, yy) > 10] - np.nanmedian(st[np.hypot(xx, yy) > 10])))
            # astrometry: object position at the mean frame time (pos is linear in time)
            cx, cy, ex, ey = centroid(st, P, sig_st)
            pm = pos.mean(0) + [cx, cy] + [Xi - H, Yi - H]
            ra_m, de_m = (float(v) for v in wref(pm[0], pm[1]))
            t_mid = float(a.t.mean())
            row = dict(id=oid, det=det, filt=filt, n=len(R), flux_njy=f * cal, err_njy=e * cal, cal_rel_err=cal_err, nstar=nstar,
                       snr=f / e if e > 0 else np.nan, dvx=ref[0], dvy=ref[1], dx0=ref[2], dy0=ref[3],
                       fake_recovery=ff / f if f > 0 else np.nan,
                       t_mid_mjd=t_mid, ra_mid=ra_m, dec_mid=de_m, pos_err_as=0.11 * float(np.hypot(ex, ey) / np.sqrt(2)))
            if np.isfinite(f) and f / e > 15:
                for tag, s_ in (('', st), ('fake_', stf)):
                    for k_, v_ in fit_psf(s_, P, sig_st).items(): row[tag + k_] = v_
            out_rows.append(row)
            for k in range(len(lc)):
                lc_rows.append(dict(id=oid, filt=filt, t_mjd=a.t[k], flux_njy=lc[k, 0] * cal, err_njy=lc[k, 1] * cal))
            np.savez_compressed(f'{OUTC}/stamps_{oid}_{filt}.npz', st=st, fake=stf, psf=P, sig=sig_st)
        del B
        print(f'{det} {filt}: {len(a)} frames, {nstar} stars, cal {cal:.4g} nJy/unit, {time.time() - tt:.0f}s', flush=True)
    return out_rows, lc_rows


def run(dets=None):
    T = pd.read_csv(f'{OUTC}/tracks.csv')
    dets = dets or sorted(T.det.unique())
    for det in dets:
        if os.path.exists(f'{OUTC}/colors_{det}.csv'): continue
        try:
            o, l = do_det(det, T[T.det == det])
            pd.DataFrame(o).to_csv(f'{OUTC}/colors_{det}.csv', index=False)
            pd.DataFrame(l).to_csv(f'{OUTC}/lc_{det}.csv', index=False)
        except Exception as e:
            import traceback; traceback.print_exc()
            print(f'{det}: ERROR {type(e).__name__} {str(e)[:200]}', flush=True)
    C = pd.concat([pd.read_csv(p) for p in sorted(glob.glob(f'{OUTC}/colors_WFI*.csv'))]); C.to_csv(f'{OUTC}/colors.csv', index=False)
    L = pd.concat([pd.read_csv(p) for p in sorted(glob.glob(f'{OUTC}/lc_WFI*.csv'))]); L.to_csv(f'{OUTC}/lc.csv', index=False)
    print('ALL DONE', len(C), flush=True)
