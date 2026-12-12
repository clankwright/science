"""Stop the Roman Research Nexus user server (stops billing). Usage: nexus_stop.py --profile /tmp/invisible_profile_X"""
import argparse, os, re, sys, time
import requests
sys.path.insert(0, os.path.dirname(__file__))
import nexus_run as n

HUB = f'https://{n.HOST}/hub'
ap = argparse.ArgumentParser(); ap.add_argument('--profile', required=True); a = ap.parse_args()
s = requests.Session(); s.cookies.update(n.cookies(a.profile))
r = s.get(f'{HUB}/home', timeout=60)
m = re.search(r'xsrf_token:\s*"([^"]+)"', r.text)
if not m: sys.exit(f'no xsrf token on hub home (HTTP {r.status_code}); log in again in the browser')
h = {'X-XSRFToken': m.group(1), 'Referer': f'{HUB}/home'}
r = s.delete(f'{HUB}/api/users/{n.USER}/server', headers=h, params={'_xsrf': m.group(1)}, timeout=120)
print('stop request', r.status_code)
for _ in range(25):
    u = s.get(f'{HUB}/api/user', headers=h, timeout=60)
    if u.ok and not u.json().get('servers'): print('server stopped'); break
    time.sleep(6)
else: sys.exit('server still listed as running')
