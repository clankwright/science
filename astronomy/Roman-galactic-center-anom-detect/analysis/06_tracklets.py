# Find moving objects as short tracklets: pairs of same-filter exposures taken 2-12 minutes
# apart that overlap on the sky. Stars stay put; asteroids move 0.2-10"/min and look
# elongated along their motion. A candidate pair must:
#   - be absent at its own position in the other exposure (not static),
#   - be elongated in both exposures,
#   - have its displacement direction match both elongation directions (mod 180 deg),
#   - have similar brightness in both.
# Run on the Nexus: exec(open('06_tracklets.py').read()); run(plan, filt, limit)
import sys, os, time
sys.path.insert(0, '/home/jovyan/work/roman_gc')
import numpy as np, pandas as pd, fsspec
from scipy.spatial import cKDTree
from matplotlib.path import Path
import known_asteroids as ka

TRK = '/home/jovyan/work/roman_gc/cats_trk'
os.makedirs(TRK, exist_ok=True)
COLS = ['ra', 'dec', 'kron_abmag', 'psf_flux', 'psf_flux_err', 'ellipticity', 'orientation_sky',
        'semimajor', 'semiminor', 'roundness1', 'sharpness', 'warning_flags']
STATIC_AS = 0.25       # a source with a counterpart this close in the other exposure is static
ELL_MIN = 0.2
WEAK_ELL = 0.1
ROUND_MAX = -0.8     # known asteroids sit at -1.4..-1.6; stars and artifacts near 0
SMA_RATIO = (0.6, 1.7)  # measured / expected trail semimajor axis
EXPTIME_MIN = 1.0      # effective exposure, minutes
PSF_SIG = 0.07         # arcsec
SNR_MIN = 5
RATE_MAX = 5.0         # arcsec per minute
RATE_MIN = 0.15
PA_TOL = 25.0          # degrees
DMAG_MAX = 1.0


_S3 = None


def _s3():
    global _S3
    if _S3 is None:
        import s3fs
        _S3 = s3fs.S3FileSystem(anon=True)
    return _S3


def fetch(fn, tries=5):
    """Download a whole MAST file into memory in one request. MAST's presigned links expire after
    about 4 seconds, so lazy (range) reads that come later fail with 403."""
    import io, requests
    # Public AWS copy (same region as the Nexus): fast and no presigned links. L1 (uncal) is not there.
    for lvl in (('L2', 'L3') if not fn.endswith('_uncal.asdf') else ()):
        try:
            return io.BytesIO(_s3().cat(f'stpubdata/roman/public/1054/{lvl}/{fn}'))
        except FileNotFoundError:
            continue
        except Exception as e:
            print('  s3 retry', fn, type(e).__name__, str(e)[:60], flush=True)
    for k in range(tries):
        try:
            url = ka.m.get_cloud_uri_map(fn)[fn]
            r = requests.get(url, timeout=600); r.raise_for_status()
            return io.BytesIO(r.content)
        except Exception as e:
            print('  fetch retry', fn, type(e).__name__, str(e)[:60], flush=True); time.sleep(5 * (k + 1))
    return None


def cat(fset):
    p = os.path.join(TRK, fset + '.parquet')
    if not os.path.exists(p):
        fn = fset + '_cat.parquet'
        for k in range(4):
            try:
                b = fetch(fn)
                pd.read_parquet(b, columns=COLS).to_parquet(p, index=False)
                break
            except Exception as e:
                print('  retry', fn, type(e).__name__, str(e)[:60], flush=True); time.sleep(5)
        else:
            return None
    return pd.read_parquet(p)


def tan(ra, dec, ra0, dec0):
    """Gnomonic projection in arcsec; x points east, y north."""
    ra, dec, ra0, dec0 = map(np.radians, (ra, dec, ra0, dec0))
    c = np.sin(dec0) * np.sin(dec) + np.cos(dec0) * np.cos(dec) * np.cos(ra - ra0)
    x = np.cos(dec) * np.sin(ra - ra0) / c
    y = (np.cos(dec0) * np.sin(dec) - np.sin(dec0) * np.cos(dec) * np.cos(ra - ra0)) / c
    return np.degrees(x) * 3600, np.degrees(y) * 3600


