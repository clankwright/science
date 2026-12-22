# Batch image-level forced photometry for the relaxed achromatic pool (analysis/58-60) on the Nexus.
# Every plan 1-5 cal image covering a target is read once; forced r = 2 px apertures (sky 6-10 px, DQ
# DO_NOT_USE masked) at each target, at 4 offset positions (+-2 px in x and y) and at a fixed set of
# comparison stars (isolated, unflagged plan 3 F213 catalog stars of similar brightness within 40").
# Output: vet61/<fileSetName>.parquet (pid, flux) per exposure; vet61/positions.parquet; vet61/exposures.csv.
# Restartable: exposures already written are skipped. Analysis: analysis/62_batch_eval.py.
import os, io, sys, time, glob
import numpy as np, pandas as pd
from scipy.spatial import cKDTree
from concurrent.futures import ThreadPoolExecutor
import rpaths; exec(open(rpaths.src('19_lightcurves.py')).read().split("\nif __name__ ==")[0])
from matplotlib.path import Path as _P
from astropy.time import Time
import roman_datamodels as rdm

V = f'{W}/vet61'; os.makedirs(V, exist_ok=True)
T = pd.read_csv(f'{W}/lc/vet_targets.csv')
R_AP, R_IN, R_OUT, H = 2.0, 6.0, 10.0, 11
OFF = 2.0            # px offsets for the centering test
NCOMP, COMP_R, COMP_DM = 40, 40.0, 1.5

def log(*a): print(time.strftime('%H:%M:%S'), *a, flush=True)

# ---- exposures: plans 3-5 from the footprint table, plans 1-2 from the observation lists ----
def exposures():
    p = f'{V}/exposures.csv'
    if os.path.exists(p): return pd.read_csv(p)
    rows = []
    for pl in (3, 4, 5):
        a, P, PA = fp(pl)
        for j in range(len(a)):
            rows.append(dict(plan=pl, fs=a.fileSetName[j], filt=a.optical_element[j], t=a.t[j], poly=' '.join(map(str, np.asarray(P[j]).ravel()))))
    for pl in (1, 2):
        f = f'{W}/obs_1054_plan{pl}_all.csv'
        if not os.path.exists(f): log('no', f); continue
        a = pd.read_csv(f)
        if 'ma_table_name' in a and pl == 2: a = a[a.ma_table_name == 'IM_66_6_V2']
        a = a.reset_index(drop=True)
        t = Time(list(a.exposure_start_time.str[:23])).mjd + a.exposure_time / 2 / 86400
        for j in range(len(a)):
            q = np.array(a.s_region[j].split()[2:], float)
            rows.append(dict(plan=pl, fs=a.fileSetName[j], filt=a.optical_element[j], t=t[j], poly=' '.join(map(str, q))))
    E = pd.DataFrame(rows); E.to_csv(p, index=False); return E

