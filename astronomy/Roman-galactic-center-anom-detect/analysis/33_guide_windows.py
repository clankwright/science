"""Guide-window light curves (local, no Nexus).

Each Roman WFI exposure has, per detector, a guide window file (*_gw.asdf, about 1 MB, MAST only):
a 16x16 px patch around the guide star read about every 0.19 s. Per frame, flux = sum over the
patch of (signal - pedestal) resultants minus a background from the patch border, divided by the
signal-pedestal time difference. Also the flux-weighted centroid (pointing jitter) and the
brightest single-pixel residual off the star (cosmic-ray hits).

Usage:
  python analysis/33_guide_windows.py list      # gw product names for programs 1054, 1083 -> out/gw/gw_files.csv
  python analysis/33_guide_windows.py fetch     # download to out/gw/raw (skips existing)
  python analysis/33_guide_windows.py lc        # per-frame tables -> out/gw/lc.parquet, per-file summary -> out/gw/summary.csv
"""
import sys, os, glob, subprocess
import numpy as np, pandas as pd

OUT = 'out/gw'; RAW = f'{OUT}/raw'
URL = 'https://mast.stsci.edu/search/roman/api/v0.1/retrieve_product?product_name='


def list_files():
    from astroquery.mast import MastMissions
    from astropy.table import Table
    m = MastMissions(mission='roman')
    E = pd.read_csv(f'{OUT}/exposures.csv')
    E = E[E.exposure_type == 'WFI_IMAGE']
    names = set()
    sets = sorted(E.fileSetName.unique())
    for i in range(0, len(sets), 200):
        T = Table.from_pandas(E[E.fileSetName.isin(sets[i:i + 200])].drop_duplicates('fileSetName'))
        p = m.get_product_list(T)
        names |= {f for f in p['filename'] if str(f).endswith('_gw.asdf')}
        print(i, len(names), flush=True)
    pd.DataFrame({'filename': sorted(names)}).to_csv(f'{OUT}/gw_files.csv', index=False)


def fetch():
    os.makedirs(RAW, exist_ok=True)
    F = pd.read_csv(f'{OUT}/gw_files.csv').filename
    todo = [f for f in F if not os.path.exists(f'{RAW}/{f}')]
    print(len(F), 'files,', len(todo), 'to fetch', flush=True)
    for k in range(0, len(todo), 8):
        procs = [subprocess.Popen(['curl', '-s', '-f', '-L', '--retry', '3', '-o', f'{RAW}/{f}.part', URL + f]) for f in todo[k:k + 8]]
        for f, p in zip(todo[k:k + 8], procs):
            if p.wait() == 0: os.replace(f'{RAW}/{f}.part', f'{RAW}/{f}')
        if k % 400 == 0: print(k, flush=True)


def one(path):
    import asdf
    with asdf.open(path, lazy_load=False, memmap=False) as a:
        me = a.tree['roman']['meta']; t = a.tree['roman']['track_data']
        S = np.asarray(t['signal_resultants'], float); P = np.asarray(t['pedestal_resultants'], float)
        ts = np.array([x.mjd for x in t['signal_times']]); tp = np.array([x.mjd for x in t['pedestal_times']])
        reset = np.asarray(t['reset_read_flag'], bool) | np.asarray(t['reset_impacted_pairs'], bool)
        gs = me['guide_star']
        info = dict(file=os.path.basename(path), detector=me['instrument']['detector'], filt=me['optical_element'],
                    gs_id=gs['gsc_id'], pseudo=gs['pseudo_star_flag'], gs_ra=gs['predicted_ra'], gs_dec=gs['predicted_dec'],
                    modes=','.join(me['fgs_modes_used']), t0=str(me['t_start']))
    D = S - P
    dt = (ts - tp) * 86400.0
    border = np.r_[D[:, 0, :].reshape(len(D), -1).T, D[:, -1, :].reshape(len(D), -1).T,
                   D[:, 1:-1, 0].reshape(len(D), -1).T, D[:, 1:-1, -1].reshape(len(D), -1).T]
    bg = np.median(border, 0)
    Dn = D - bg[:, None, None]
    flux = Dn.sum((1, 2))
    yy, xx = np.mgrid[:16, :16]
    w = np.clip(Dn, 0, None); ws = w.sum((1, 2))
    with np.errstate(all='ignore'):
        cx = (w * xx).sum((1, 2)) / ws; cy = (w * yy).sum((1, 2)) / ws
    med = np.median(Dn[~reset], 0) if (~reset).any() else np.median(Dn, 0)
    scale = flux / max(med.sum(), 1)
    res = Dn - scale[:, None, None] * med[None]
    far = np.hypot(xx - np.median(cx), yy - np.median(cy)) > 4
    crmax = res[:, far].max(1)
    L = pd.DataFrame(dict(file=info['file'], mjd=ts, dt=dt.astype('f4'), flux=flux.astype('f4'), bg=bg.astype('f4'),
                          cx=cx.astype('f4'), cy=cy.astype('f4'), crmax=crmax.astype('f4'), reset=reset))
    good = ~reset
    f = flux[good] / dt[good]
    mf = np.median(f)
    info.update(n=len(D), nreset=int(reset.sum()), med_rate=float(mf), peak=float(med.max()),
                rms=float(np.std(f) / mf) if mf > 0 else np.nan,
                mad=float(1.4826 * np.median(np.abs(f - mf)) / mf) if mf > 0 else np.nan,
                jit_x=float(np.nanstd(cx[good])), jit_y=float(np.nanstd(cy[good])), n_cr=int((crmax[good] > 200).sum()))
    return info, L