def padiff(a, b):
    d = np.abs((a - b) % 180)
    return np.minimum(d, 180 - d)


def pairs_for(a, polys, filt, dtmin=0.01, dtmax=0.2):
    s = a[a.optical_element == filt].sort_values('t')
    idx = s.index.values
    out = []
    for k, i in enumerate(idx):
        for j in idx[k + 1:]:
            dt = (a.t[j] - a.t[i]) * 24
            if dt > dtmax: break
            if dt < dtmin: continue
            if Path(polys[i]).intersects_path(Path(polys[j])):
                out.append((i, j))
    return out


def tracklets(A, B, pa, pb, dt_min, ra0, dec0):
    """Candidate pairs between catalogs A (earlier) and B (later). Both detections must be non-static,
    S/N > SNR_MIN, similar in brightness and mildly elongated; at least one must also pass the strict
    trail tests (elongation, roundness, trail direction along the motion, trail length matching the
    rate). Blends with stars often spoil the shape of one of the two detections."""
    for X in (A, B):
        X['x'], X['y'] = tan(X.ra.values, X.dec.values, ra0, dec0)
        X['snr'] = X.psf_flux / X.psf_flux_err
    A = A[pb.contains_points(np.c_[A.ra, A.dec])]; B = B[pa.contains_points(np.c_[B.ra, B.dec])]
    if len(A) == 0 or len(B) == 0:
        return pd.DataFrame()
    dA, _ = cKDTree(np.c_[B.x, B.y]).query(np.c_[A.x, A.y]); dB, _ = cKDTree(np.c_[A.x, A.y]).query(np.c_[B.x, B.y])
    ca = A[(dA > STATIC_AS) & (A.snr > SNR_MIN) & (A.ellipticity > WEAK_ELL)].reset_index(drop=True)
    cb = B[(dB > STATIC_AS) & (B.snr > SNR_MIN) & (B.ellipticity > WEAK_ELL)].reset_index(drop=True)
    if len(ca) == 0 or len(cb) == 0:
        return pd.DataFrame()
    pairs = cKDTree(np.c_[ca.x, ca.y]).query_ball_tree(cKDTree(np.c_[cb.x, cb.y]), RATE_MAX * dt_min)
    ia = np.repeat(np.arange(len(ca)), [len(p) for p in pairs]); ib = np.concatenate([np.asarray(p, int) for p in pairs]) if len(ia) else np.array([], int)
    if len(ia) == 0:
        return pd.DataFrame()
    a_, b_ = ca.iloc[ia].reset_index(drop=True), cb.iloc[ib].reset_index(drop=True)
    dx, dy = b_.x.values - a_.x.values, b_.y.values - a_.y.values
    rate = np.hypot(dx, dy) / dt_min
    pa_full = np.degrees(np.arctan2(dx, dy)) % 360; pa_mot = pa_full % 180
    dpa1, dpa2 = padiff(pa_mot, a_.orientation_sky.values), padiff(pa_mot, b_.orientation_sky.values)
    sma_exp = np.hypot(rate * EXPTIME_MIN / np.sqrt(12), PSF_SIG)
    q1, q2 = a_.semimajor.values / sma_exp, b_.semimajor.values / sma_exp
    def strong(X, dpa, q):
        return ((X.ellipticity.values > ELL_MIN) & (X.roundness1.values < ROUND_MAX) & (dpa < PA_TOL)
                & (q > SMA_RATIO[0]) & (q < SMA_RATIO[1]))
    s1, s2 = strong(a_, dpa1, q1), strong(b_, dpa2, q2)
    ok = ((rate > RATE_MIN) & (np.abs(a_.kron_abmag.values - b_.kron_abmag.values) < DMAG_MAX) & (s1 | s2))
    if not ok.any():
        return pd.DataFrame()
    R = pd.DataFrame(dict(ra1=a_.ra.values, dec1=a_.dec.values, ra2=b_.ra.values, dec2=b_.dec.values, rate=rate,
                          pa=pa_full, mag1=a_.kron_abmag.values, mag2=b_.kron_abmag.values,
                          ell1=a_.ellipticity.values, ell2=b_.ellipticity.values, r1_1=a_.roundness1.values,
                          r1_2=b_.roundness1.values, snr1=a_.snr.values, snr2=b_.snr.values, dpa1=dpa1, dpa2=dpa2,
                          q1=q1, q2=q2, strong1=s1, strong2=s2))[ok]
    R['cost'] = np.minimum(R.dpa1, R.dpa2) + 20 * np.minimum(np.abs(np.log(R.q1)), np.abs(np.log(R.q2))) - 30 * (R.strong1 & R.strong2)
    return R.sort_values('cost').drop_duplicates(['ra1', 'dec1']).drop_duplicates(['ra2', 'dec2'])


