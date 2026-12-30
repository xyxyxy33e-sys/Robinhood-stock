# QQQ, QQEW, SPY and RSP states together (2026-12-30, owner "consider overlay the 4 sets") - written before the run
"Weaker" = worse rank than QQQ (A best, D, B/C, E, F). n = how many of QQEW, SPY, RSP. (1) QQQ after 5/20/60 days by n and by QQQ state x n; by how many of the 4 are above their
own 200-day side (A, B, D). (2) Trades: average of the four books; majority state; risk x0.5 / x0 in A or D when n >= 1/2/3 are weaker; 50% core in E/F when >= 1/2/3 of the others are A-D;
all risk scaled by 1 - 0.5 n/3. Pass: Sharpe +0.01 on 2015-26, both halves, 2007-15 proxy and one day late, worst drop not 0.3 points deeper; then spells, neighbours, bootstrap.

## Voting (owner 2026-12-30 "Maybe do like a voting system? 2 or 3 states have shifted then we shift") - written before the run
Voters: QQQ, QQEW, SPY, RSP (and the three without RSP). Forms: *confirm* = take QQQ's new state only when k voters (QQQ counts) have moved at least as far the same way, waiting at most
5 / 10 sessions or without limit; the same for shifts down only and up only; *lead* = hold the last state until k voters are in one and the same state, then take it, QQQ or not;
*rank* = the state that at least k voters are in or better than. k = 2, 3 (4). Same pass bar as above.

1 of 4 (owner 2026-12-30 "Can be 1 of 4"): *first mover* = whenever any voter changes state, take its new state (down only / up only: only moves that way, the way back follows QQQ);
*weakest* / *strongest* = the worst / best of the voters each day. Voters: all 4, without RSP, QQQ + QQEW. Same pass bar.

Separate counts (owner 2026-12-30 "And separate downgrade and upgrade"): hold a state; downgrade when at least kd of the 4 voters are weaker than it (take the kd-th weakest voter's state),
upgrade when at least ku are stronger (take the ku-th strongest); "QQQ" = QQQ alone decides that direction. Grid kd, ku in QQQ, 1, 2, 3, 4. Same pass bar.

Added after vote2.py (its low counts flip daily while voters disagree, up to 93 shifts a year): *shift counting*. After each move, remember every voter's state; downgrade once kd voters have
become weaker since then, upgrade once ku have become stronger (new state = QQQ's if QQQ is one of them, else the mildest of the movers'). When all four agree, take that state. Same grid and bar.
