# Handoff (written 2026-12-10, about 00:30 local)

Read this first, then `NOTES.md` (full history and findings). The goal: find new moving objects (asteroids) in Roman program 1054, Galactic Center commissioning data, and link them across nights.

## Rules from Rob

- Terse replies, plain English, spell out acronyms on first use, American spelling.
- Commits: never add AI attribution or session lines. Rob pushes; `gh` cannot push. There are 14+ unpushed commits.
- Never read real `.env` files.

## State right now

- **Plan 3 F062: done.** Results are in `out/nexus_sync/tracklets_plan3_F062_final.csv` and on the Nexus. The candidate list is `plan3_F062_candidates_all.csv`. It was on the Nexus and lost when the server was wiped; regenerate it with the code block in `NOTES.md` ("Plan 3 F062 candidate list") or the logic below.
  - Tier A: 26 unknown objects seen in three exposures.
  - Tier B: 94 objects seen in two exposures.
- **Plan 4 F106: done.**
  - Raw: 89,944. 1,015 passed vetting (138 known).
  - Third-exposure confirmed: 230 (84 known).
  - 224 unknown tracklets survive.
  - Results: `tracklets_plan4_F106_final.csv` on the Nexus, copied to `out/nexus_sync/` by the copy loop.
  - Note: `cr_like` in that file comes from `jumps.cr_rule`, the tuned rule.
- **Plan 4 F129: running** as a detached process on the Nexus (pid in `run_search.pid`). It has 5,795 exposure pairs. Expect about 6 to 7 hours (pairing about 15 min, vetting about 5 h, then the third-exposure and jump checks). It writes `tracklets_plan4_F129_final.csv` plus a `.done` file, then prints `SEARCH DONE` in `run_search.log`.

## Nexus access (no browser needed)

- **Login cookies:** the Firefox profile `/tmp/invisible_profile_812502_2rzb7vax` holds the hub login, plus the override file `~/.cache/nexus_cookies.json` (per-server cookie). If `/tmp` was cleared after a reboot, Rob must log in again in a browser and you need that profile path.
- **Run code:** `.venv/bin/python tools/nexus_run.py --profile <profile> --kernel <id> --timeout N < code.py`
  - Command kernel: `out/k3.txt`.
  - Watcher kernel: `out/k1.txt` (runs a loop printing status every 5 minutes; it keeps the server from idling out).
- **Upload a file:** `KERNEL=<id> tools/nexus_put.sh <profile> <local> <remote>`
- **If the server stopped** (`/user/landonmutch/api/kernels` returns 424): restart with a POST to `/hub/spawn/landonmutch`. Use the `_xsrf` cookie with fields profile=landonmutch, `profile-option-landonmutch--images=image1`, `profile-option-landonmutch--servers=small`. Then call `tools/nexus_run.refresh_user_cookie(profile)`, then `--new-kernel`. The `--new-kernel` output is "201 <id>": take the last field. See `NOTES.md`.
- **Storage:** `/home/jovyan/work` is NOT persistent. The data lives in `/home/landonmutch/roman_gc`. After every server restart, recreate the symlink:
  `os.symlink('/home/landonmutch/roman_gc', '/home/jovyan/work/roman_gc')`
  All code uses the `/home/jovyan/work/roman_gc` path.
- **Resume the search after a crash:** start `run_search.py` detached from the command kernel. The launch block is in `NOTES.md`: `subprocess.Popen([sys.executable,'-u','run_search.py'], stdout=log, start_new_session=True)`, writing the pid to `run_search.pid`. It resumes from checkpoints in `ckpt/` and skips stages that have a `.done` file.
- **Do NOT:**
  - list the whole S3 bucket or glob it with `**`. That likely ran the server out of memory on 2026-12-09 and wiped plan 4 progress.
  - start heavy work in a second kernel while the search runs. The server has 15 GB of memory, and the search uses 5 to 7 GB.
- **Data source:** `tk.fetch()` reads `s3://stpubdata/roman/public/1054/L2|L3/<file>` first (fast), then MAST. L1 `uncal` files only come from MAST.

## Local background processes (may have died when the session closed)

- **Copy loop:** `tools/nexus_pull.py` copies the log and plan 4 results to `out/nexus_sync/` every 15 minutes. Log: `out/pull.log`. Check with `pgrep -af nexus_pull`. Restart command: see the end of `NOTES.md` or the shell history. It needs the `--kernel` from `out/k3.txt`.
- **Watcher:** a `nexus_run.py` process feeding `out/watcher.log`, running in the watcher kernel. If it died, the server may idle out. Restart it with the loop in `NOTES.md`.

## Next steps