def run(plan, filt, limit=None):
    a, polys = ka.load_footprints(plan)
    P = pairs_for(a, polys, filt)
    if limit: P = P[:limit]
    print(f'plan {plan} {filt}: {len(P)} exposure pairs', flush=True)
    from concurrent.futures import ThreadPoolExecutor
    need = sorted({a.fileSetName[k] for ij in P for k in ij})
    with ThreadPoolExecutor(8) as ex:
        for n, _ in enumerate(ex.map(lambda f: cat(f) is not None, need)):
            if n % 200 == 0: print(f'  prefetched {n}/{len(need)} catalogs', flush=True)
    ck = f'/home/jovyan/work/roman_gc/ckpt/pairs_plan{plan}_{filt}'; os.makedirs(ck, exist_ok=True)
    import glob
    res, start = [], 0
    files = sorted(glob.glob(os.path.join(ck, 'upto_*.pkl')))
    if files and not limit:
        start, res = pd.read_pickle(files[-1]); print(f'  checkpoint: resuming at pair {start}', flush=True)
    for n, (i, j) in enumerate(P):
        if n < start: continue
        if n and n % 200 == 0 and not limit:
            tmp = os.path.join(ck, '.tmp.pkl'); pd.to_pickle((n, res), tmp); os.replace(tmp, os.path.join(ck, f'upto_{n:06d}.pkl'))
        A, B = cat(a.fileSetName[i]), cat(a.fileSetName[j])
        if A is None or B is None: continue
        ra0, dec0 = polys[i][:, 0].mean(), polys[i][:, 1].mean()
        dt = (a.t[j] - a.t[i]) * 1440
        T = tracklets(A, B, Path(polys[i]), Path(polys[j]), dt, ra0, dec0)
        if len(T):
            T['f1'], T['f2'], T['t1'], T['t2'], T['dt_min'] = a.fileSetName[i], a.fileSetName[j], a.t[i], a.t[j], dt
            res.append(T)
        if n % 50 == 0:
            print(f'  {n}/{len(P)} pairs, tracklets so far {sum(len(x) for x in res)}', flush=True)
    R = pd.concat(res, ignore_index=True) if res else pd.DataFrame()
    R.to_csv(f'/home/jovyan/work/roman_gc/tracklets_plan{plan}_{filt}.csv', index=False)
    print(f'plan {plan} {filt}: {len(R)} tracklets', flush=True)
    return R


def score(R, plan):
    """Label tracklets whose first point matches a known-asteroid hit (same exposure time, < 0.3")."""
    K = pd.read_csv(f'/home/jovyan/work/roman_gc/asteroid_obs_plan{plan}.csv')
    K = K[K.hit & (K.sep_as < 0.3)]
    R = R.copy(); R['known'] = ''
    for t1, g in R.groupby('t1'):
        k = K[np.abs(K.t - t1) < 2e-4]
        if len(k) == 0: continue
        for ix, r in g.iterrows():
            d = np.hypot((k.ra_obs.values - r.ra1) * np.cos(np.radians(r.dec1)), k.dec_obs.values - r.dec1) * 3600
            if d.min() < 0.3:
                R.at[ix, 'known'] = k.name.iloc[int(np.argmin(d))]
    return R


