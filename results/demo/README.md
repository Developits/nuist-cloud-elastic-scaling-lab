# Short demo re-run (3 December 2026, 11:29-11:37 China time)

Made with `sudo ./demo_short.sh` for the terminal screenshots in the report. The laptop was on
battery the whole time (AC=0 in `cpu_clock.log`). The `.txt` files are the terminal output exactly
as printed; the report figures render them to PNG without changing the text.

These numbers are **not** used in the report's tables or charts (those come from `results/bench/`
and `results/autoscale/`). They only show that the system works and behaves the same way.

| Step | Result | Highest-core clock during the step |
|---|---|---|
| 8 requests through nginx, 4 instances | each instance answered 2 (round-robin) | - |
| hey, 20 users, 15 s, 4 instances | 178.7 req/s, average 111 ms | ~1765 MHz |
| hey, 20 users, 15 s, 1 instance | 33.8 req/s, average 585 ms | ~1010 MHz |
| auto-scaler, 4 → 40 → 4 users | scale-out at ~22 s, ~47 s and ~72 s after the jump; back to 1 instance ~130 s after the drop | ~910 MHz in the busy phase |

The two hey tests ran at very different CPU clocks (the laptop boosted during the 4-instance test),
so their ratio (5.3×) is **not** a fair speed-up. This is exactly why the main experiment logs the
clock and uses medians of runs taken near 900 MHz (speed-up 3.35× at 20 users).

The auto-scaler run was close to the main run's conditions (~900 MHz) and its timing matches
Experiment 2 (first scale-out 22 s after the load jump in both runs).
