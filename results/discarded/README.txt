Discarded runs (kept for honesty, not used in the report).
bench_attempt1, bench_attempt2: per-instance speed changed a lot between repetitions (same CPU% but up to
  6x different req/s), and in attempt 2 one "1 instance" run actually had 2 app containers running.
  The new bench.sh checks the instance count, uses 5 shorter repetitions in random order, and the
  report uses the median.
autoscale_attempt1: load generator had no rate limit, so even the "low" phase (4 users) kept one
  instance at 100% CPU and the scaler scaled out immediately. The new test caps each user at 5 req/s.
autoscale_attempt2_ac_power: valid run (5 req/s per user), but it was done while the laptop was on AC power with
  a changing CPU clock, while the whole of Experiment 1 then ran on battery with the clock held near 900 MHz.
  To keep both experiments under the same conditions, Experiment 2 was repeated on battery with 2 req/s per user.
  Result of this run for reference: A (1 instance) high phase 76.7 req/s, avg 516 ms; B (auto) 178.8 req/s,
  avg 183 ms; scale-outs at 72 s, 96 s, 121 s; scale-ins at 254 s and 327 s.
