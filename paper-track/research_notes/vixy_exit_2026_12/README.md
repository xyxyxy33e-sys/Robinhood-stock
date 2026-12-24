# VIXY exits in a calm market (2026-12-24, owner request) - research only, nothing adopted
`PLAN.md` (arms and pass bar, written first), `run.py` / `run.log` (41 added exits), `reentry.py` / `reentry.log` (15 exit-and-buy-back versions).
Engine: `../review_opus_2026_12/lib.py` (current design, SPY core, data to 18 Dec 2026). 2011-15 is the QQQ-proxy book with real VIXY.

- **Nothing passed.** Every price stop, trailing stop, time limit, VIX floor, contango, 50-day and 10-day-vol exit was worse than or equal to live over
  2015-26 (53.7 / 2.152 / -16.7). 5% stop 51.1 / 2.079; 5-day limit 51.3 / 2.083; VIX <= 15 out 52.9 / 2.125; only triggers that almost never fire
  (15% stop, VIX <= 14) tie. Worst drop is not improved by any arm.
- Exit-and-buy-back: same or worse; the best (out at VIX/VIX3M <= 0.86, back at +5% VIX) is +0.005 Sharpe, which is noise.
- **Why.** 33 live spells 2015-26: 55% won, median +0.2%, mean +4.2%. All 13 that ended with VIX > VIX3M gained (mean +16%); all 5 that ended by the 25% rule
  lost (mean -6.5%, worst -11%); QQQ vol falling under 20% ended 11 (18% won, mean -4.9%). The gains come from a few sudden jumps, often after the
  position was already down: 8 spells down after 5 sessions averaged +5.8% from there (+2.2% without the best). Small samples.
- **VIX floor in detail** (`floor.py`, `floor.log`, owner "What about vix trigger exit like below 15"): VIX <= 15 changed 7 spells; staying in was better in 4
  (+4.6 to +23.7%), selling in 3 (saved 1 to 7%); mean +4.9% for staying. 52.9 / 2.125 against 53.7 / 2.152. VIX <= 17 to 14.5 all below live; <= 14 never fires.
- **How often VIX bounces from 15** (`bounce.py`, `bounce.log`; VIX closes 1990 to 22 Dec 2026): 59 first dips to <= 15 from above 18.5. Back at 18.5+ within 10 / 20 / 40 / 60 sessions:
  19 / 37 / 59 / 68%. 18.5 came before 13.0 in 59% (median 12 sessions). But VIXY (37 dips since 2011) was down after 20 sessions 75% of the time, median -11.6%, mean -3.9%:
  a VIX bounce often does not repay the decay. This tempers the small-sample "staying in was better" result above.
- **N-session cap with re-entry** (`cap_reentry.py`, 23 arms: sell after 3/5/10 sessions, buy back after a wait, a VIX rise, a cheaper VIXY or a QQQ dip): none beats live (53.7/2.152). Best 5-session arm: wait 1 session, 53.0/2.137; best overall: 10 sessions + VIX up 5%, 53.5/2.151. Re-buying within 30 days also makes the losses wash sales.
- **All four re-entry triggers combined** (`cap_combo.py`, 24 arms: any 1 / 2 / 3 / all 4 of them, after 5 or 10 sessions, three speeds): none beats live. Best 5-session 53.0/2.137 (any one, fast), all four 52.1/2.103 at best; best overall 53.7/2.151 (10 sessions, any one, fast), which is live with extra trades.
- **Cap at 10 sessions, full re-entry grid** (`cap10.py`, with 8 and 12 as neighbours): 0 of 15 beat live at 10 (best 53.7/2.151, wait 1 session; 53.5/2.151, VIX up 5%); 2 of 15 at 8 (best 2.159) and 2 of 15 at 12 (best 2.160). All gains are under 0.01 Sharpe and not at the same setting: noise.
- **Without the waiting trigger** (`cap3.py`, 36 arms: any 1 / 2 / 3 of VIX up, VIXY cheaper, QQQ dip): at 10 sessions 0 of 9 beat live (best 53.5/2.148); over 5/8/10/12 sessions 1 of 36 does, by 0.007 (8 sessions). Noise.
- **Cap at 15 sessions** (`cap15.py`, 25 arms; 20 as neighbour): no buy-back 52.4/2.119; best with buy-back 53.7/2.158 (any one quick signal), 2 of 25 beat live, both by 0.006. Only 3 spells since 2015-11 lasted longer than 15 sessions (2021-12, 2023-01, 2024-08), so the cap rests on three cases. At 20 sessions everything is within 0.006 above live or below it.
- **Is 15 a plateau?** (`cap15n.py`, buy back on any one quick signal): no. 13/14/16/17/18 sessions give 2.128/2.148/2.141/2.147/2.150, all below live 2.152; only 15 is above (2.158). It keeps VIXY out on 6 sessions in 11 years. Bootstrap dSharpe 5-95%: -0.016 to +0.025.
- **Adopted 2026-12-24** (owner "Add it"): the 15-session cap with buy-back on any one quick signal is live as `state.vixm_cap`. The live code's weights equal the `(15, 1, 'fast')` arm on every panel day. To rerun the older scripts here or in other folders as first published, set `state.VIXM_CAP_SESSIONS = None`.
