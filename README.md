# Elastic scaling and load balancing experiment

Experiment code and raw results for my final report in *Introduction to Cloud Computing*
(NUIST, Topic 7: elastic scaling and load balancing, December 2026).

A CPU-heavy Python web service runs in Docker containers ("instances", 1 CPU and 128 MB each)
behind an nginx round-robin load balancer. A small threshold-based auto-scaler adds or removes
instances from their CPU use, and the [hey](https://github.com/rakyll/hey) load generator
creates the traffic.

```
hey (load generator) ──> nginx (round-robin) ──> app-1 … app-N (1 vCPU each)
                                       ▲
autoscaler.py ── reads docker stats ───┘  changes N with docker compose --scale, reloads nginx
```

## Requirements

- Linux with Docker Engine 24 or newer and the Docker Compose v2 plugin
  (tested: Debian 13, Docker 26.1.5, Compose 2.26.1, cgroup v2)
- Python 3.9+ on the host (standard library only) for `autoscaler.py` and `analyze_bench.py`
- At least 4 CPU cores and about 1 GB of free RAM
- Internet access the first time, to pull `python:3.12-slim`, `nginx:1.27-alpine` and `williamyeh/hey`
- Optional, only to redraw the figures: `pip install matplotlib pillow`

If your user is not in the `docker` group, run the scripts with `sudo`.

## How to run

```bash
docker compose build                 # build the app image
docker compose up -d                 # start nginx + 1 app instance
curl http://127.0.0.1:8080/work      # answers with the container name and a hash

./demo_short.sh                      # ~6 min demo: round-robin check, 1 vs 4 instances, short auto-scaling run
./bench.sh                           # Experiment 1: 1-4 instances x 5/20/50/100 users x 5 reps (~35 min)
python3 analyze_bench.py             # -> results/bench_runs.csv, results/bench_summary.csv
./autoscale_test.sh                  # Experiment 2: low-high-low load, fixed 1 instance vs auto-scaler (~12 min)

docker compose down                  # clean up
```

Redraw the figures from the raw results:

```bash
cd figures
python3 fig_bench.py && python3 fig_autoscale.py && python3 fig_extra.py
```

## Files

| Path | What it is |
|---|---|
| `app/` | the web service (`/work` does 10,000 rounds of SHA-256, `/health`) and its Dockerfile |
| `nginx/nginx.conf` | round-robin load balancer; Docker DNS gives it every `app` replica |
| `docker-compose.yml` | the app (1 CPU, 128 MB per instance) and nginx on 127.0.0.1:8080 |
| `autoscaler.py` | threshold scaler: +1 if CPU > 70 % for 2 samples, −1 if < 25 % for 4 samples, 20 s cool-down, 1–4 instances |
| `bench.sh`, `analyze_bench.py` | Experiment 1 (fixed instance counts) and its summary |
| `autoscale_test.sh` | Experiment 2 (step load 4 → 40 → 4 users, 2 req/s per user) |
| `demo_short.sh` | short demo used for the terminal screenshots in the report |
| `results/` | raw output: hey reports, per-request CSVs, docker stats, CPU clock logs |
| `results/discarded/` | early runs not used in the report, with the reason in its README |
| `figures/` | scripts that draw the report figures from `results/`, and the PNGs |

## Expected results

Numbers from my laptop (Intel i7-8650U, 4 cores, on battery with the CPU clock near 900 MHz).
Your absolute numbers will differ with the CPU speed; the shape of the results should not.

Experiment 1, 20 concurrent users (median of 5 runs):

| Instances | Throughput (req/s) | Avg response time (ms) | Speed-up |
|---|---|---|---|
| 1 | 28.0 | 706 | 1.00× |
| 2 | 57.6 | 344 | 2.06× |
| 3 | 75.2 | 263 | 2.69× |
| 4 | 93.8 | 211 | 3.35× |

Experiment 2, busy phase (40 users, 80 req/s offered):

| | A: fixed 1 instance | B: auto-scaling |
|---|---|---|
| Instances | 1 | 1 → 4 → 1 |
| Avg / p95 response time | 1636 / 3144 ms | 455 / 1304 ms |
| Requests served (0–330 s) | 5,076 | 11,374 |
| Failed requests | 0 | 0 |
| Cost (instance-seconds, 0–330 s) | 330 | 875 |

In run B the first scale-out came about 22 s after the load jumped, and scaling back to one
instance took about 2 minutes.

The short demo (`demo_short.sh`, `results/demo/`) was run again on 3 December 2026 and shows the same
pattern; see `results/demo/README.md` for its numbers and conditions.

## Notes

- Everything runs on one machine, so instances share the same CPU cores with nginx and hey.
- Laptops change their CPU clock by themselves. The bench and autoscale scripts log the clock
  (`*.freq`, `cpu_clock.log`); runs with a clearly higher clock were left out of the medians.
- Cost is measured in instance-seconds (running instances × time), not real money.
