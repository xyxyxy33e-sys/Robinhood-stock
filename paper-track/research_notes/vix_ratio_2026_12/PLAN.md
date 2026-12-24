# VIX / VIX3M and normalized VIX, in depth (2026-12-24, owner "Look deeper into this") - written before the first run
1. `facts.py`: from 2008, by ratio level: S&P 500 next 21 sessions, VIXY next 10/21 (2011+), chance the ratio closes above 1.0 within 21/63 sessions. Same for the first day of each dip to 0.80 or lower.
2. `arms.py`, live rules with one change:
   - exit line: ratio > 0.90/0.95/0.975/1.025/1.05/1.10 (entry still needs ratio <= 1.0); or ratio above its own past-year 85/90/95/97.5th percentile
   - entry level: VIX <= 80/90/100/110/120% of its own past-year average instead of VIX <= 18.5; or VIX/avg AND 18.5; or 18.5 OR VIX/avg
   - entry by curve: ratio <= 0.80/0.85/0.90/0.95 instead of VIX <= 18.5
Averages and percentiles use the 252 sessions BEFORE the day. Pass bar (same as the gauges study): Sharpe +0.01 or better in 2015-20, 2021-26 and 2011-15; worst drop not 0.3 points deeper; better one day late; neighbouring settings better in 2015-26.