def _safe(p):
    try:
        return one(p)
    except Exception as e:
        return os.path.basename(p) + ' ERR ' + type(e).__name__ + ' ' + str(e)[:80]


def lc():
    from multiprocessing import Pool
    rows, Ls = [], []
    files = sorted(glob.glob(f'{RAW}/*_gw.asdf'))
    with Pool(8) as pool:
        for k, x in enumerate(pool.imap(_safe, files, chunksize=8)):
            if isinstance(x, str): print(x, flush=True)
            else: rows.append(x[0]); Ls.append(x[1])
            if k % 500 == 0: print(k, len(files), flush=True)
    pd.DataFrame(rows).to_csv(f'{OUT}/summary.csv', index=False)
    pd.concat(Ls, ignore_index=True).to_parquet(f'{OUT}/lc.parquet', index=False)


def events(nsig=5.0):
    """Per tracking window: rate = flux/dt, decorrelated against centroid (quadratic) and background;
    events = runs of >= 2 consecutive good frames beyond nsig robust sigma (dips and brightenings)."""
    S = pd.read_csv(f'{OUT}/summary.csv')
    trk = S[(S.pseudo == 'N') & (S.med_rate > 1000)].file
    L = pd.read_parquet(f'{OUT}/lc.parquet')
    L = L[L.file.isin(set(trk))]
    ev, stats = [], []
    for fn, g in L.groupby('file', sort=False):
        g = g[~g.reset].sort_values('mjd')
        if len(g) < 50: continue
        r = (g.flux / g.dt).values.astype(float); m = np.median(r)
        dx, dy = g.cx.values - np.median(g.cx), g.cy.values - np.median(g.cy)
        X = np.c_[np.ones(len(g)), dx, dy, dx * dx, dy * dy, dx * dy, g.bg.values]
        ok = np.isfinite(X).all(1) & np.isfinite(r) & (np.hypot(dx, dy) < 1.5) & (g.crmax.values < 500)
        if ok.sum() < 40: continue
        w = ok.copy()
        for _ in range(3):
            c, *_ = np.linalg.lstsq(X[w], r[w], rcond=None)
            res = (r - X @ c) / m
            s = 1.4826 * np.median(np.abs(res[ok] - np.median(res[ok])))
            w = ok & (np.abs(res) < 4 * s)
        z = res / s
        stats.append(dict(file=fn, n=int(ok.sum()), sig=s, raw_mad=1.4826 * np.median(np.abs(r[ok] / m - 1)),
                          slope_per_min=np.polyfit((g.mjd.values[ok] - g.mjd.values[ok][0]) * 1440, res[ok], 1)[0]))
        for sign in (-1, 1):
            hit = ok & (sign * z > nsig)
            i = 0
            while i < len(hit):
                if hit[i]:
                    j = i
                    while j + 1 < len(hit) and hit[j + 1]: j += 1
                    if j > i:
                        ev.append(dict(file=fn, kind='dip' if sign < 0 else 'bright', i0=i, nfr=j - i + 1,
                                       mjd=g.mjd.values[i], depth=float(np.mean(res[i:j + 1])), zmax=float(np.max(sign * z[i:j + 1])),
                                       dxy=float(np.max(np.hypot(dx[i:j + 1], dy[i:j + 1]))), sig=s))
                    i = j + 1
                else:
                    i += 1
    pd.DataFrame(stats).to_csv(f'{OUT}/window_stats.csv', index=False)
    E = pd.DataFrame(ev); E.to_csv(f'{OUT}/events.csv', index=False)
    print(len(stats), 'tracking windows;', len(E), 'events', E.kind.value_counts().to_dict() if len(E) else '')


if __name__ == '__main__':
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    os.makedirs(OUT, exist_ok=True)
    {'list': list_files, 'fetch': fetch, 'lc': lc, 'events': events}[sys.argv[1]]()
