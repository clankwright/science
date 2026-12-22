# Handoff (updated 2026-12-13)

Read this first, then `NOTES.md` (full history and findings) and `mpc/README.md` (MPC submission files and status). The project started as an anomaly search in Roman program 1054 (Galactic Center commissioning data); it now covers moving objects, microlensing and variables in program 1054 and Kuiper belt objects in program 1083 (dataset K).

## Rules from Rob

- Terse replies, plain English, spell out acronyms on first use, American spelling.
- Commits: never add AI attribution or session lines. Commit and push (ssh to clankwright/science works) without asking or reporting git details. The repo is public: no new personal details.
- Never read real `.env` files.

## Done

Results and methods are in `NOTES.md` under the dated headings.

- **Known asteroids, program 1054:** 777 of 956 predicted known objects recovered (median offset 0.10"). False-match rate measured.
- **New-mover search, program 1054:** finished for plan 3 F062, plan 4 F106 and plan 4 F129, with the line veto applied. Clean unknown tier A (three exposures) objects: plan 3 F062 25, plan 4 F106 7, plan 4 F129 2. Candidate lists `plan{3,4}_*_candidates_all.csv` and all plan 4 tracklet files were copied to `out/nexus_sync/` on 2026-12-13.
- **Cross-night linking (plan 3 to plan 4):** validated on known objects. For unknowns, the one link found is very likely false. Most Oct 7 unknowns leave the plan 4 footprint. Not reportable.
- **Plan 3 F062 streak survey:** 241 isolated streaks. Two fast streaks in exposure 011_0003 are unexplained.
- **Light curves, program 1054:** the first census (38,990 variables, PSF flux within 0.5") was mostly catalog confusion. The aperture-flux rerun (2026-12-15, analysis/54-56) gives 27,819 variables between Oct 7 and Oct 19; focus changes and persistence ruled out as causes. Two known 2026 KMTNet microlensing events measured correctly (cut from the census by flags and coverage).
- **Microlensing candidates 2, 3, 5:** vetted at image level. All are achromatic and quiet before 2020 (Gaia, VVV VIRAC2). None is on the OGLE or KMTNet 2026 alert lists. Candidate 3 has four dates (Sep 30 to Oct 20) with a peak-shaped rise. Single-lens fits are good, but the peak dates are loose.
- **Gaia DR4 lens-resolution test (2026-12-13):** not feasible with L3 coadds (26 events, no excess; 40-60 mas injections detected at 15-25%). Gaia DR4 flags microlensing candidate 2 VARIABLE: claim in rnaas/note.tex fixed 2026-12-14 from its DR4 epoch photometry (no brightening; see ml_followup.md).
- **Dataset K (program 1083 plan 1):** 68 Kuiper belt candidates from shift-and-stack. 13 bright ones have three-filter astrometry on a straight line, and MPChecker finds no match. The 2020 KO54 link is inconclusive. Rotation found in 3 known asteroids (amplitudes firm, periods ambiguous).
- **MPC files built and schema-valid:** `mpc/roman_known_asteroids.*` (5,434 positions, 788 objects) and `mpc/roman_1083_unidentified.*` (37 positions, 13 objects). Neither is submitted.
- **Dead ends:** Paschen-alpha excess (systematics dominate); jump-flag brightenings at stage 1 (the public data-quality array has no jump flags; the idea would need L1 ramps); distant slow movers in program 1054 (too shallow); Orion JuMBOs (JWST already does it better).

## MPC submission status (blocks all reporting)

- 2026-12-10: Jira program code request sent (draft in `mpc/README.md`). No reply as of 2026-12-13.
- 2026-12-13: Email to the SARC Committee (sarc_committee@googlegroups.com) sent by Rob (by 2026-12-14; draft in `mpc/README.md`). Jira ticket MPCHLP-7399. Roman (code 289) is not on the SARC archive list, so the MPC wants both the Jira ticket and this email.
- Singletons: 410 of 5,434 known-object positions (394 objects, all but one in program 1054) have no other detection within 6 h. They need explicit SARC approval or must be dropped. The email asks.
- Do not submit anything before SARC verification and a program code. Ask Rob before submitting.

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

## Local background processes

None running as of 2026-12-13. The copy loop and watcher stopped after the plan 4 F129 run. Restart commands are under "Exact commands" below; restart only for long Nexus runs. Last working login profile (2026-12-15): `/tmp/invisible_profile_646365_9jahzqx2` (the visible browser's; gone after the browser closes or a reboot). Command kernel id is in `out/k3.txt`. The server was stopped on 2026-12-13. If so, Rob must log in to the Nexus again in a browser.

## Note revision 2026-12-20: add Candidates 4-5 (6 dropped) (branch claude/note-three-new-candidates)

Rob chose (2026-12-20) to add the three strongest new relaxed-pool stars to the first note before the arXiv upload; the arXiv submission waits for the final files (endorsement from Sean Terry pending). `rnaas/note.tex` on this branch: title "Six Microlensing Candidates...", abstract and a second-search paragraph, Candidates 4-6 (4 = tid 5867, 5 = tid 3825, 6 = tid 6173), trims elsewhere. Written in the cloud without the local `out/relaxed/` tables, so every value only those tables give is marked `[DESKTOP: ...]`. To finish on the desktop:
1. Fill five-decimal RA/Dec, l, b, Oct 12 changes, F062 change for tid 3825, filter order for tid 6173, and VVV Ks/scatter (or "below VVV limit") from `out/relaxed/vet_shortlist_pool.csv` and the batch photometry.
2. Single-lens fits for 4-6 (extend `analysis/30_ml_note_fig.py`), chi2 vs constant and peak ranges; regenerate `fig1.pdf/png` with six panels.
3. Rerun the OGLE/KMTNet/SIMBAD/VSX/Gaia/Skydex checks for 4-6 (`analysis/67_shortlist_followup.py`) on the upload day.
4. Add 4-6 to `roman_photometry.csv`, publish a new Zenodo version, update the DOI in the note.
5. Compile, check the word count (limit 1,500 incl. references; the branch draft is the same length as main's note before the placeholders are filled, which add about 60 words), delete the markers, merge, then give the PDF to the arXiv upload. RNAAS gets the same text in January.

Done 2026-12-20 (desktop): steps 1, 2, 3 and 5 except merge. All [DESKTOP] markers filled; fits in `analysis/30_ml_note_fig.py` (Candidates 4-6: chi2 3.2, 17.6, 2.2 for 9, 7, 9 points vs constant 24774, 19936, 9555; peaks MJD 61331.5-61333.5, 61332.5-61333.5, 61320.5-61321.0); six-panel fig1. Prior-report rerun (67, Skydex repo at ee373e0): clean; Candidate 5's nearest alert is 3034" (cloud draft said 62-147" for all three; fixed). Word count 1,483 (same counter gives 1,448 for the cloud draft), abstract 146. Zenodo v3 package in `out/zenodo_v3/` (CSV, PDF, title/description); not created: the browser is not logged in to the Zenodo account. One marker left: `[ZENODO: new version DOI]`.
Open issue for Rob: Candidate 6 (tid 6173) VIRAC2 Ks 15.20 Vega = 17.05 AB over 200 epochs 2010-2019 (2-98th pct 15.07-15.45) matches its Oct 7 F213 16.97 AB, so by Oct 20 (17.97) it sits 0.7 mag below anything VVV saw. A single lens cannot fade below baseline; this looks like a dimming event (like v6142), not microlensing. The fit hides it with fs 0.15. Dropping it saves about 60 words and changes the title to "Five".
Rob 2026-12-20: Candidate 6 dropped. Title "Five Microlensing Candidates..."; abstract, text, fig1 (five panels, legend in the sixth slot), roman_photometry.csv and out/zenodo_v3/ (CSV, PDF, description) updated. Word count 1,413, abstract 135. Still waiting: Rob reserves the Zenodo v3 DOI, then replace `[ZENODO: new version DOI]` and the v1 DOI in the \dataset link, rebuild the PDF into out/zenodo_v3/, rerun 67 on upload day, merge.
2026-12-20 later: Zenodo v3 PUBLISHED 2026-12-20 (Rob approved): https://zenodo.org/records/25466757, DOI 10.5281/zenodo.25466757 reserved (account rob@clankwright.com). Title "...five microlensing candidates...", version v3, files roman_photometry.csv (md5 3fd683f9...) and rnaas_note_preprint.pdf rebuilt with the DOI (md5 61cc0516...). DOI in note.tex \dataset link; marker removed. Checks rerun (67; Skydex repo 5d7b5ff, 23,988 files): clean. Merged to main 2026-12-20. Remaining: rerun checks on arXiv upload day; give rnaas/note.pdf to the arXiv upload; RNAAS in January (rebuild out/rnaas_submission.zip from this note).

**Note revision drafted 2026-12-22 (branch relaxed-vetting-11, not merged; Rob asked for the draft):** one note only (Rob, 2026-12-22), title "Nine": Candidate 6 (tid 6173) restored, Candidates 7-9 (tids 3006, 5498, 628) added, F213 for Candidates 4-9 given with dates (the old 17.2 and 16.5 were Oct 19-20 values), figure and `rnaas/roman_photometry.csv` updated. The 2026-12-20 reason for dropping Candidate 6 was wrong (Oct 20 magnitude read as Oct 7; see `relaxed_vetting.md`). Published Zenodo v3 still has the five-candidate version. Before upload: publish a new Zenodo version, replace the `[ZENODO: new version DOI]` marker and the v3 DOI, rebuild the PDF (`rnaas/note.pdf` on disk is still the old one), rerun the prior-report checks including SIMBAD and ATel. Word count 1,487 with the marker, abstract 149. RNAAS allows one figure or one table, so the candidate numbers stay in the text. Cut to fit: l and b per candidate, the survey-outlook sentence with its Penny et al. reference. The other eight stars with |dm| >= 0.5 are in `relaxed_vetting.md`.

**After the archive check (2026-12-22, `archive_check.md`):** the note now has the Euclid baselines, the VVV cut and chi2 5.8 / 5.2 (1,499 words). The three dropped stars that passed are Candidates 10-12 (title, abstract, figure and photometry table updated). Open: SIMBAD check for 10-12 (service down 2026-12-22; then drop "(1--9)" in the note), Zenodo v4 PUBLISHED 2026-12-22 (Rob approved): https://zenodo.org/records/25547245, DOI 10.5281/zenodo.25547245, in the note; files in out/zenodo_v4/.

## Status 2026-12-14: WAITING ON HOLDUPS

All active work is paused until one of these arrives:
- **OGLE reply** (photometry for microlensing candidates 2, 3, 5; email sent by 2026-12-13). Then fill the `[OGLE: ...]` paragraph in `rnaas/note.tex` (or delete it) and submit the RNAAS note. Submit by about 2026-12-28 even without a reply.
- **RNAAS:** Zenodo record 10.5281/zenodo.25219101 published 2026-12-20 (record shows publication date 2026-12-15, the date set when the draft was made). Same-day checks 2026-12-20 clean for Candidates 2 and 3: Skydex repo (pulled 2026-12-20) and Zenodo records (none newer than 2026-12-13), arXiv (web search; API rate-limited), ATel through 18215. RNAAS paused new submissions 2026-12-18 until January 2027 (no exceptions; journals.aas.org/news/rnaas-to-pause-new-submissions-until-january-2027). Package ready in out/rnaas_submission.zip (note.tex, fig1.pdf, author_local.tex) and out/rnaas_submission/abstract.txt; submit when it reopens, after rerunning the prior-report checks. Note PDF added as Zenodo version 2, 2026-12-20: 10.5281/zenodo.25438892 (all versions: 10.5281/zenodo.25219100).
- **SARC / MPC:** SARC email sent; Jira ticket MPCHLP-7399. When a program code arrives, finish and submit the MPC reports (ask Rob first).
- **Kuiper belt candidates (Rob 2026-12-14: do not apply for telescope time):** file the unidentified-object ADES report with the MPC once SARC approves (ask Rob first), so the Roman positions are on record. Rubin LSST should detect the bright candidates (r ~23.7-24.5) on its own; MPC linking can then attach the Roman data as precovery. Recheck mid-2027 (about 2027-07): search MPC for new objects near the predicted positions (`out/kbo2/predict_grid.csv`, `analysis/45_kbo_ranging.py`).

## Next steps (best first)

Plan (Rob, 2026-12-14): wait for the OGLE reply first, then do the RNAAS note, the Kuiper belt follow-up and the cloud depth model.

1. **MPC:** no program code as of 2026-12-13. SARC email sent; wait for SARC and follow up Jira ticket MPCHLP-7399. When the program code arrives, fill the header placeholders, add the code, answer the format questions (mode CCD vs CMO, ICRF_KM, thinning of program 1083, singletons), regenerate the XML, and submit the known-object report. Submit the unidentified-object report separately. The time risk: the Roman team (program 0) may report the same data first.
2. **Microlensing candidates 2, 3, 5:** see `ml_followup.md`. As of 2026-12-13: still not in the OGLE or KMTNet lists, no known variable, no later Roman data. Next: OGLE photometry request sent (by 2026-12-13), awaiting reply; decide on a KMTNet co-authorship approach; write a short research note (RNAAS) from the Roman data alone.
   - 2026-12-14: `rnaas/note.tex` revised and ready for Rob's review except the OGLE paragraph (Gaia DR4 claim fixed: cand2 flagged VARIABLE but no brightening above 0.13 mag in 67 epochs 2014-2019; cand5 1.27 -> 1.26; AASTeX 7; not compiled, no local LaTeX). Placeholders `[ROB: ...]` and `[OGLE: ...]`; details in `ml_followup.md`.
3. **Dataset K Kuiper belt candidates (follow-up: MPC filing + recheck mid-2027; no proposal):** look for later Roman or archival images that cover the predicted positions of the 13 bright ones (K05 is the brightest, F106 23.4), so they get a second night. Refine colors once rotation is accounted for. Candidate list: `out/orion/k_kbo_candidates.csv`. 2026-12-14: no second night exists (no later Roman data, no deep public image with useful coverage, no Isolated Tracklet File link); rotation-corrected colors done; next is a 2027 DECam or HSC night at RA 305.9, Dec -19.3 (observable about Apr-Oct 2027; a NOIRLab director's discretionary time request for May-Jul 2027 or the 2027B call; by 2028 one pointing covers only 70%) (NOTES.md, "Kuiper belt second epoch").
4. **Variables changing by 1 mag or more:** done 2026-12-13. 8 real, all fading; v6142 and v765 dim below 9 years of steady VVV history, v5324 is a fading outburst (NOTES.md). No Roman data outside Oct 7-19. Next: ask OGLE or KMTNet for follow-up photometry. Old note: image-level vetting, then compare with VVV VIRAC2 history through ESO TAP (works now). Targets: eruptive young stars, novae, failed-supernova candidates. Table: `roman_gc/lc/variables_2filt.parquet` on the Nexus.
- **Guide-window light curves:** done 2026-12-13, nothing new (one known eclipsing binary recovered). See NOTES.md.
- **Dust views and cloud depth (2026-12-13):** pages viz/color_depth and viz/dust_terrain (local only; publishing not approved). Cloud depth from star counts: most central-zone clouds on the near side, incl. Sgr B2 (contested in the literature). Possible next: a parsec-scale depth model, or a short research note. See NOTES.md.
- **Cloud depth (2026-12-14): SCRAPPED by Rob.** Near side holds but the parsec scale fails; no further work.
  **Cloud depth model (2026-12-14):** parsec model built (analysis/43); near side holds for all clouds but distances come out 2-17x deeper than 3-D CMZ V (Sgr B2 -177 pc vs -23), and 41's coverage mask likely masks cloud cores. Rerun 2026-12-14 with the fix: floors got lower (Brick 0.20, Sgr B2 0.24), near side holds, parsec scale fails. No research note. See NOTES.md.
- **3D red clump map (2026-12-13):** abandoned by Rob; render did not work (tile scatter from detector zero points swamps the structure at true scale). Code, page and data deleted (local and Nexus).

5. **Jump-flag brightenings from L1 ramps:** the only top idea from 2026-12-08 that has not been tried. It needs your own jump detection on L1 (5 resultants), bright stars only. Unclaimed in the literature as of 2026-12-08.
6. **Lower priority:** ramp timing and cross-exposure linking for the 241 plan 3 streaks (fast NEO or debris); tighten `id_sep` in `identify.py` (far "known" matches are streaks); SIMBAD check of the nebulosity at RA 267.606, Dec -28.888.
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
