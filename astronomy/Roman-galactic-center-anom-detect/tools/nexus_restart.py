"""Restart the Roman Research Nexus user server (small) after it stopped or crashed, refresh the
per-server cookie, open a kernel and relink the persistent work folder. Prints the new kernel id.

Usage: nexus_restart.py --profile /tmp/invisible_profile_X
The spawn POST needs the xsrf token embedded in the spawn page (the _xsrf cookie gives 403).
"""
import argparse, json, os, re, sys, time
import requests
sys.path.insert(0, os.path.dirname(__file__))
import nexus_run as n

HUB = f'https://{n.HOST}/hub'


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--profile', required=True)
    ap.add_argument('--size', default='small')
    a = ap.parse_args()
    # drop stale per-server cookies
    if os.path.exists(n.OVERRIDE):
        d = {k: v for k, v in json.load(open(n.OVERRIDE)).items() if not k.startswith('jupyterhub-user')}
        fd = os.open(n.OVERRIDE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, 'w') as f: json.dump(d, f)
    s = requests.Session(); s.cookies.update(n.cookies(a.profile))
    r = s.get(f'{HUB}/api/user', timeout=60)
    if r.status_code == 200 and r.json().get('servers', {}).get('', {}).get('ready'):
        print('server already running', flush=True)
    else:
        r = s.get(f'{HUB}/spawn/{n.USER}', timeout=60)
        m = re.search(r'xsrf_token:\s*"([^"]+)"', r.text)
        if not m: sys.exit(f'no xsrf token on spawn page (HTTP {r.status_code}); log in again in the browser')
        tok = m.group(1)
        data = {'_xsrf': tok, 'profile': n.USER, f'profile-option-{n.USER}--images': 'image1',
                f'profile-option-{n.USER}--servers': a.size}
        r = s.post(f'{HUB}/spawn/{n.USER}?_xsrf={tok}', data=data, headers={'X-XSRFToken': tok}, timeout=120)
        print('spawn', r.status_code, flush=True)
    for i in range(60):
        time.sleep(10)
        try:
            n.refresh_user_cookie(a.profile)
            s2 = requests.Session(); s2.cookies.update(n.cookies(a.profile))
            r = s2.get(f'{n.BASE}/api/kernels', timeout=60, allow_redirects=False)
            if r.status_code == 200: break
        except Exception as e:
            r = None
        print('waiting', i, r.status_code if r is not None else '-', flush=True)
    else:
        sys.exit('server did not come up')
    x = s2.cookies.get('_xsrf')
    r = s2.post(f'{n.BASE}/api/kernels', json={'name': 'romannexus-2026.3'}, headers={'X-XSRFToken': x} if x else {}, timeout=120)
    kid = r.json()['id']
    print('kernel', kid, flush=True)
    # /home/jovyan/work is wiped on restart; the persistent work folder lives on EFS
    import subprocess
    code = ("import os\np='/home/jovyan/work/roman_gc'\nos.makedirs('/home/jovyan/work', exist_ok=True)\n"
            "os.path.lexists(p) or os.symlink('/home/landonmutch/roman_gc', p)\nprint('link', os.path.islink(p))\n")
    subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), 'nexus_run.py'), '--profile', a.profile,
                    '--kernel', kid, '--timeout', '60'], input=code, text=True)
    return kid


if __name__ == '__main__':
    main()
