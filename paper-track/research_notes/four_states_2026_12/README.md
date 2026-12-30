# QQQ, QQEW, SPY and RSP states together (2026-12-30, owner request) - research only, nothing adopted
`PLAN.md` first, `four.py <json>` / `four.log`, `follow.py` / `follow.log` (picked after seeing four.log). Since 2007-03; "weaker" = worse state than QQQ.
- All four in the same state on 65% of days (54% over the last 5 years).
- QQQ after 20 days: all days +1.3%, up 66%; none of the three weaker +1.3% / 67%; one +1.9% / 65%; two +1.2% / 63%; all three -0.4% / 47% (254 days, 54 starts), but halves -2.2% to 2016, +5.3% from 2017.
- QQQ in D is the one clear split: none weaker +2.9%, up 81% (538 days, 60 starts; halves +3.1 / +2.8); any weaker about +0.1%, up about 52% (220 days).
  Most of it is already in the D gate: none weaker with the gate off +3.4%, up 85%; with the gate on -0.2%, up 59%. Any weaker with the gate off +1.4%, up 62% (98 days); gate on -0.9%, up 43%.
- 21 trade rules, none passes. Average of four books 42.8% / 1.945; 3-of-4 majority 49.8% / 1.997; cutting A on weakness worse at every setting on 2015-26; D cut with 1+ or 2+ weaker +0.019 / +0.015 on 2015-26 but -0.06 on 2007-15, 9 and 5 spells;
  F with 2+ of 3 in A-D, 50% core +0.011, 10 spells, worse on 2007-15. Live 53.9% / 2.161 / -16.7.
- Follow-up: more risk in D when none is weaker, x1.25: 57.3% / 2.186 / -17.7 (+0.024; +0.029, +0.018, +0.002 on 2007-15). Same on all D days 57.6% / 2.169 / -17.7. Mostly extra leverage (it goes past the 2.0x cap), deeper drawdown, and chosen after seeing the data.
- 29 Dec 2026: QQQ C, QQEW B, SPY C, RSP D; none counted weaker.

## Voting (2026-12-30, owner "2 or 3 states have shifted then we shift") - `vote.py`, `vote.log`, `vote_check.py`, `vote_check.log`
37 forms (confirm a QQQ shift with 2, 3 or 4 of 4 votes; down only / up only; waiting 5, 10 or unlimited sessions; lead: go where 2 or 3 agree; rank; also without RSP). All worse on 2015-26, none passes.
- Best: 2 of 4 for shifts down only, wait up to 10: 53.1% / 2.110 / -19.4. 2 of 4 both ways, 5 sessions: 49.0% / 1.994 / -22.0; 3 of 4: 49.2% / 2.012 / -21.5. Lead 2 of 4: 48.0% / 1.967; lead 3 of 4: 46.2% / 1.895 / -24.7. Live 53.9% / 2.161 / -16.7.
- 2 of 4 delayed QQQ 27 times in 2015-26: helped 4, hurt 15, summed -32 points. 3 of 4: 52 times, helped 16, hurt 23, -33. The cost is late entry to A when QQQ turns first (Mar 2023 -8.2, Apr 2026 -11.9 with 3 of 4, May 2018 -6.7).
- 2007-15 was slightly better with 2 of 4 (+0.04 to +0.06), so older data was kinder to it.
- 1 of 4 (`vote1.py`, `vote1.log`, 15 forms): first mover 40.5% / 1.768 / -23.4; downgrades only 39.0% / 1.783 / -16.7; upgrades only 48.6% / 1.946 / -26.9; weakest 38.6% / 1.808; strongest 42.3% / 1.740 / -32.6.
  Nearest to live: QQQ + QQEW, earlier upgrades only, 53.8% / 2.153 / -18.8 (still lower, deeper drop, worse on 2007-15).
- Separate counts for downgrades and upgrades, 24 pairs each way (`vote2.py` on current states, `vote3.py` counting only shifts since the last move): none passes. Best pairs with QQQ alone for downgrades: 3 of 4 up 49.1% / 2.026 (vote2), 4 of 4 up 47.0% / 1.999 (vote3).
  Best with a vote on both sides: 1 down, 1 up 45.7% / 1.976 (vote3). `vote2.py` low counts flip up to 93 times a year, hence `vote3.py`.
- 100 voting rules in all; every one is below live on 2015-26.
