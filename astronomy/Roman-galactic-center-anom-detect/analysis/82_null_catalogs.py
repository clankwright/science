"""Slim catalogs for the false-positive test (83), straight from public S3 with only the needed columns downloaded.
Field sample: Oct 19-20 pointings in a fixed random order (seed 1), F213 and F184, with every Oct 7 catalog that overlaps them.
Usage: python analysis/82_null_catalogs.py N_POINTINGS   [-1 = last pointing first]   (finished files are kept)
"""
import io, os, sys, time, threading, numpy as np, pandas as pd, requests, pyarrow.parquet as pq
from concurrent.futures import ThreadPoolExecutor
from rpaths import load
A = load('54_aper_lightcurves.py'); CA = [c for c in A.CA if c != 'psf_flux_err']
U = 'https://stpubdata.s3.amazonaws.com/roman/public/1054/L4/'; TL = threading.local()
def rng(u, a, b):
    if not hasattr(TL, 's'): TL.s = requests.Session()
    for k in range(8):
        try:
            r = TL.s.get(u, headers={'Range': f'bytes={a}-{b}'}, timeout=(10, 30)); r.raise_for_status()
            if len(r.content) == b - a + 1: return r.content
        except Exception: time.sleep(1 + k)
    raise IOError(u)
class Sparse(io.RawIOBase):          # read-only file made of the downloaded ranges
    def __init__(s, n, u): s.n, s.u, s.p, s.r = n, u, 0, []
    def readable(s): return True
    def seekable(s): return True
    def tell(s): return s.p
    def seek(s, o, w=0): s.p = o + (0 if w == 0 else s.p if w == 1 else s.n); return s.p
    def read(s, k=-1):
        k = s.n - s.p if k is None or k < 0 else k
        for a, d in s.r:
            if a <= s.p and s.p + k <= a + len(d): o = d[s.p - a:s.p - a + k]; s.p += k; return o
        o = rng(s.u, s.p, s.p + k - 1); s.r.append((s.p, o)); s.p += k; return o
def slim(fs):
    p = f'{A.SL}/{fs}.parquet'
    if os.path.exists(p): return 0
    u = U + fs + '_cat.parquet'
    try:
        h = requests.head(u, timeout=20)
        if h.status_code == 404: print('missing', fs, flush=True); return 0
        n = int(h.headers['Content-Length']); F = Sparse(n, u); F.r.append((n - 400_000, rng(u, n - 400_000, n - 1)))
        T = pq.ParquetFile(F).read(columns=CA).to_pandas()
        T = T[(T.psf_flux > 0) & (T.aper02_flux > 0) & np.isfinite(T.aper02_flux_err)]
        pd.DataFrame({'ra': T.ra.values, 'dec': T.dec.values, 'm': (A.ZP - 2.5 * np.log10(T.psf_flux.values)).astype('f4'), 'e': (1.0857 * T.aper02_flux_err.values / T.aper02_flux.values).astype('f4'),
                      'fl': T.psf_flags.values.astype('i4'), 'a': T.aper02_flux.values.astype('f4')}).to_parquet(p + '.tmp', index=False); os.replace(p + '.tmp', p); return sum(len(d) for _, d in F.r)
    except Exception as e: print('FAIL', fs, type(e).__name__, str(e)[:100], flush=True); return 0
def sample(n):
    """Oct 19 anchors (index, filter) of the first n sky pointings in random order, and the Oct 7 catalogs that overlap them"""
    a5, P5, PA5 = A.fp(5); a3, P3, PA3 = A.fp(3)
    c = np.array([[p[:, 0].mean(), p[:, 1].mean()] for p in P5]); a5 = a5.assign(exp=a5.fileSetName.str.rsplit('_', n=2).str[0], ra0=c[:, 0], dec0=c[:, 1])
    k13 = a5[(a5.optical_element == 'F213')].groupby('exp')[['ra0', 'dec0']].mean(); k18 = a5[(a5.optical_element == 'F184')].groupby('exp')[['ra0', 'dec0']].mean()
    order = np.random.default_rng(1).permutation(len(k13))[:n]; out = []
    for i in order:
        d = np.hypot(k18.ra0 - k13.ra0.iloc[i], k18.dec0 - k13.dec0.iloc[i]); assert d.min() < 0.01, d.min()
        i13 = list(a5.index[a5.exp == k13.index[i]]); i18 = list(a5.index[a5.exp == d.idxmin()]); need = []
        for f, ii in (('F213', i13), ('F184', i18)):
            J = a3.index[a3.optical_element == f]
            for q in ii: need.append(a5.fileSetName[q]); need += [a3.fileSetName[j] for j in J if PA3[j].intersects_path(PA5[q])]
        out.append(dict(pointing=k13.index[i], F213=i13, F184=i18, need=list(dict.fromkeys(need))))
    return out
if __name__ == '__main__':
    t0 = time.time(); tot = 0; seen = set()
    for k, s in list(enumerate(sample(int(sys.argv[1]))))[::int(sys.argv[2]) if len(sys.argv) > 2 else 1]:
        q = [f for f in s['need'] if f not in seen]; seen |= set(q)
        with ThreadPoolExecutor(16) as ex: tot += sum(ex.map(slim, q))
        print(time.strftime('%H:%M:%S'), k + 1, s['pointing'], len(q), 'catalogs', round(tot / 1e6), 'MB', round(time.time() - t0), 's', flush=True)
