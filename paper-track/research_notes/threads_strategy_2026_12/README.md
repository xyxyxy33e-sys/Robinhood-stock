# Threads "closing-session bot" (SPX same-day options): research, 24 Dec 2026

Research only. Not adopted; no live file changed. Source: https://www.threads.com/@mycrofts_holmestown/post/DhTsw7AEibL
Read: the post (one sentence, "I'm really going to turn my US closing-session bot into a paid product"), its six images, the author's public
profile and the 16 Dec bot post. Not read: replies behind the login; the author's website (it refuses automated access).

## What the post shows
No written rules, no track record. Screens of a dashboard called "closing lottery ticket / big orders", last 30 minutes, SPX options expiring that day:
a CALL score and a PUT score; direction when the gap is at least 21; +40 for call/put tilt by strike, +15 for a gamma scenario; candidate
= a strike with a large recent order, -0.2 to 8.8 pts from the index; checkpoints 15:50/15:52/15:55/15:57. The screen itself says "not an entry instruction".
Missing: how the scores are computed, entry, size, exit, losing days, costs.

## Checked against real option trades (`real_options.log`)
Card bought at the displayed ask, held to settlement: 15 Dec 6925P +1242%; 21 Dec 7350C -100%; 22 Dec 7315C +9%; 23 Dec 7370C +524%.
- 21 Dec date is inferred from index levels and times on the photo; the post does not say it lost.
- The +1,030% screenshot has a $0.65 cost. That contract never traded below $0.90 after 15:30, so the entry was before the bot's window.
- The 23 Dec chart marks a buy at ~15:45 and a sale at ~15:47, before most of the rise.

## Rules tested (everything not on the cards is OUR ASSUMPTION)
At 15:30 ET pick a side, buy one SPXW same-day option ~5 pts out of the money, hold to cash settlement; 1% of the account a day (also 3%), rest T-bills.
Cost: half the $0.10 bid/ask + $1 a contract. The order-flow score cannot be rebuilt (no historical flow), so sides come from stand-ins.

## Data limits
Real SPXW minute bars: only 5 sessions still obtainable (17, 18, 21, 22, 23 Dec). SPX rose after 15:30 on all five and the volume stand-in said CALL every
time, so its gains there prove nothing. The longer test (31 May 2024 - 23 Dec 2026, 635 sessions) uses real SPX and VIX1D but MODELLED option prices,
set to the trailing average last-half-hour move (fair value, no look-ahead) plus costs. A first version priced from the five sessions made blind buying of both calls
and puts profitable, i.e. too cheap; kept as `long_model_naive_pricing.log`, not used.

## Results
See `long_model.log`, `account.log`, `fade_check.log`. 2024-25 = tuning, 2026 = held back. Variants: 21 signal/strike settings on the long test (each also at 3 price levels),
36 on the five real days, 2 sizes, 4 entry times.
- Break-even needs the direction right about 57% of the time (+5 strike); simple signals got 45-55%.
- "Follow the day" (closest stand-in): $0.68 back per $1 in 2024-25, $0.72 in 2026. At 1% a day -54% a year, worst drop -87%.
- "Fade the day" at the money (the opposite of following): 1.04 then 1.15, t = 1.2, gone without its best 5 of 635 days or if options cost 10% more; three of six half-years
  carry it; not distinguishable from luck (`fade_check.log`), and it rests on modelled prices.

## Run
`python3 real_options.py; python3 long_model.py; python3 account.py; python3 fade_check.py`
