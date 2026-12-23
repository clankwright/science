"""Run Python code in a Roman Research Nexus kernel from the local machine.

Reuses the login cookies of a Firefox profile that is signed in to the Nexus.
No credentials are stored here; the profile is read at run time.

Usage:
  nexus_run.py --profile /tmp/invisible_profile_X code.py   # run a file
  echo 'print(1)' | nexus_run.py --profile ...               # run stdin
Options: --kernel ID (default: first kernel named --kernel-name), --timeout S
"""
import json
import argparse, json, os, shutil, sqlite3, sys, tempfile, time, uuid

import requests
import websocket

HOST = 'roman.science.stsci.edu'
USER = 'landonmutch'
BASE = f'https://{HOST}/user/{USER}'


def cookies(profile):
    tmp = tempfile.mkdtemp()
    for suf in ('', '-wal'):
        src = os.path.join(profile, 'cookies.sqlite' + suf)
        if os.path.exists(src):
            shutil.copy(src, os.path.join(tmp, 'cookies.sqlite' + suf))
    rows = []
    if os.path.exists(os.path.join(tmp, 'cookies.sqlite')):     # the browser profile may be gone
        c = sqlite3.connect(os.path.join(tmp, 'cookies.sqlite'))
        rows = c.execute("select name, value from moz_cookies where host = ?", (HOST,)).fetchall()
        c.close()
    shutil.rmtree(tmp)
    d = dict(rows)
    # cookies refreshed outside the browser (e.g. after a server restart) override the profile's
    if os.path.exists(OVERRIDE):
        d.update(json.load(open(OVERRIDE)))
    return d


OVERRIDE = os.path.expanduser('~/.cache/nexus_cookies.json')


def refresh_user_cookie(profile):
    """After the user server restarts, its per-server OAuth cookie is new. Run the hub OAuth flow
    with the profile's hub cookies and save the resulting cookies to OVERRIDE (mode 600)."""
    import requests
    s = requests.Session()                 # hub cookies only: an old per-server cookie sends the login into a redirect loop
    for k, v in cookies(profile).items():
        if not k.startswith('jupyterhub-user') and k != '_xsrf': s.cookies.set(k, v, domain=HOST, path='/')
    r = s.get(f'{BASE}/lab', timeout=60, allow_redirects=True)
    new = {c.name: c.value for c in s.cookies if c.name.startswith('jupyterhub-user') or (c.name == '_xsrf' and '/user/' in c.path)}
    os.makedirs(os.path.dirname(OVERRIDE), exist_ok=True)
    old = json.load(open(OVERRIDE)) if os.path.exists(OVERRIDE) else {}
    old.update(new)
    fd = os.open(OVERRIDE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'w') as f: json.dump(old, f)
    return r.status_code, r.url, sorted(new)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('file', nargs='?')
    ap.add_argument('--profile', required=True)
    ap.add_argument('--kernel')
    ap.add_argument('--kernel-name', default='romannexus-2026.3')
    ap.add_argument('--timeout', type=float, default=3600)
    ap.add_argument('--new-kernel', action='store_true', help='start a new kernel and print its id')
    ap.add_argument('--interrupt', action='store_true', help='interrupt the kernel and exit')
    a = ap.parse_args()

    ck = cookies(a.profile)
    s = requests.Session()
    s.cookies.update(ck)
    r = s.get(f'{BASE}/api/kernels', timeout=30)
    if r.status_code != 200 or 'json' not in r.headers.get('content-type', ''):
        sys.exit(f'Nexus API not reachable (HTTP {r.status_code}); server stopped or login expired')
    kernels = r.json()
    def xsrf():
        # the user server sets its own _xsrf cookie on /user/<name>/ when the lab page is loaded
        s.get(f'{BASE}/lab', timeout=30)
        tok = [c.value for c in s.cookies if c.name == '_xsrf' and c.path.startswith('/user/')]
        return {'X-XSRFToken': tok[-1] if tok else ck.get('_xsrf', '')}
    if a.new_kernel:
        k = s.post(f'{BASE}/api/kernels', json={'name': a.kernel_name}, headers=xsrf(), timeout=60)
        print(k.status_code, k.json().get('id')); return
    kid = a.kernel or next((k['id'] for k in kernels if k['name'] == a.kernel_name), None)
    if not kid:
        sys.exit(f'no running kernel named {a.kernel_name}: {[k["name"] for k in kernels]}')

    if a.interrupt:
        k = s.post(f'{BASE}/api/kernels/{kid}/interrupt', headers=xsrf(), timeout=60); print('interrupt', k.status_code); return
    code = open(a.file).read() if a.file else sys.stdin.read()
    hdr = ['Cookie: ' + '; '.join(f'{k}={v}' for k, v in ck.items())]
    ws = websocket.create_connection(f'wss://{HOST}/user/{USER}/api/kernels/{kid}/channels',
                                     header=hdr, timeout=a.timeout)
    mid = uuid.uuid4().hex
    ws.send(json.dumps({'header': {'msg_id': mid, 'username': 'u', 'session': uuid.uuid4().hex,
                                   'msg_type': 'execute_request', 'version': '5.3'},
                        'parent_header': {}, 'metadata': {}, 'channel': 'shell',
                        'content': {'code': code, 'silent': False, 'store_history': True,
                                    'user_expressions': {}, 'allow_stdin': False}}))
    t0, rc = time.time(), 0
    while time.time() - t0 < a.timeout:
        m = json.loads(ws.recv())
        if m.get('parent_header', {}).get('msg_id') != mid:
            continue
        c, t = m['content'], m['msg_type']
        if t == 'stream':
            print(c['text'], end='', flush=True)
        elif t == 'execute_result':
            print(c['data'].get('text/plain', ''), flush=True)
        elif t == 'error':
            print('ERROR', c['ename'], c['evalue'], *c['traceback'][-3:], sep='\n', flush=True)
            rc = 1
        elif t == 'status' and c['execution_state'] == 'idle':
            break
    ws.close()
    sys.exit(rc)


if __name__ == '__main__':
    main()