def confirm(R, plan, filt, tol=0.5, dtmax_h=6.0):
    """For each pair tracklet, predict the position in every other exposure (any filter, up to dtmax_h
    away) that covers it, and look for a source there that is not a static star. Returns one row per
    (tracklet, exposure) check."""
    a, polys = ka.load_footprints(plan)
    paths = [Path(p) for p in polys]
    out = []
    for n, r in enumerate(R.itertuples()):
        cosd = np.cos(np.radians(r.dec1))
        vra = (r.ra2 - r.ra1) / ((r.t2 - r.t1) * 1440); vdec = (r.dec2 - r.dec1) / ((r.t2 - r.t1) * 1440)  # deg/min
        for i in range(len(a)):
            fs = a.fileSetName[i]
            if fs in (r.f1, r.f2): continue
            dtm = (a.t[i] - r.t1) * 1440
            if abs(dtm) > dtmax_h * 60: continue
            pra, pdec = r.ra1 + vra * dtm, r.dec1 + vdec * dtm
            if not paths[i].contains_point((pra, pdec)): continue
            C = cat(fs)
            if C is None: continue
            d = np.hypot((C.ra.values - pra) * cosd, C.dec.values - pdec) * 3600
            j = int(np.argmin(d))
            # static check: is there a source at that same spot in the first exposure too?
            A = cat(r.f1)
            ds = np.hypot((A.ra.values - C.ra.values[j]) * cosd, A.dec.values - C.dec.values[j]) * 3600
            out.append(dict(trk=r.Index, f=fs, filt=a.optical_element[i], dt_min=dtm, d=d[j],
                            static=ds.min() < 0.25, mag=C.kron_abmag.values[j], ell=C.ellipticity.values[j],
                            hit=(d[j] < tol) and ds.min() >= 0.25))
        if n % 20 == 0:
            print(f'  confirm {n}/{len(R)}', flush=True)
    return pd.DataFrame(out)


def spike_veto(R, mag_lim=16.5, rmax=40.0, pa_tol=6.0, reach0=5.0):
    """Flag tracklets lying on a diffraction spike: a bright star within rmax whose direction
    from the star matches the candidate's motion direction (mod 180) within pa_tol."""
    R = R.copy(); R['spike'] = False; R['spike_star_mag'] = np.nan; R['spike_dist'] = np.nan
    for f, g in R.groupby('f1'):
        A = cat(f); Bright = A[A.kron_abmag < mag_lim]
        for ix, r in g.iterrows():
            x, y = tan(Bright.ra.values, Bright.dec.values, r.ra1, r.dec1)   # star position relative to candidate
            d = np.hypot(x, y); m = (d > 1.0) & (d < rmax)
            if not m.any(): continue
            pa_star = np.degrees(np.arctan2(-x[m], -y[m])) % 180            # direction star -> candidate
            dp = padiff(pa_star, r.pa % 180)
            # brighter stars have longer spikes: reach0 at mag 16, x1.6 per magnitude brighter
            reach = reach0 * 10 ** (0.2 * (16 - Bright.kron_abmag.values[m]))
            hit = (dp < pa_tol) & (d[m] < reach)
            if hit.any():
                k = np.argmin(np.where(hit, d[m], np.inf))
                R.at[ix, 'spike'] = True; R.at[ix, 'spike_star_mag'] = Bright.kron_abmag.values[m][k]; R.at[ix, 'spike_dist'] = d[m][k]
    return R


_DM = {}


def calimg(fs, cache=None):
    import roman_datamodels as rdm
    _DM_ = _DM if cache is None else cache
    if fs not in _DM_:
        if cache is None and len(_DM) > 6: _DM.clear()
        fn = fs + '_cal.asdf'
        b = fetch(fn)
        _DM_[fs] = rdm.open(b) if b is not None else None
    return _DM_[fs]


