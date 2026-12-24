# $5,000 paper account: SPX same-day options, own rules v1 (frozen 24 Dec 2026)

PAPER ONLY. No order is ever placed. Started because the owner asked for a $5,000 model run with our own rules.

1. **Contract:** SPXW expiring the same day. Cash settled, European style, so nothing has to be sold before the close.
2. **Scan:** SPX every ~20 seconds from 15:30 to 15:50 ET (12:30-12:50 on 13:00 closes). At most one trade a day.
3. **Side:** against the day. SPX up 0.25% or more: put. Down 0.25% or more: call. Otherwise no trade.
4. **Entry:** only once SPX has turned at least 0.04% (~3 points) back from its extreme since 15:30. No turn by 15:50: no trade.
5. **Strike:** ~5 points out of the money; if the ask is above 5% of the account ($2.50 at the start), one or two strikes further out; else skip.
6. **Size and fill:** 1 contract at the highest ask shown by Robinhood, Webull and Public (stale quotes left out). $1.20 a contract a side for fees (assumed).
7. **Exit:** resting sell at 3x the price paid, counted as filled only if it later trades $0.05 above that. Otherwise cash settlement at the official close.
8. **Stop:** no new trades once the account is below $2,500. Review after 40 trades; no rule changes before that. A change starts v2 with a new record.

Also scored daily on real trades, not traded: the same trade held to the close, the same trade sold 3 minutes before the close, a bot-style call/put volume tilt
(dollar volume over 15 minutes, 55/45), always call, always put (all three at 15:40).

**Why these rules:** fading the day was the only idea above break-even in both 2024-25 and 2026, on MODELLED option prices and not beyond luck
(`../fade_check.log`, `../rule_design.log`). The turn trigger and the 3x exit are untested judgement calls. Expect about one winner in four.
`replay.log` is a plumbing check on five days, not evidence.