# ---- comparison stars from plan 3 F213 catalogs ----
def positions(E):
    p = f'{V}/positions.parquet'
    if os.path.exists(p): return pd.read_parquet(p)
    E3 = E[(E.plan == 3) & (E.filt == 'F213')].reset_index(drop=True)
    paths = [_P(np.array(s.split(), float).reshape(-1, 2)) for s in E3.poly]
    ref = np.full(len(T), -1)
    for j, pa in enumerate(paths):
        k = (ref < 0) & full_inside(pa, T.ra.values, T.dec.values, COMP_R + 5)
        ref[k] = j
    for j, pa in enumerate(paths):      # fall back to partial coverage
        k = (ref < 0) & full_inside(pa, T.ra.values, T.dec.values, 3.0)
        ref[k] = j
    log('targets with a plan 3 F213 reference:', (ref >= 0).sum(), 'of', len(T))
    with ThreadPoolExecutor(16) as ex: list(ex.map(slim, E3.fs[np.unique(ref[ref >= 0])]))      # only catalogs used as a reference
    rows = []; cid = {}
    for j in np.unique(ref[ref >= 0]):
        B = load(E3.fs[j])
        if B is None: continue
        bx, by = tan(B.ra.values, B.dec.values, B.ra.values.mean(), B.dec.values.mean())
        tr = cKDTree(np.c_[bx, by])
        good = (B.fl.values == 0) & (B.e.values < 0.03)
        # isolation: nothing within 0.6", nothing brighter than m+1 within 1.2"
        D = tr.sparse_distance_matrix(tr, 1.2, output_type='coo_matrix')
        i_, j_, d_ = D.row, D.col, D.data; k_ = i_ != j_
        i_, j_, d_ = i_[k_], j_[k_], d_[k_]
        badn = (d_ <= 0.6) | (B.m.values[j_] < B.m.values[i_] + 1)
        iso = np.ones(len(B), bool); iso[i_[badn]] = False
        good &= iso
        gi = np.where(good)[0]; gt = cKDTree(np.c_[bx[gi], by[gi]])
        for ti in np.where(ref == j)[0]:
            tx, ty = tan(T.ra.values[ti], T.dec.values[ti], B.ra.values.mean(), B.dec.values.mean())
            d, i0 = tr.query([tx, ty]); m0 = B.m.values[i0] if d < 0.3 else (T.m213.values[ti] if np.isfinite(T.m213.values[ti]) else 17.0)
            cand = gi[gt.query_ball_point([tx, ty], COMP_R)]
            r = np.hypot(bx[cand] - tx, by[cand] - ty)
            cand = cand[(r > 2.0) & (np.abs(B.m.values[cand] - m0) < COMP_DM)]
            cand = cand[np.argsort(np.hypot(bx[cand] - tx, by[cand] - ty))][:NCOMP]
            for c in cand:
                key = (round(B.ra.values[c], 6), round(B.dec.values[c], 6))
                if key not in cid: cid[key] = len(cid)
                rows.append(dict(tid=ti, cid=cid[key]))
    TC = pd.DataFrame(rows); TC.to_parquet(f'{V}/target_comps.parquet')
    comps = pd.DataFrame([(v, k[0], k[1]) for k, v in cid.items()], columns=['cid', 'ra', 'dec'])
    # position table: pid, kind (t0, tE, tW, tN, tS, c), id
    P = [pd.DataFrame(dict(kind='c', id=comps.cid, ra=comps.ra, dec=comps.dec))]
    for k in ['t0', 'tE', 'tW', 'tN', 'tS']:
        P.append(pd.DataFrame(dict(kind=k, id=T.tid, ra=T.ra, dec=T.dec)))
    P = pd.concat(P, ignore_index=True); P['pid'] = np.arange(len(P))
    P.to_parquet(p); log('positions', len(P), 'comparisons', len(comps)); return P

# ---- vectorized aperture photometry ----
yy, xx = np.mgrid[-H:H + 1, -H:H + 1]
SUB = (np.arange(5) - 2) / 5.0
ONLY_PLAN = int(os.environ.get('ONLY_PLAN', '0'))
MASK_AP = os.environ.get('MASK_AP', '1') == '1'   # MASK_AP=0: flagged pixels kept in the aperture (plan 5 rerun)