def sat_veto(R, scale=0.12, min_pix=12, H=120, pixscale=0.11, cache=None):
    """Flag tracklets near a saturated star in either exposure: within scale*npix arcsec of a
    saturated-pixel blob of at least min_pix pixels (diffraction spikes reach further from bigger stars)."""
    from scipy import ndimage
    R = R.copy(); R['satveto'] = False; R['sat_npix'] = 0; R['sat_dist'] = np.nan
    for ix, r in R.iterrows():
        for fs, ra, dec in ((r.f1, r.ra1, r.dec1), (r.f2, r.ra2, r.dec2)):
            dm = calimg(fs, cache)
            if dm is None: continue
            x, y = [float(v) for v in dm.meta.wcs.invert(ra, dec)]
            if not (np.isfinite(x) and np.isfinite(y)): continue
            xi, yi = int(round(x)), int(round(y)); y0, x0 = max(yi - H, 0), max(xi - H, 0)
            sat = (np.asarray(dm.dq[y0:yi + H, x0:xi + H]) & 3) > 0   # SATURATED or DO_NOT_USE (masked cores)
            lab, n = ndimage.label(sat)
            if n == 0: continue
            npx = ndimage.sum(sat, lab, range(1, n + 1)); cm = ndimage.center_of_mass(sat, lab, range(1, n + 1))
            sl = ndimage.find_objects(lab)
            for s_, (cy, cx), bb in zip(npx, cm, sl):
                if s_ < min_pix or s_ > 4000: continue
                if max(bb[0].stop - bb[0].start, bb[1].stop - bb[1].start) > 90: continue   # detector edges, not stars
                d = np.hypot(cx + x0 - x, cy + y0 - y) * pixscale
                if d < min(scale * s_, 10.0) and (np.isnan(R.at[ix, 'sat_dist']) or d < R.at[ix, 'sat_dist']):
                    R.at[ix, 'satveto'] = True; R.at[ix, 'sat_npix'] = int(s_); R.at[ix, 'sat_dist'] = d
    return R


def _phot(dm, ra, dec, r_ap=2.0, r_in=5.0, r_out=8.0):
    x, y = [float(v) for v in dm.meta.wcs.invert(ra, dec)]
    H = int(r_out) + 2
    if not (np.isfinite(x) and np.isfinite(y) and H + 1 <= x < 4087 - H and H + 1 <= y < 4087 - H): return np.nan, np.nan
    xi, yi = int(round(x)), int(round(y))
    cut = np.asarray(dm.data[yi - H:yi + H + 1, xi - H:xi + H + 1], dtype=float)
    dq = np.asarray(dm.dq[yi - H:yi + H + 1, xi - H:xi + H + 1])
    if cut.shape != (2 * H + 1, 2 * H + 1): return np.nan, np.nan
    yy, xx = np.mgrid[-H:H + 1, -H:H + 1]; rr = np.hypot(xx - (x - xi), yy - (y - yi))
    good = (dq & 1) == 0
    ann = good & (rr > r_in) & (rr < r_out); ap = (rr < r_ap)
    if ann.sum() < 10 or (ap & ~good).any(): return np.nan, np.nan
    bkg = np.median(cut[ann]); sig = 1.4826 * np.median(np.abs(cut[ann] - bkg))
    return float((cut[ap] - bkg).sum()), float(sig * np.sqrt(ap.sum()))


def forced(R, cache=None):
    """Forced photometry at both tracklet positions in both exposures.
    A mover shows: A@p1 bright, B@p1 faint, B@p2 bright, A@p2 faint."""
    R = R.copy()
    for ix, r in R.iterrows():
        A, B = calimg(r.f1, cache), calimg(r.f2, cache)
        if A is None or B is None: continue
        a1, ea1 = _phot(A, r.ra1, r.dec1); b1, eb1 = _phot(B, r.ra1, r.dec1)
        a2, ea2 = _phot(A, r.ra2, r.dec2); b2, eb2 = _phot(B, r.ra2, r.dec2)
        d1 = (a1 - b1) / np.hypot(ea1, eb1); d2 = (b2 - a2) / np.hypot(ea2, eb2)
        R.loc[ix, ['fA1', 'fB1', 'fA2', 'fB2', 'sig_drop1', 'sig_rise2']] = [a1, b1, a2, b2, d1, d2]
        R.loc[ix, 'flux_ratio'] = (a1 - b1) / (b2 - a2) if (b2 - a2) != 0 else np.nan
    return R


