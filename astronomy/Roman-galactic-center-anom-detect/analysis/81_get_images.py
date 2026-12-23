"""First ~78 MB of Roman L2 images (all that data and flags need), in resumable pieces from public S3.
Usage: python analysis/81_get_images.py [JOBS.csv with columns p, tid, fs] [OUTPUT FOLDER]"""
import os,struct,sys,time,requests,pandas as pd
from concurrent.futures import ThreadPoolExecutor
J=pd.read_csv(sys.argv[1] if len(sys.argv)>1 else 'out/checks/jobs.csv'); J=J.sort_values(['p','tid']).drop_duplicates('fs')
S=requests.Session(); S.mount('https://',requests.adapters.HTTPAdapter(pool_maxsize=16)); D=sys.argv[2] if len(sys.argv)>2 else 'out/checks/img'; os.makedirs(D,exist_ok=True); U='https://stpubdata.s3.amazonaws.com/roman/public/1054/L2/'
def rng(u,a,b):
    for k in range(8):
        try:
            r=S.get(u,headers={'Range':f'bytes={a}-{b}'},timeout=(10,25)); r.raise_for_status()
            if len(r.content)==b-a+1: return r.content
        except Exception: time.sleep(1+k)
    raise IOError(u)
def get(fs):
    o=f'{D}/{fs}_cal.asdf'; u=U+fs+'_cal.asdf'
    if os.path.exists(o): return
    try:
        n=int(S.head(u,timeout=20).headers['Content-Length'])
        with open(o+'.tmp','wb') as f:
            f.truncate(n); N=78_000_000
            for a in range(0,N,6_000_000): f.seek(a); f.write(rng(u,a,min(a+6_000_000,N)-1))
            f.flush()
            h=open(o+'.tmp','rb').read(200_000+0); pos=h.find(b'\xd3BLK'); g=open(o+'.tmp','rb')
            while pos<n:      # headers of the later blocks, so the file index is complete
                g.seek(pos); b=g.read(54) if pos+54<N else rng(u,pos,min(pos+53,n-1))
                if b[:4]!=b'\xd3BLK': f.seek(pos); f.write(rng(u,pos,n-1)) if n-pos<2_000_000 else None; break
                if pos+54>=N: f.seek(pos); f.write(b)
                pos+=6+struct.unpack('>H',b[4:6])[0]+struct.unpack('>I4sQ',b[6:22])[2]
        os.replace(o+'.tmp',o); print(time.strftime('%H:%M:%S'),fs,flush=True)
    except Exception as e: print('FAIL',fs,type(e).__name__,e,flush=True)
with ThreadPoolExecutor(12) as ex: list(ex.map(get,J.fs))
print('done',len(J))