def phot(d, dq, x, y):
    out = np.full(len(x), np.nan); nfl = np.full(len(x), -1)
    ok = np.isfinite(x) & np.isfinite(y)
    ix = np.where(ok, np.round(x), -999).astype(int); iy = np.where(ok, np.round(y), -999).astype(int)
    ok &= (ix - H >= 0) & (iy - H >= 0) & (ix + H < d.shape[1]) & (iy + H < d.shape[0])
    for s in np.array_split(np.where(ok)[0], max(1, ok.sum() // 4000)):
        if not len(s): continue
        R = iy[s, None, None] + yy; C = ix[s, None, None] + xx
        c = d[R, C].astype(float); fl = (dq[R, C] & 1) > 0
        cs = c.copy(); cs[fl] = np.nan
        if MASK_AP: c = cs
        dx = xx + (ix[s] - x[s])[:, None, None]; dy = yy + (iy[s] - y[s])[:, None, None]
        r = np.hypot(dx, dy)
        ann = (r >= R_IN) & (r <= R_OUT)
        sky = np.nanmedian(np.where(ann, cs, np.nan), axis=(1, 2))
        nsky = (ann & np.isfinite(cs)).sum((1, 2))
        w = np.zeros_like(c)
        for a in SUB:
            for b in SUB:
                w += np.hypot(dx + a, dy + b) <= R_AP
        w /= 25.0
        inap = w > 0
        bad = (inap & ~np.isfinite(c)).any((1, 2)) | (nsky < 20)
        f = np.nansum(np.where(inap, (c - sky[:, None, None]) * w, 0), axis=(1, 2))
        f[bad] = np.nan; out[s] = f; nfl[s] = (inap & fl).sum((1, 2))
    return out, nfl

def measure(args):
    fs, pid, ra, dec, kind = args
    o = f'{V}/{fs}.parquet'
    if os.path.exists(o): return 0
    for k in range(3):
        try:
            with rdm.open(io.BytesIO(_fs().cat(f'stpubdata/roman/public/1054/L2/{fs}_cal.asdf'))) as dm:
                x, y = dm.meta.wcs.invert(ra, dec)
                x = np.atleast_1d(np.asarray(x, float)); y = np.atleast_1d(np.asarray(y, float))
                x = x + np.where(kind == 'tE', OFF, 0) - np.where(kind == 'tW', OFF, 0)
                y = y + np.where(kind == 'tN', OFF, 0) - np.where(kind == 'tS', OFF, 0)
                f, nfl = phot(np.asarray(dm.data), np.asarray(dm.dq), x, y)
            pd.DataFrame(dict(pid=pid.astype('i4'), flux=f.astype('f4'), x=x.astype('f4'), y=y.astype('f4'), nfl=nfl.astype('i2'))).to_parquet(o + '.tmp'); os.replace(o + '.tmp', o)
            return 1
        except FileNotFoundError:
            pd.DataFrame(dict(pid=[], flux=[])).to_parquet(o); return 0
        except Exception as e:
            log('retry', fs, type(e).__name__, str(e)[:80]); time.sleep(5 * (k + 1))
    return 0

if __name__ == '__main__':
    E = exposures(); log('exposures', len(E), E.plan.value_counts().to_dict())
    P = positions(E)
    jobs = []
    for e in E.itertuples():
        if e.plan in (1, 2) and e.filt != 'F213': continue   # only F213 is compared with plan 3
        if ONLY_PLAN and e.plan != ONLY_PLAN: continue
        q = np.array(e.poly.split(), float).reshape(-1, 2); pa = _P(q)
        bb = np.where((P.ra.values > q[:, 0].min()) & (P.ra.values < q[:, 0].max()) & (P.dec.values > q[:, 1].min()) & (P.dec.values < q[:, 1].max()))[0]
        k = np.zeros(len(P), bool)
        if len(bb): k[bb] = full_inside(pa, P.ra.values[bb], P.dec.values[bb], 2.0)
        kt = k & (P.kind.values == 't0')
        if not kt.any(): continue
        # comparisons only if their target is covered: keep all covered comps (cheap)
        jobs.append((e.fs, P.pid.values[k], P.ra.values[k], P.dec.values[k], P.kind.values[k]))
    log('exposures with targets', len(jobs))
    done = 0; t0 = time.time()
    with ThreadPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 8) as ex:
        for n, r in enumerate(ex.map(measure, jobs)):
            done += r
            if n % 100 == 0: log(f'{n}/{len(jobs)} measured {done}, {time.time() - t0:.0f}s')
    log('finished', done)
