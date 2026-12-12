"""Shift-and-stack search for slow movers (Kuiper belt, Centaurs, Hildas/Trojans) in dataset K
(program 1083 plan 1: one ecliptic field, 294 s exposures, no dithering; F146 2 h, F106 3.9 h, F158 3.9 h).

Per detector and filter:
  1. read every cal image, bin 2x2 (0.22"/px; the F106/F158 PSF is undersampled, so little S/N is lost),
     register to the first frame with the WCS (integer binned-pixel offsets; the pointing barely moves);
  2. subtract the per-pixel median over all frames (static sky), mask bad/saturated pixels and the
     cores of bright stars, clip single-frame outliers above CLIP sigma (cosmic rays, fast asteroids);
  3. for every total displacement D (integer binned pixels) inside the allowed rate/angle sectors,
     sum the frames shifted by D * (t_k - t_0) / T; keep the per-pixel maximum S/N and its D;
  4. inject fake movers (known flux, random D) into a copy and rerun to measure completeness.
Runs on the Nexus (romannexus kernel). Output: {W}/kstack/<filt>_<det>_cands.csv and fakes.
"""
import io, os, time, json
import numpy as np, pandas as pd
import s3fs, roman_datamodels as rdm
from concurrent.futures import ThreadPoolExecutor
from astropy.coordinates import SkyCoord, BarycentricTrueEcliptic
import astropy.units as u
from astropy.time import Time

W = '/home/jovyan/work/roman_gc'
OUT = os.environ.get('KSTACK_OUT', f'{W}/kstack'); os.makedirs(OUT, exist_ok=True)
BIN = 2
PIX = 0.11 * BIN                  # arcsec per binned pixel
RATE = (0.25, 2.2)                # arcsec/hour
HALF_ANGLE = 15.0                 # degrees either side of the ecliptic, both directions
CLIP = float(os.environ.get('KSTACK_CLIP', 6.0))   # per-frame clip; 6 hides movers brighter than F106 ~26.5
_FS = s3fs.S3FileSystem(anon=True)


def frames(filt, det):
    a = pd.read_csv(f'{W}/orion/obs_1083_all.csv')
    a = a[(a.execution_plan == 1) & (a.optical_element == filt) & (a.detector == det)].copy()
    a['t'] = Time(list(a.exposure_start_time.str[:23])).mjd + a.exposure_time / 2 / 86400
    return a.sort_values('t').reset_index(drop=True)


