# Remember the state the run traded on? (2026-12-31, owner "yes, test remembering the state the run traded on") - written before the run
Live: each 3:50 run rebuilds the 1%-buffer state (50/200 and 20/100) from past CLOSES plus today's 3:50 price, so a run that crossed the line when the close did not starts the next day uncrossed.
Test: the buffer state is carried from the previous RUN instead (averages still use closes). No 3:50 prices exist before autumn 2026, so they are simulated: close x exp(-e), with e drawn from the
run-to-close moves of the real runs, scaled to each day's volatility; 40 paths, both designs on the same path, current live rules. Read: Sharpe / return / worst drop differences and share of paths better,
2001-10, 2010-15, 2015-20, 2021-26; round trips undone next day; state changes a year. Then the real runs since autumn. Adopt only if not worse in any window on average and clearly fewer round trips.
