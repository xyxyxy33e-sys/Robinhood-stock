# Take-profit exits and VIX-panic spell caps (2026-11-27 .. 11-30)

Owner questions: (1) would a take-profit order (sell when QQQ's intraday HIGH touches the exit line) beat the
15:50 close-based exits, first for deep-E and then for every rule that sells on a rise; (2) what does a VIX-panic
spell usually earn, and should spells be capped in length. **Verdict: no change.** Research only; nothing live
was edited for this note.

## 1. Deep-E exit on an intraday touch (leg only) -- `tp_deep_e_leg.py`, `tp_deep_e_leg.log`
Deep-E spells 1999-2026 on `data/qqq_ohlc.csv`, live entry -6% / exit -4% of the 200-day; QQQ return while held,
nothing while out. Exit at the close vs a resting sell at 0.96 x SMA200 (filled at max(open, line) on the first
touch). Close exit: compounded spell returns **+162.5%**, 20/20 spells positive, median +4.5%; touch exit
+142.9%, median +3.4%. The touch exit was lower in all but one matched spell: QQQ usually keeps rising into the
close after it touches the line, and brief touches end spells that the close rule holds (2016: one spell became
three). (First run 2026-11-30 on data to 11-25: +152.9% vs +134.6%.)

## 2. Every sell-on-rise rule, full strategy -- `tp_all.py`, `patch.py`, `tp_all.log`
Live design via `harness_live.build(track, vixy_source='old')`, panels to 2026-11-27, 2bp one way. For each day the
whole signal chain is re-evaluated at prices rising to the day's high; each sell-on-rise stage fills at
max(open, p); weights after the close = the close-based run; a false touch pays a sell and a rebuy.

| take-profit on the high | real 2015-26 CAGR / Sharpe | proxy 2001-26 CAGR / Sharpe |
|---|---|---|
| none (live, 15:50 price) | 51.6% / 2.102 | 34.5% / 1.488 |
| T1 deep-E exit | 51.2% / 2.093 | 34.4% / 1.485 |
| T2 A extension trim | 51.5% / 2.110 | 35.0% / 1.503 |
| T3 D ladder de-risking | 51.2% / 2.101 | 34.1% / 1.481 |
| XD D -> A/B/C on a rise | 52.2% / 2.124 | 34.9% / 1.504 |
| all together | 51.8% / 2.140 | 35.1% / 1.517 |

Max drawdown unchanged everywhere (-16.8% real, -22.1% proxy). T1 and T3 lose; T2 is marginal (about half its
touches close back below the line, +7 trades a year); XD rests on 9 real / 18 proxy triggers. The daily high
includes 15:50-16:00 (look-ahead in the take-profit's favour) and the 200-step price scan rounds fills up, so the
small "all together" gain (+0.03 Sharpe for ~11 more trades a year) is inside the noise; reading the D gate on the
day's high tested better the same way and lost on complete data (L1, switched off 2026-11-17). VIX-based exits not
tested: `data/` holds VIX closes only.

## 3. VIX-panic spells and session caps -- `vix_panic_spells.py`, `vix_panic_spells.log`
VIX close >= 30 on, < 25 off; QQQ close to close. 35 spells 1999-2026, the last 2026-11-20..27 (+7.0% close to close): median +4.1%, mean +5.3%, 30 of 35
positive, median 15 sessions; worst 2008-09..2009-07 (211 sessions,
-10.7%). Caps of 5-120 sessions all reduce the compounded spell return on both windows (since 1999 and since
2015-11); a short cap sells into the second dip after a spike, and a 120-session cap would have sold 2008 at the
March 2009 low. The 25 exit and the -40% risk brake remain the controls; no cap.