1. **Check the run.** Look at `out/watcher.log` or the Nexus `run_search.log`. Wait for `plan4_F129: raw ...` and `SEARCH DONE`.
2. **Build the plan 4 candidate list** the same way as plan 3. The code is in `NOTES.md`; `identify.py` and `jumps.cr_rule` are on the Nexus.
   1. Keep unknown tracklets with sig3 > 5, or with no third exposure and not CR-like.
   2. Apply the streak veto.
   3. Identify against SkyBoT (`idf.identify(S, 4)`).
   4. Run `idf.group` and `idf.verify` on tier A.
3. **Link plan 3 to plan 4.** Use `link.py` (`lk.link(T0, T1, pos_tol_as=30)` with the finer ranging grid: rho geomspace(0.3,5,400), rhodot linspace(-0.03,0.03,181)).
   - Validated: 32 of 46 known asteroids linked correctly, 2 false links.
   - For each link, run `lk.fit_link` (two-night orbit with a main-belt prior; 7-day prediction error median 53", max 222").
4. **Recover linked objects in plan 5** (Oct 19 to 20, single exposures about 2 h apart): search within about 4' of each prediction for non-static sources with consistent motion.
5. **Inspect the best candidates by eye.** Use `cutouts.py` (`grid3`), especially the 4 bright plan 3 tier A objects: #29330, #7783, #20135 and #46353. #43242 and #21251 are known artifacts and are already excluded.
6. **Then:** check the candidates against the Minor Planet Center's list of known objects. Reporting needs one-time approval from the Minor Planet Center's committee that assigns program codes. Positions go in ADES format with Roman's observatory code 289. Ask Rob before submitting anything.
7. **Stop the Nexus server when finished;** it is billed at 0.126 credits per hour.

## Exact commands

From the repo root. Set `P=/tmp/invisible_profile_812502_2rzb7vax`.

Relaunch the search, sent to the command kernel:
```python
import os, sys, subprocess
os.chdir('/home/jovyan/work/roman_gc')
log = open('run_search.log', 'a')
p = subprocess.Popen([sys.executable, '-u', 'run_search.py'], stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
open('run_search.pid', 'w').write(str(p.pid))
```

Copy loop (local):
```sh
nohup .venv/bin/python tools/nexus_pull.py --profile $P --kernel $(cat out/k3.txt) --dest out/nexus_sync --every 15 \
  --until tracklets_plan4_F129_final.csv.done /home/jovyan/work/roman_gc "run_search.log" "tracklets_plan4_*.csv*" "ckpt/vet_*/failed.txt" > out/pull.log 2>&1 &
```

Watcher (local process; it runs a loop in the watcher kernel):
```sh
nohup .venv/bin/python tools/nexus_run.py --profile $P --kernel $(cat out/k1.txt) --timeout 172800 > out/watcher.log 2>&1 <<'PY' &
import time, os, subprocess
while True:
    pid = int(open('/home/jovyan/work/roman_gc/run_search.pid').read())
    alive = os.path.exists(f'/proc/{pid}')
    last = open('/home/jovyan/work/roman_gc/run_search.log').read().strip().splitlines()[-1][:100]
    mem = subprocess.run(['bash', '-c', "free -m | awk '/Mem/{print $3}'"], capture_output=True, text=True).stdout.strip()
    print(time.strftime('%H:%M'), 'alive', alive, 'mem_used_MB', mem, '|', last, flush=True)
    if not alive: break
    time.sleep(300)
PY
```

Plan 3 candidate list (the plan 4 version is the same with 4/F106 or F129), sent to the command kernel:
```python
import sys; sys.path.insert(0, '/home/jovyan/work/roman_gc')
import pandas as pd, numpy as np, identify as idf, jumps as jp, tracklets_v2 as tk
W = '/home/jovyan/work/roman_gc'
F = pd.read_csv(f'{W}/tracklets_plan3_F062_final.csv', index_col=0); F['known'] = F.known.fillna('')
F['cr2'] = jp.cr_rule(F).fillna(False).astype(bool) & F.jump_int1.notna()
F = F.rename(columns={'sig3_max': 'sig3'})
S = F[(F.known == '') & ((F.sig3 > 5) | (F.sig3.isna() & ~F.cr2))]
S = tk.streak_veto(S); S = S[~S.streak]
S = idf.identify(S, 3); S = idf.group(S)
S = S[~S.index.isin({43242, 21235, 21251})]          # artifacts confirmed by eye (plan 3 only)
S['tier'] = np.where(S.sig3 > 5, 'A_three_exposures', 'B_two_exposures')
S.to_csv(f'{W}/plan3_F062_candidates_all.csv')
```