def _vet_pair(G):
    """Returns (vetted rows, ok). Retries with fresh download links (presigned URLs expire)."""
    for k in range(3):
        try:
            return _vet_pair_(G), True
        except Exception as e:
            err = f'{type(e).__name__} {str(e)[:60]}'; time.sleep(5 * (k + 1))
    print('  pair failed', G.f1.iloc[0], G.f2.iloc[0], err, flush=True)
    return G.iloc[:0], False


def _vet_pair_(G):
    cache = {}
    V = sat_veto(G, cache=cache)
    V = V[~V.satveto]
    if len(V): V = forced(V, cache=cache)
    cache.clear()
    return V


def vet(R, threads=6, ckpt=None, batch=100, redo_f1=()):
    """Spike and saturated-star vetoes, then forced photometry, one exposure pair per job, in parallel.
    passed = a real mover signature. With ckpt (a directory), results are saved every `batch` pairs
    and pairs already saved are skipped on restart."""
    from concurrent.futures import ThreadPoolExecutor
    import glob
    if len(R) == 0: return R
    R = spike_veto(R, reach0=3); R = R[~R.spike]
    groups = {k: g for k, g in R.groupby(['f1', 'f2'])}
    done, out = set(), []
    if ckpt:
        os.makedirs(ckpt, exist_ok=True)
        for f in sorted(glob.glob(os.path.join(ckpt, 'batch_*.pkl'))):
            keys, V = pd.read_pickle(f); done |= set(keys); out.append(V)
        fpath = os.path.join(ckpt, 'failed.txt')
        failed = set(tuple(l.split('|')) for l in open(fpath).read().split()) if os.path.exists(fpath) else set()
        redo = {k for k in done if k in failed or k[0] in set(redo_f1)}
        if redo:
            done -= redo
            out = [v[[(a, b) not in redo for a, b in zip(v.f1, v.f2)]] if len(v) else v for v in out]
            print(f'  redoing {len(redo)} previously failed pairs', flush=True)
        print(f'  checkpoint: {len(done)} of {len(groups)} pairs already vetted', flush=True)
    todo = [k for k in groups if k not in done]
    nb = len(glob.glob(os.path.join(ckpt, 'batch_*.pkl'))) if ckpt else 0
    with ThreadPoolExecutor(threads) as ex:
        for b0 in range(0, len(todo), batch):
            keys = todo[b0:b0 + batch]
            rs = list(ex.map(_vet_pair, [groups[k] for k in keys]))
            bad = [k for k, (v, ok) in zip(keys, rs) if not ok]
            if bad and ckpt:
                open(os.path.join(ckpt, 'failed.txt'), 'a').write(''.join(f'{a}|{b}\n' for a, b in bad))
            res = [v for v, ok in rs if len(v)]
            V = pd.concat(res) if res else R.iloc[:0]
            out.append(V)
            if ckpt:
                tmp = os.path.join(ckpt, f'.tmp_{nb:05d}.pkl'); pd.to_pickle((keys, V), tmp)
                os.replace(tmp, os.path.join(ckpt, f'batch_{nb:05d}.pkl')); nb += 1      # atomic
            print(f'  vetted {len(done) + b0 + len(keys)}/{len(groups)} pairs', flush=True)
    out = [v for v in out if len(v)]
    V = pd.concat(out) if out else R.iloc[:0]
    if len(V) == 0: return V
    for c in ('sig_drop1', 'sig_rise2', 'flux_ratio'):
        if c not in V: V[c] = np.nan
    V['passed'] = (V.sig_drop1 > 5) & (V.sig_rise2 > 5) & (V.flux_ratio > 0.4) & (V.flux_ratio < 2.5)
    return V


def full(plan, filt, limit=None):
    R = run(plan, filt, limit)
    print('vetting', len(R), flush=True)
    V = vet(R)
    V = score(V, plan) if len(V) else V
    V.to_csv(f'/home/jovyan/work/roman_gc/tracklets_plan{plan}_{filt}_vetted.csv', index=False)
    P = V[V.passed] if len(V) else V
    print(f'plan {plan} {filt}: {len(R)} raw, {len(V)} after vetoes, {len(P)} passed forced photometry; '
          f'known {(P.known != "").sum() if len(P) else 0}, unknown {(P.known == "").sum() if len(P) else 0}', flush=True)
    return V


