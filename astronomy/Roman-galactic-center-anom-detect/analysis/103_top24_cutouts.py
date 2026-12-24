"""Cutouts (401 px) of public Roman L2 images around given stars, downloading only the 4 MiB pieces needed (~10 MB, not 200 MB).
Usage: 103_top24_cutouts.py JOBS.csv (tid,plan,filt,t,fs) TARGETS.csv (n,ra,dec) OUTDIR [WORKERS]   Resumable; one npz per (star, image)."""
import sys, os, io, struct, time, threading, numpy as np, pandas as pd, requests, asdf, lz4.block, roman_datamodels
from concurrent.futures import ThreadPoolExecutor
J = pd.read_csv(sys.argv[1]); T = pd.read_csv(sys.argv[2]).set_index('n'); D = sys.argv[3]; os.makedirs(D, exist_ok=True); H = 200; N = 4088
U = 'https://stpubdata.s3.amazonaws.com/roman/public/1054/L2/'; S = requests.Session(); S.mount('https://', requests.adapters.HTTPAdapter(pool_maxsize=32)); LK = threading.Lock()
def rng(u, a, n):
    for k in range(6):
        try:
            r = S.get(u, headers={'Range': f'bytes={a}-{a + n - 1}'}, timeout=(10, 60)); r.raise_for_status()
            if len(r.content) == n: return r.content
        except requests.RequestException: pass
        time.sleep(1 + 2 * k)
    raise IOError(f'{u} {a} {n}')
def head(b): hs = struct.unpack('>H', b[4:6])[0]; assert b[:4] == b'\xd3BLK'; f, c, al, us, ds = struct.unpack('>I4sQQQ', b[6:38]); return 6 + hs, c, al, us, ds
def pieces(u, p, need, whole=None):
    """decompress the pieces (index in need) of the lz4 block whose first piece starts at p"""
    o = {}; i = 0
    while i <= max(need):
        if i in need: z = rng(u, p, 4_300_000) if whole is None else whole[p:p + 4_300_000]; s = struct.unpack('>I', z[:4])[0]; z = z if len(z) >= s + 4 else rng(u, p, s + 4); o[i] = lz4.block.decompress(z[4:4 + s])
        else: s = struct.unpack('>I', rng(u, p, 4) if whole is None else whole[p:p + 4])[0]
        p += 4 + s; i += 1
    return o
def get(j):
    o = f'{D}/{j.tid}_{j.fs}.npz'
    if os.path.exists(o): return 0
    try:
        u = U + j.fs + '_cal.asdf'; h = rng(u, 0, 400_000); pos = h.find(b'\xd3BLK'); t = h[:pos]
        with LK, asdf.open(io.BytesIO(t), lazy_load=True) as f:
            r = f['roman']; w = r['meta']['wcs']; p = r['meta']['photometry']; zp = -2.5 * np.log10(float(p['conversion_megajanskys']) * float(p['pixel_area']) * 1e6 / 3631)
            a = T.loc[j.tid]; x, y = [float(q) for q in w.invert(a.ra, a.dec, with_bounding_box=False)]
            x0, y0 = int(np.clip(round(x) - H, 0, N - 2 * H - 1)), int(np.clip(round(y) - H, 0, N - 2 * H - 1)); g = np.arange(0, 2 * H + 1, 20.); X, Y = np.meshgrid(g + x0, g + y0); R, C = w(X.ravel(), Y.ravel(), with_bounding_box=False)
            src = [int(t.split(b'\n  ' + k + b': !core')[1].split(b'source: ')[1].split(b'\n')[0]) for k in (b'data', b'dq')]
        B = {}; i = 0
        while i <= src[1]:
            b = h[pos:pos + 54] if pos + 54 <= len(h) else rng(u, pos, 54); B[i] = (pos,) + head(b); pos += B[i][1] + B[i][3]; i += 1
        M = 1 << 22; c = list(range(y0 * N * 4 // M, ((y0 + 2 * H + 1) * N * 4 - 1) // M + 1)); d = pieces(u, B[src[0]][0] + B[src[0]][1], c)
        q0 = B[src[1]]; wh = rng(u, q0[0] + q0[1], q0[4]); q = pieces(u, 0, c, wh); a0 = y0 * N * 4 - c[0] * M; cut = lambda v, ty: np.frombuffer(b''.join(v[k] for k in c)[a0:a0 + (2 * H + 1) * N * 4], ty).reshape(-1, N)[:, x0:x0 + 2 * H + 1]
        im = cut(d, '<f4'); dq = cut(q, '<u4')
        np.savez_compressed(o[:-4] + '.tmp.npz', d=im, dq=dq, ra=np.reshape(R, X.shape), dec=np.reshape(C, X.shape), g=g, x=x - x0, y=y - y0, zp=zp); os.replace(o[:-4] + '.tmp.npz', o); return 1
    except Exception as e: print('FAIL', j.tid, j.fs, type(e).__name__, str(e)[:150], flush=True); return -1
if __name__ == '__main__':
    t0 = time.time(); n = 0
    J = J.sample(frac=1, random_state=1).sort_values("p", kind="stable") if "p" in J else J
    with ThreadPoolExecutor(int(sys.argv[4]) if len(sys.argv) > 4 else 12) as ex:
        for i, r in enumerate(ex.map(get, J.itertuples()), 1):
            if i % 20 == 0: print(i, len(J), round(time.time() - t0), 's', flush=True)
    print('done', sum(os.path.exists(f'{D}/{j.tid}_{j.fs}.npz') for j in J.itertuples()), 'of', len(J), round(time.time() - t0), 's')
