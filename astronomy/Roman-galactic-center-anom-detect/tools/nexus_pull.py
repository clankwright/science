"""Copy result files from the Nexus to the local machine by running a small tar+base64 job in a kernel.
Usage: nexus_pull.py --profile P --kernel K --dest DIR [--every MIN] [--until NAME] remote_dir pattern [...]"""
import argparse, base64, io, os, re, subprocess, sys, tarfile, time

ap = argparse.ArgumentParser()
ap.add_argument('remote_dir'); ap.add_argument('patterns', nargs='+')
ap.add_argument('--profile', required=True); ap.add_argument('--kernel', required=True)
ap.add_argument('--dest', required=True); ap.add_argument('--every', type=float, default=0)
ap.add_argument('--until', help='stop once a pulled file with this name exists')
a = ap.parse_args()
os.makedirs(a.dest, exist_ok=True)
here = os.path.dirname(os.path.abspath(__file__))
code = f'''
import glob, io, os, tarfile, base64
os.chdir({a.remote_dir!r}); b = io.BytesIO()
with tarfile.open(fileobj=b, mode='w:gz') as t:
    for p in {a.patterns!r}:
        for f in sorted(glob.glob(p)):
            if os.path.getsize(f) < 200e6: t.add(f)
import time
enc = base64.b64encode(b.getvalue()).decode()
print('B64START', end='', flush=True)
for i in range(0, len(enc), 400000):   # stay under the server's ~1 MB/s output rate limit
    print(enc[i:i + 400000], end='', flush=True); time.sleep(0.6)
print('B64END', flush=True)
'''
while True:
    try:
        out = subprocess.run([sys.executable, os.path.join(here, 'nexus_run.py'), '--profile', a.profile, '--kernel', a.kernel,
                              '--timeout', '1800'], input=code, capture_output=True, text=True, timeout=1900).stdout
        m = re.search(r'B64START(.*)B64END', out, re.S)
        if not m: raise RuntimeError(out[-200:])
        with tarfile.open(fileobj=io.BytesIO(base64.b64decode(m.group(1))), mode='r:gz') as t:
            names = t.getnames(); t.extractall(a.dest, filter='data')
        print(time.strftime('%H:%M'), f'pulled {len(names)} files', flush=True)
    except Exception as ex:
        print(time.strftime('%H:%M'), 'pull failed:', type(ex).__name__, str(ex)[:150], flush=True)
    if not a.every or (a.until and os.path.exists(os.path.join(a.dest, a.until))): break
    time.sleep(a.every * 60)