def third(V, plan, filt, dtmax_h=0.25):
    """Forced photometry at the predicted position in every other same-filter exposure within dtmax_h.
    Reference: the same sky spot in exposure A (object was elsewhere then). sig3 = (fC - fA) / err."""
    a, polys = ka.load_footprints(plan); paths = [Path(p) for p in polys]
    s = a[a.optical_element == filt]
    rows = []
    for ix, r in V.iterrows():
        vra = (r.ra2 - r.ra1) / ((r.t2 - r.t1) * 1440); vdec = (r.dec2 - r.dec1) / ((r.t2 - r.t1) * 1440)
        for i in s.index:
            fs = a.fileSetName[i]
            if fs in (r.f1, r.f2) or abs(a.t[i] - r.t1) * 24 > dtmax_h: continue
            dtm = (a.t[i] - r.t1) * 1440
            pra, pdec = r.ra1 + vra * dtm, r.dec1 + vdec * dtm
            if not paths[i].contains_point((pra, pdec)): continue
            C, A = calimg(fs), calimg(r.f1)
            if C is None or A is None: continue
            fc, ec = _phot(C, pra, pdec); fa, ea = _phot(A, pra, pdec)
            rows.append(dict(idx=ix, f3=fs, dt3_min=dtm, f3flux=fc, ref=fa, sig3=(fc - fa) / np.hypot(ec, ea),
                             ratio3=fc / ((r.fA1 - r.fB1 + r.fB2 - r.fA2) / 2) if np.isfinite(fc) else np.nan))
    return pd.DataFrame(rows)


def streak_veto(R, half_len=25.0, width=0.6, pa_tol=10.0, nmin=3):
    """Flag tracklets lying on a long straight feature (scattered-light streak, distant-star spike,
    satellite trail): at least nmin other sources in exposure A within half_len arcsec along the line
    of motion (within `width` of it) and elongated along the same direction."""
    R = R.copy(); R['streak'] = False; R['streak_n'] = 0
    for f, g in R.groupby('f1'):
        A = cat(f)
        for ix, r in g.iterrows():
            x, y = tan(A.ra.values, A.dec.values, r.ra1, r.dec1)
            th = np.radians(r.pa)
            along = x * np.sin(th) + y * np.cos(th); across = x * np.cos(th) - y * np.sin(th)
            m = (np.abs(along) < half_len) & (np.abs(along) > 1.0) & (np.abs(across) < width) \
                & (padiff(A.orientation_sky.values, r.pa % 180) < pa_tol) & (A.ellipticity.values > 0.3)
            R.at[ix, 'streak_n'] = int(m.sum()); R.at[ix, 'streak'] = m.sum() >= nmin
    return R


def line_through(dm, ra, de, rmin=1.0, rmax=8.0, ps=0.11, step=2.0):
    """Strongest straight bright line through a point, at any angle. Returns (fraction, angle_deg):
    the max over angle of the fraction of 0.5-arcsec bins, on both sides of the point, whose median
    along a 3-px-wide line exceeds the local background + 1 MAD. Streaks and spikes give ~1;
    crowded-field real movers give 0.1-0.6 (plan 3/4 tests, 2026-12-10)."""
    from scipy.ndimage import map_coordinates
    x0, y0 = [float(v) for v in dm.meta.wcs.invert(ra, de)]
    img = np.asarray(dm.data, float); H = int(rmax / ps) + 3
    yi, xi = int(round(y0)), int(round(x0)); cut = img[max(yi - H, 0):yi + H, max(xi - H, 0):xi + H]
    if cut.size == 0 or not np.isfinite(cut).any(): return np.nan, np.nan
    bk = np.nanmedian(cut); thr = bk + 1.4826 * np.nanmedian(np.abs(cut - bk))
    s = np.concatenate([-np.arange(rmin / ps, rmax / ps, 0.5)[::-1], np.arange(rmin / ps, rmax / ps, 0.5)])
    b = np.floor(s * ps / 0.5).astype(int)
    best = (-1, np.nan)
    for th in np.radians(np.arange(0, 180, step)):
        u = np.array([np.cos(th), np.sin(th)]); p = np.array([-u[1], u[0]])
        v = np.nanmean([map_coordinates(img, [y0 + s * u[1] + o * p[1], x0 + s * u[0] + o * p[0]], order=1, cval=np.nan)
                        for o in (-1, 0, 1)], axis=0)
        med = pd.Series(v).groupby(b).median()
        f = np.nanmean(med.values > thr) if med.notna().sum() >= 10 else np.nan
        if f > best[0]: best = (f, np.degrees(th))
    return best


