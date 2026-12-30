# SPY and RSP (equal-weight S&P 500) states (2026-12-30, owner "Do the same for spy and equal weight sp") - written before the run
Same classifier on SPY and RSP closes. (1) SPY after 5/20/60 days by SPY state x RSP state, by direction of the gap, and at each SPY shift.
(2) On the live strategy: SPY or RSP states in place of QQQ's; risk legs to half / zero in QQQ state A, C, D while RSP is weaker than SPY or SPY weaker than QQQ;
50% core in E/F while SPY or RSP is A-D; each QQQ shift waits up to 5 sessions for SPY or RSP.
Pass: Sharpe +0.01 on 2015-26, both halves, 2004-15 proxy and one day late; worst drop not 0.3 points deeper; then a case list (a pass on 1-3 cases is luck).
RSP from 2003-05 (Yahoo, split-adjusted closes, `rsp_yahoo.csv`), so nothing before 2004-03 is read.
