# Execution plan and working notes

Working roadmap for the dissertation. Four docs, four jobs:
- `CONTEXT.md` (repo root) — background and handoff: what the project is and why.
- `docs/START_HERE.md` — the step-by-step path through the project.
- `docs/PLAN.md` (this file) — status, decisions and findings per stage.
- `docs/stages.md` — plain-English explanation of how each stage works, for
  learning and review. Code files carry only short comments and point there.

**Current state in three lines.** Every stage has a first pass; the report
is at full length. Open: four figures (`figures_checklist.md`), citation
checks, and the Stage 3 decisions to settle at supervisor meeting 1 (below).

Supervisor-meeting documents: `docs/supervisor_meeting1.md` (work packages,
Gantt, literature-review plan, data summary) rendered to
`docs/Yiu_3173909Y_meeting1_planning.docx` via `pandoc`; the Gantt is generated
by `docs/gantt.py` -> `figures/gantt.png` (edit `WPS`/`MEETINGS` to replan).

Update the status line and "Findings" as stages complete.

Timeline: start 21 Sep 2026 -> submit 26 Apr 2027 (July graduation). Five
half-hour supervisor meetings; spend them at stage boundaries.

| Stage | Status | Code | Output |
|---|---|---|---|
| 0 Unblock | done | `src/load.py` | SSD symlink + loud-failure guard |
| 1 Survival table | **done** | `src/survival_table.py` | `data/derived/engines.csv`, `cycles.csv` |
| 2 Descriptive + gate | **done - PASSED** | `src/descriptive.py` | `figures/km_cif.png`, log-rank p=0.002 |
| 3 Core models | **in progress**  | `src/features.py`, `src/models.py`| `results/*.csv`, `models/*.pkl` |


---

## Stage 1 -- survival table

**What was built.** `survival_table.py --build` reads DS01 + DS03 from the SSD
by contiguous per-unit slices (never a full-file read; ~18 s total) and writes:

- `engines.csv` -- 25 rows. `lifetime`, `event` (0 = right-censored at the
  100-cycle cap), `mode` (from file: DS01 = HPT, DS03 = HPT+LPT), `Fc`, `t_s`
  (fault onset from `hs`), `max_abs_theta` (diagnostic from `T`, **not a
  predictor**).
- `cycles.csv` -- 1,995 rows, one per engine-cycle: mean condition-normalised
  residual per sensor (`<sensor>_res`), mean flight conditions, `hs`, `Fc`.
- `normaliser_beta.npy` -- the pooled OLS coefficients (X_s on [W, 1]).

**Decisions made.**
- Normaliser fit on **healthy rows only** (`hs == 1`, subsampled every 20th),
  **pooled across both files**. A per-file normaliser would centre residuals per
  dataset and confound dataset with failure mode.
- **No dedupe needed.** The duplicated engines live in DS02 (copies of DS01/DS03
  engines). Using DS01 + DS03 without DS02 gives 25 distinct engines directly.
  (Earlier note about "dropping 3 DS03 units" was wrong -- DS03 holds the originals.)
- Linear-in-W normalisation. `corr(alt, T24_res)` per cycle = +0.03, so it
  works; upgrade to per-flight-phase terms only if Stage 3 residuals still
  track conditions.

**Checks.** `python src/survival_table.py` (no flag) is the self-check on DS01:
10 engines, units 1 & 3 censored, 894 cycle rows, all verified against raw A/Y.

**Findings (observations, not yet tested).**
- Censoring diagnostic reproduces the CONTEXT analysis exactly: every failed
  engine has `max_abs_theta` ~ 0.018-0.025; DS01 u3 = 0.0075 (clearly still
  healthy at 100 -> censored); DS01 u1 = 0.0172 (at failure level -> the
  ambiguous case for the sensitivity flip). Only 2/25 censored, both HPT.
- **HPT+LPT engines fail earlier**: lifetimes mostly 59-77 (median ~72) vs
  HPT-only 75-100 (median ~89). Suggests the modes separate -> good sign for
  the Stage 2 gate.
- **Fault onset `t_s` tracks flight class almost deterministically**: Fc=1 ->
  ~36-38, Fc=2 -> ~24-26, Fc=3 -> ~18-19, in both files. Usage severity
  governs when degradation starts. `Fc` is a legitimate predictor; expect it to
  carry a lot of the signal. (`t_s` itself is derived from `hs` -> descriptive
  only, never a predictor.)

## Stage 2 -- descriptive + go/no-go gate

Run `python src/descriptive.py`. Produces KM by mode (+ log-rank) and
Aalen-Johansen CIF per cause. **Gate:** do the two modes' curves separate?
Given the Stage 1 lifetimes they should. If log-rank p is not convincing at
n = 10 vs 15, that is a power statement, not evidence of no difference -- record
it honestly and keep competing risks as the primary framing *only if* the
descriptive separation is visually clear; otherwise single-event primary,
by-cause exploratory.

**Result: PASSED - competing risks is the primary framing.**
- Median survival: HPT-only **89** cycles vs HPT+LPT **72** cycles.
- Log-rank HPT vs HPT+LPT: stat = 9.60, **p = 0.0019** (n = 10 vs 15).
- Aalen-Johansen CIFs: HPT+LPT failures accumulate first (from ~59 cycles),
  HPT-only failures later (from ~75). Curves are well separated.
- Risk #3 from the proposal ("competing-risks signal too weak") is retired.
  Caveat for the write-up: the modes are labelled by *file*, so "mode" and
  "dataset" are the same variable here. DS02 (re-simulations of these very
  engines with reassigned flight profiles) is the argument that the two pools
  are the same engine population -- use it explicitly in the dissertation.
- Figure: `figures/stage2_km_cif.png` (candidate Figure 1 of the results).

