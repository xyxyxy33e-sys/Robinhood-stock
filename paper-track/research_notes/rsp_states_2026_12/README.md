# SPY and RSP states side by side, and on the live strategy (2026-12-30, owner request) - research only, nothing adopted
`PLAN.md` first, then `sp.py 1 <json>` / `states.log`, `sp.py 2` / `trades.log`, `close.py` / `close.log`. RSP = equal-weight S&P 500, 2003-05 on.
- SPY and RSP read the same state on 84% of days since 2004-03 (72% over the last 5 years). SPY after 20 days: RSP weaker +0.6% (up 62%), stronger +0.9% (up 66%), all days +0.8% (up 65%). No signal overall; halves disagree.
- By SPY state (SPY after 20 days): D with RSP weaker -0.5%, up 55% (105 days, 21 starts) against +1.9%, up 74% when equal, but halves +2.3 / -1.7. C with RSP stronger +2.1%, up 79% (39 days).
- RSP left A first 27 times and SPY followed 14; SPY left A first 27 times and RSP followed 17: neither leads.
- As state source for the strategy: SPY 43.3% / 1.824 / -17.9; RSP 32.0% / 1.477 / -37.2; live 53.9% / 2.161 / -16.7.
- 36 rules, none passes. Nearest: QQQ in D with RSP weaker than SPY, risk halved: 53.8% / 2.187 / -16.7 (+0.026; +0.036, +0.015, +0.004 on 2004-15, +0.017 late), similar at x0.25 / x0.75 and with RSP read 1-2 days late, but 9 spells (3 helped, 4 hurt), summed return -0.5 points: less swing, not more money. Bootstrap share not better 4%, before counting 36 arms.
- D->A waiting up to 5 sessions for SPY: 54.2% / 2.173 (+0.012), 10 spells, share not better 32%. Noise.
- 29 Dec 2026: QQQ C, SPY C, RSP D (RSP stronger; +3.0% over its 200-day, SPY -0.2%).