def line_veto(R, fmin=0.65, dth=15.0):
    """Flag tracklets whose two detections both sit on a straight bright line at the same angle.
    Catches long streaks that shift sideways between dithers (their angle differs from the fake
    motion direction, so streak_veto and spike_veto miss them; plan 4, 2026-12-10)."""
    R = R.copy(); res = []
    for ix, r in R.iterrows():
        fA, tA = line_through(calimg(r.f1), r.ra1, r.dec1); fB, tB = line_through(calimg(r.f2), r.ra2, r.dec2)
        res.append((fA, tA, fB, tB))
    a = np.array(res, float)
    R['line_fA'], R['line_thA'], R['line_fB'], R['line_thB'] = a.T
    R['line'] = (np.fmin(R.line_fA, R.line_fB) >= fmin) & (padiff(R.line_thA.values, R.line_thB.values) <= dth)
    return R


def _by_image(tasks, worker, threads=4, label=''):
    """tasks: DataFrame with column fs plus whatever worker needs. worker(fs, rows) -> list of dicts.
    Each image is downloaded once; images are processed in parallel."""
    from concurrent.futures import ThreadPoolExecutor
    groups = list(tasks.groupby('fs'))
    out = []
    with ThreadPoolExecutor(threads) as ex:
        for n, res in enumerate(ex.map(lambda g: worker(*g), groups)):
            out += res
            if n % 100 == 0: print(f'  {label} {n}/{len(groups)} images', flush=True)
    return pd.DataFrame(out)


def _phot_worker(fs, rows):
    try:
        dm = calimg(fs, cache={})
    except Exception as e:
        print('  phot image failed', fs, type(e).__name__, flush=True); dm = None
    res = []
    for r in rows.itertuples():
        f, e = _phot(dm, r.ra, r.dec) if dm is not None else (np.nan, np.nan)
        res.append(dict(key=r.key, flux=f, err=e))
    return res


def third_fast(V, plan, filt, dtmax_h=0.25):
    """Same result as third(), but grouped by image: forced photometry at the predicted position in
    each other same-filter exposure (C) and at the same spot in exposure A (reference)."""
    a, polys = ka.load_footprints(plan); paths = [Path(p) for p in polys]
    s = a[a.optical_element == filt]
    T = []
    for ix, r in V.iterrows():
        vra = (r.ra2 - r.ra1) / ((r.t2 - r.t1) * 1440); vdec = (r.dec2 - r.dec1) / ((r.t2 - r.t1) * 1440)
        for i in s.index:
            fs = a.fileSetName[i]
            if fs in (r.f1, r.f2) or abs(a.t[i] - r.t1) * 24 > dtmax_h: continue
            dtm = (a.t[i] - r.t1) * 1440; pra, pdec = r.ra1 + vra * dtm, r.dec1 + vdec * dtm
            if paths[i].contains_point((pra, pdec)):
                T.append(dict(idx=ix, f3=fs, f1=r.f1, dt3_min=dtm, ra=pra, dec=pdec))
    T = pd.DataFrame(T)
    if len(T) == 0: return T
    T['key'] = range(len(T))
    C = _by_image(T.assign(fs=T.f3), _phot_worker, label='third C').set_index('key')
    A = _by_image(T.assign(fs=T.f1), _phot_worker, label='third ref').set_index('key')
    T['f3flux'] = C.flux.reindex(T.key).values; T['ref'] = A.flux.reindex(T.key).values
    T['sig3'] = (T.f3flux - T.ref) / np.hypot(C.err.reindex(T.key).values, A.err.reindex(T.key).values)
    return T
