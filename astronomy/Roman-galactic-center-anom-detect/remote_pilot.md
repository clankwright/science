# Pilot of the difference-image engine (2026-12-23)

Ran on the Nexus 8-CPU server, 06:36-06:50 and 08:05-08:27 UTC. About 0.6 h, 0.3 credits (calculated from the hourly rate, not read from the dashboard). No full search was started.
Scripts: `analysis/90` (engine), `91` and `93` (search 2: run, score), `92` and `94` (search 1: run and fit, score). Scores: `data/pilot/`.

## Search 2 test: one Oct 19 detector (WFI16, Candidate 8's field), F213 and F184, against 10 overlapping Oct 7 images per filter

Final cuts: S/N > 8 in both filters, same sign, within 0.05", star-like (chi2 < 1.5), not in a clump. The shape and clump cuts were chosen after looking at this same detector, so the false rate needs checking on a second one.

| | S/N > 6 | > 7 | > 8 | > 10 |
|---|---|---|---|---|
| Changes found, Oct 7 to Oct 19 | 33 | 18 | 9 | 6 |
| Same-night control (should be 0) | 21 | 6 | 0 | 0 |
| Fakes found, 0.3 mag at F213 17.5-18.5 | 0.71 | 0.50 | 0.44 | 0.42 |
| Fakes found, 0.5 mag | 0.85 | 0.85 | 0.85 | 0.70 |
| Fakes found, 1 mag | 0.93 | 0.93 | 0.93 | 0.93 |

- **Stop rule:** passed, not comfortably. 35 of 48 fakes (0.3 mag at F213 = 18) are found at S/N > 6 before the final shape cut, 44 of 48 in F213 alone. At the clean threshold it is 44%.
- **Known stars:** Candidate 8 comes back at S/N 32 and 22, tid 5497 at 19 and 19.
- **The other 7 changes** at S/N > 8 are not on the 92-star list; 5 of them are in no earlier pool. They are not vetted: ordinary variables are the likely explanation. List: `data/pilot/changes_sn8.csv`.
- **Control limits:** the control covers 70% of the detector against 94% for the real run, and mostly has one reference image per pixel. Zero in one detector still allows up to about 3 per detector (95%).

## Search 1 test: 35 F146 frames of WFI06 (field at 268.780, -28.570), Sep 29-30

Final cuts: S/N > 15, point-lens fit clearly better than constant and parabola, at least 2 visits at baseline. Two fit cuts were loosened after the first look at the fakes, before the real frames were fitted; S/N > 15 was chosen after seeing the real frames and controls.

| Fakes found, peak magnification > 1.5 | tE 0.3-0.6 h | 0.6-1.2 | 1.2-2.5 | 2.5-5 | 5-10 |
|---|---|---|---|---|---|
| F146 18-19 | 0.86 | 0.86 | 0.74 | 0.47 | 0.07 |
| 19-20 | 0.80 | 0.90 | 0.88 | 0.40 | 0.10 |
| 20-21 | 0.80 | 0.85 | 0.86 | 0.46 | 0.10 |
| 21-22 | 0.78 | 0.81 | 0.81 | 0.30 | 0.17 |
| 22-23.6 | 0.64 | 0.77 | 0.62 | 0.35 | 0.24 |

- **Real frames:** no event at S/N > 15; 21 at S/N > 10, against 40 in the shuffled control, so those look like noise.
- **Blind spots:** stars brighter than F146 = 18 are lost (0 found, probably saturation); events longer than about 2.5 h are mostly lost because the sequence lasts 5.7 h; about 20% of the area is masked.
- **Unexplained:** 94 short dips at S/N > 15, spread evenly over the detector and most often in the fourth visit. An artifact of that visit's pointing is the first suspect. Brightenings do not show it, but it must be understood before the full run.
- **Fakes are simple:** the source radius only caps the magnification.

## Time and credits, revised

Measured on 8 CPUs: 72 s per Oct 19 detector for F213 and F184 together (10 references each); 220 s per F146 detector (35 frames).

| Job | Count | One pass | Credits | With half as much again for fakes and reruns | First estimate |
|---|---|---|---|---|---|
| Search 2, F213 and F184 | 504 detectors | 10 h | 5 | 15 h, 7.5 | 7 to 10 |
| Search 1, both nights | 108 detectors | 9 h | 4.5 | 13 h, 7 | 9 to 13 |
| Search 2, F062 | 504 detectors | 5 h | 2.5 | 8 h, 4 | 3.5 to 5 |
| Total | | 24 h | 12 | 36 h, 18 | 20 to 30 |

Search 1 includes about 2.4 h guessed for the 10 frames of Sep 15-16, which were not run. F062 was not run either: it is taken as half of the two-filter time.

## Before the full search 2

- Repeat the test, with cuts frozen, on a second detector closer to the Galactic Center, where crowding and saturation are worse.
- Expect about 9 changes per detector at S/N > 8, so roughly 4,500 in all if this field is typical, with overlaps counted twice. Most will be ordinary variables; the existing vetting chain has to cut them.
- Add checkpointing per detector.

## Bugs found on the way

- Noise in the reference pulled the kernel 10% low: now fitted only around well-measured stars.
- Thin overlaps gave a bad kernel and about 1,000 false changes in the same-night control: now fitted on a wider box, and blocks with more than 5% of star light left are masked.
- `tools/nexus_run.py`: an old per-server cookie sent the login into a redirect loop.