def _read(fs):
    for k in range(3):
        try:
            with rdm.open(io.BytesIO(_FS.cat(f'stpubdata/roman/public/1083/L2/{fs}_cal.asdf'))) as dm:
                d = np.asarray(dm.data, np.float32); dq = np.asarray(dm.dq)
                bad = (dq & (1 | 2)) > 0                       # DO_NOT_USE, SATURATED
                d = np.where(bad, np.nan, d)
                n = d.shape[0] // BIN * BIN
                b = d[:n, :n].reshape(n // BIN, BIN, n // BIN, BIN)
                with np.errstate(all='ignore'):
                    b = np.nanmean(b, axis=(1, 3)) * BIN * BIN    # summed flux per binned pixel
                c = dm.data.shape[0] / 2
                ra, dec = dm.meta.wcs(c, c)
                return b.astype(np.float32), (float(ra), float(dec)), dm.meta.wcs
        except Exception as e:
            print('  retry', fs, type(e).__name__, str(e)[:80], flush=True); time.sleep(3)
    return None


def load(filt, det):
    a = frames(filt, det)
    with ThreadPoolExecutor(3) as ex:
        R = list(ex.map(_read, a.fileSetName))
    keep = [i for i, r in enumerate(R) if r is not None]
    a = a.loc[keep].reset_index(drop=True); R = [R[i] for i in keep]
    w0 = R[0][2]
    # integer binned-pixel offset of each frame relative to frame 0, from the WCS at the detector center
    off = []
    for _, (ra, dec), w in R:
        x, y = w0.invert(ra, dec); c = R[0][0].shape[0] * BIN / 2
        off.append((int(round((float(x) - c) / BIN)), int(round((float(y) - c) / BIN))))
    return a, np.stack([r[0] for r in R]), np.array(off), w0


def register(cube, off):
    """Shift frames so the sky lines up with frame 0 (integer binned pixels; NaN-filled edges)."""
    out = np.full_like(cube, np.nan)
    n = cube.shape[1]
    for k, (dx, dy) in enumerate(off):
        ys, yd = (slice(0, n - dy), slice(dy, n)) if dy >= 0 else (slice(-dy, n), slice(0, n + dy))
        xs, xd = (slice(0, n - dx), slice(dx, n)) if dx >= 0 else (slice(-dx, n), slice(0, n + dx))
        out[k][yd, xd] = cube[k][ys, xs]
    return out


def residuals(cube):
    with np.errstate(all='ignore'):
        med = np.nanmedian(cube, 0)
        R = cube - med[None]
        sig = np.array([1.4826 * np.nanmedian(np.abs(r[np.isfinite(r)][::7])) for r in R])
        Z = R / sig[:, None, None]
    # mask bright-star cores and their wings where the median subtraction is noisy
    msk = ~np.isfinite(med) | (med > np.nanpercentile(med, 99.5))
    from scipy.ndimage import binary_dilation
    msk = binary_dilation(msk, iterations=2)
    Z[:, msk] = np.nan
    Z[np.abs(Z) > CLIP] = np.nan
    return Z.astype(np.float32), med, sig


def ecliptic_pa(w0, n):
    """Position angle in binned-pixel coordinates of the direction of decreasing ecliptic longitude."""
    c = n * BIN / 2
    ra, dec = w0(c, c)
    e = SkyCoord(ra * u.deg, dec * u.deg).transform_to(BarycentricTrueEcliptic())
    p2 = SkyCoord(lon=e.lon - 0.01 * u.deg, lat=e.lat, frame=BarycentricTrueEcliptic()).icrs
    x, y = w0.invert(p2.ra.deg, p2.dec.deg)
    return np.arctan2((float(y) - c), (float(x) - c))   # radians, west along the ecliptic


def displacements(T_h, pa_west):
    """Integer total displacements (binned px) over the span T_h for rates in RATE, within HALF_ANGLE
    of the ecliptic in both directions."""
    rmax = int(np.ceil(RATE[1] * T_h / PIX)) + 1
    g = np.arange(-rmax, rmax + 1)
    DX, DY = np.meshgrid(g, g)
    r = np.hypot(DX, DY) * PIX / T_h
    ang = np.arctan2(DY, DX)
    dw = np.abs((ang - pa_west + np.pi) % (2 * np.pi) - np.pi)
    ok = (r >= RATE[0]) & (r <= RATE[1]) & ((dw <= np.radians(HALF_ANGLE)) | (dw >= np.pi - np.radians(HALF_ANGLE)))
    return np.c_[DX[ok], DY[ok]]


def stack(Z, frac, D):
    """Max S/N over displacements. Z: (nf, n, n) noise-normalized, NaN = no data."""
    nf, n, _ = Z.shape
    V = np.isfinite(Z); Z0 = np.where(V, Z, 0).astype(np.float32); V = V.astype(np.float32)
    best = np.full((n, n), -np.inf, np.float32); arg = np.zeros((n, n), np.int32)
    S = np.empty((n, n), np.float32); N = np.empty((n, n), np.float32)
    for j, (dx, dy) in enumerate(D):
        S.fill(0); N.fill(0)
        for k in range(nf):
            sx, sy = int(round(-dx * frac[k])), int(round(-dy * frac[k]))   # move frame k back along the track
            ys, yd = (slice(0, n - sy), slice(sy, n)) if sy >= 0 else (slice(-sy, n), slice(0, n + sy))
            xs, xd = (slice(0, n - sx), slice(sx, n)) if sx >= 0 else (slice(-sx, n), slice(0, n + sx))
            S[yd, xd] += Z0[k][ys, xs]; N[yd, xd] += V[k][ys, xs]
        with np.errstate(all='ignore'):
            snr = S / np.sqrt(N)
        snr[N < 0.6 * nf] = -np.inf
        m = snr > best; best[m] = snr[m]; arg[m] = j
    return best, arg


def peaks(best, arg, D, thr, r=3):
    from scipy.ndimage import maximum_filter
    mx = maximum_filter(np.where(np.isfinite(best), best, -1e9), size=2 * r + 1)
    y, x = np.where((best == mx) & (best >= thr))
    return pd.DataFrame({'x': x, 'y': y, 'snr': best[y, x], 'dx': D[arg[y, x], 0], 'dy': D[arg[y, x], 1]})


def inject(Z, sig, frac, n_fake, flux_e, rng, D):
    """Add point sources (all flux in one binned pixel plus a little spill) moving along random D."""
    nf, n, _ = Z.shape
    Zf = Z.copy(); rows = []
    for i in range(n_fake):
        x0, y0 = rng.uniform(40, n - 40, 2); dx, dy = D[rng.integers(len(D))]
        f = flux_e[i % len(flux_e)]
        for k in range(nf):
            x, y = x0 + dx * frac[k], y0 + dy * frac[k]
            ix, iy = int(round(x)), int(round(y))
            if np.isfinite(Zf[k, iy, ix]): Zf[k, iy, ix] += 0.8 * f / sig[k]
        rows.append(dict(x=x0, y=y0, dx=dx, dy=dy, flux=f))
    return Zf, pd.DataFrame(rows)


def peak_per_njy(med, w0, fs, n_bins):
    """Binned-pixel peak value per nJy of catalog psf_flux, from isolated unsaturated catalog stars of
    the first frame (includes the fraction of a point source that lands in its brightest binned pixel)."""
    import pyarrow.parquet as pq
    T = pq.ParquetFile(_FS.open(f'stpubdata/roman/public/1083/L4/{fs}_cat.parquet')).read(
        columns=['ra', 'dec', 'psf_flux', 'psf_flags']).to_pandas()
    T = T[(T.psf_flags == 0) & (T.psf_flux > 0)]
    m = 31.4 - 2.5 * np.log10(T.psf_flux)
    T = T[(m > 20) & (m < 22.5)]
    x, y = w0.invert(T.ra.values, T.dec.values)
    bx, by = np.floor(np.asarray(x) / BIN).astype(int), np.floor(np.asarray(y) / BIN).astype(int)
    ok = (bx > 2) & (by > 2) & (bx < n_bins - 3) & (by < n_bins - 3)
    v = []
    for X, Y, F in zip(bx[ok], by[ok], T.psf_flux.values[ok]):
        c = med[Y - 1:Y + 2, X - 1:X + 2]
        if np.all(np.isfinite(c)): v.append(c.max() / F)
    return float(np.median(v)), len(v)


def run(filt, det, n_fake=300, thr=6.5, seed=0):
    t0 = time.time()
    a, cube, off, w0 = load(filt, det)
    cube = register(cube, off)
    Z, med, sig = residuals(cube); del cube
    n = Z.shape[1]
    T_h = (a.t.max() - a.t.min()) * 24; frac = ((a.t - a.t.min()) / (a.t.max() - a.t.min())).values
    D = displacements(T_h, ecliptic_pa(w0, n))
    ppn, nst = peak_per_njy(med, w0, a.fileSetName[0], n)
    print(f'{filt} {det}: {len(a)} frames, span {T_h:.2f} h, offsets max {np.abs(off).max()} px, {len(D)} displacements, '
          f'peak/nJy {ppn:.3g} from {nst} stars, load {time.time() - t0:.0f}s', flush=True)
    best, arg = stack(Z, frac, D)
    P = peaks(best, arg, D, thr); P['filt'] = filt; P['det'] = det
    print(f'  real stack {time.time() - t0:.0f}s: {len(P)} peaks >= {thr}', flush=True)
    if n_fake == 0:
        P.to_csv(f'{OUT}/{filt}_{det}_cands.csv', index=False)
        np.save(f'{OUT}/{filt}_{det}_best.npy', best.astype(np.float16))
        return P, None
    rng = np.random.default_rng(seed)
    mags = np.repeat(np.arange(25.5, 29.6, 0.5), int(np.ceil(n_fake / 9)))[:n_fake]
    Zf, F = inject(Z, sig, frac, n_fake, 10 ** (-0.4 * (mags - 31.4)) * ppn, rng, D); F['mag'] = mags
    bf, af = stack(Zf, frac, D)
    Pf = peaks(bf, af, D, thr)
    from scipy.spatial import cKDTree
    d, k = cKDTree(Pf[['x', 'y']].values).query(F[['x', 'y']].values) if len(Pf) else (np.full(len(F), 99), None)
    F['rec'] = d < 2.5
    print(f'  fakes {time.time() - t0:.0f}s: recovery by mag', F.groupby('mag').rec.mean().round(2).to_dict(), flush=True)
    P.to_csv(f'{OUT}/{filt}_{det}_cands.csv', index=False); F.to_csv(f'{OUT}/{filt}_{det}_fakes.csv', index=False)
    np.save(f'{OUT}/{filt}_{det}_best.npy', best.astype(np.float16))
    json.dump(dict(frames=len(a), span_h=T_h, ndisp=len(D), ppn=ppn, sig=sig.tolist(), sec=time.time() - t0),
              open(f'{OUT}/{filt}_{det}_meta.json', 'w'))
    return P, F


def confirm(det, P, ref_filt='F106', other=('F158', 'F146'), H=4):
    """Stack the other filters' frames along each candidate's sky track (extrapolated from the F106
    detection). Adds <filt>_snr_at (at the predicted pixel), _snr_max9 (best within +-H) and _dpix."""
    a6 = frames(ref_filt, det); t0, t1 = a6.t.min(), a6.t.max(); T_h = (t1 - t0) * 24
    _, _, w0 = _read(a6.fileSetName[0])
    tr = []
    for _, p in P.iterrows():
        r0, d0 = (float(v) for v in w0((p.x + 0.5) * BIN - 0.5, (p.y + 0.5) * BIN - 0.5))
        r1, d1 = (float(v) for v in w0((p.x + p.dx + 0.5) * BIN - 0.5, (p.y + p.dy + 0.5) * BIN - 0.5))
        tr.append((r0, d0, (r1 - r0) / T_h, (d1 - d0) / T_h))
    P = P.copy(); P['ra0'] = [t[0] for t in tr]; P['dec0'] = [t[1] for t in tr]
    P['rate_as_h'] = np.hypot(P.dx, P.dy) * PIX / T_h; P['t0_mjd'] = t0
    for filt in other:
        a, cube, off, w = load(filt, det); cube = register(cube, off); Z, med, sig = residuals(cube); del cube
        n = Z.shape[1]; res = []
        for (r0, d0, vr, vd) in tr:
            acc = np.zeros((2 * H + 1,) * 2); cnt = np.zeros_like(acc)
            for k in range(len(a)):
                dt = (a.t[k] - t0) * 24
                x, y = w.invert(r0 + vr * dt, d0 + vd * dt)
                if not (np.isfinite(x) and np.isfinite(y)): continue
                xb = int(np.floor((float(x) + 0.5) / BIN)) + off[k][0]; yb = int(np.floor((float(y) + 0.5) / BIN)) + off[k][1]
                if H <= xb < n - H and H <= yb < n - H:
                    cc = Z[k, yb - H:yb + H + 1, xb - H:xb + H + 1]; v = np.isfinite(cc); acc[v] += cc[v]; cnt += v
            with np.errstate(all='ignore'): s = acc / np.sqrt(cnt)
            if not np.isfinite(s).any(): res.append((np.nan, np.nan, np.nan, 0)); continue
            j = np.unravel_index(np.nanargmax(s), s.shape)
            res.append((float(s[H, H]), float(np.nanmax(s)), float(np.hypot(j[0] - H, j[1] - H)), int(cnt[H, H])))
        for i, c in enumerate(('snr_at', 'snr_max9', 'dpix', 'n')): P[f'{filt}_{c}'] = [r[i] for r in res]
        del Z
    return P


def run_all(dets=None, thr=6.5):
    dets = dets or [f'WFI{i:02d}' for i in range(1, 19)]
    for det in dets:
        t0 = time.time()
        if os.path.exists(f'{OUT}/{det}_confirm.csv'): continue
        try:
            if not os.path.exists(f'{OUT}/F106_{det}_cands.csv'):
                run('F106', det, n_fake=0 if det != 'WFI10' else 300, thr=thr)
            P = pd.read_csv(f'{OUT}/F106_{det}_cands.csv')
            C = confirm(det, P); C.to_csv(f'{OUT}/{det}_confirm.csv', index=False)
            good = C[(C.F158_snr_max9 >= 5) & (C.F146_snr_max9.fillna(0) >= 4) | (C.F158_snr_max9 >= 7)]
            print(f'{det}: {len(P)} peaks, {len(good)} seen again in F158/F146, {time.time() - t0:.0f}s', flush=True)
        except Exception as e:
            print(f'{det}: ERROR {type(e).__name__} {str(e)[:200]}', flush=True)
