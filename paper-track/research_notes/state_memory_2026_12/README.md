# Remember the state the run traded on? (2026-12-31, owner request) - research only, not adopted
`PLAN.md` first, `run.py` / `run.log`, `real_runs.log`. 40 simulated 3:50 price paths (run-to-close moves of 58 real runs, scaled to volatility), current live rules.
- Live memory (closes): 54.2% / 2.195 / -17.7 on 2015-26. Remembering the run: 54.0% / 2.191 / -17.8, better on 28% of paths. 2021-26 -0.008, 2010-15 -0.025, 2001-10 -0.030 (better on 8%).
- State changes undone the next day: 0.80 a year with closes, 0.35 with memory; trades a year 48.2 against 47.8. Fewer round trips, slightly worse results: a false crossing at 3:50 is kept until +/-1% the other way.
- Limits: the price gap is simulated and trades are priced at the close.
