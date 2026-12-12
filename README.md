# Elastic Scaling and Load Balancing Lab

A compact NUIST cloud-computing experiment that runs a CPU-bound Python HTTP service in Docker, places replicated instances behind nginx, and compares fixed-capacity runs with a threshold-based autoscaler.

**Status:** coursework and demonstration repository. It is designed for a single Linux host and is not a production orchestration system.

## Architecture

```text
hey load generator -> nginx round-robin proxy -> app replica 1..4
                                               ^
autoscaler.py -> docker stats -> docker compose --scale -> nginx reload
```

Each application replica exposes a CPU-heavy `/work` endpoint and a lightweight health response. Docker Compose limits each app replica to one CPU and 128 MiB; nginx listens on `127.0.0.1:8080`.

## Autoscaling policy

`autoscaler.py` samples replica CPU use every five seconds and averages the values reported by `docker stats`.

- Scale out by one after two consecutive samples above 70%
- Scale in by one after four consecutive samples below 25%
- Keep between one and four app replicas
- Wait 20 seconds after a scaling action
- Reload nginx after changing the replica count

The scaler writes timestamp, instance count, average CPU, and action data to CSV.

## Requirements

- Linux
- Docker Engine and the Docker Compose v2 plugin
- Python 3.9 or newer for the host-side scripts
- Internet access for the initial image pulls
- Optional: Matplotlib and Pillow to regenerate figures

The experiment uses the `python:3.12-slim`, `nginx:1.27-alpine`, and `williamyeh/hey` images. Hardware, CPU frequency scaling, Docker version, and background load will affect results.

## Run the lab

Build and start one application replica behind nginx:

```bash
docker compose build
docker compose up -d
curl http://127.0.0.1:8080/work
```

Run the short demonstration:

```bash
./demo_short.sh
```

Run the fixed-size benchmark and summarize it:

```bash
./bench.sh
python3 analyze_bench.py
```

Run the low-high-low comparison between fixed capacity and autoscaling:

```bash
./autoscale_test.sh
```

Stop and remove the Compose stack when finished:

```bash
docker compose down
```

Inspect each shell script before running it, especially on a shared Docker host.

## Figures and recorded output

The repository includes raw benchmark output, environment details, generated summaries, and plotting scripts. To regenerate the figures from the checked-in data:

```bash
cd figures
python3 fig_bench.py
python3 fig_autoscale.py
python3 fig_extra.py
```

`results/discarded/` contains early runs that were excluded from the report, with the reason documented separately. Treat the recorded numbers as observations from the original machine, not portable performance guarantees.

## Repository map

```text
app/server.py             CPU-bound HTTP service
app/Dockerfile            Application image
nginx/nginx.conf          Round-robin reverse proxy
docker-compose.yml        Resource limits and local port mapping
autoscaler.py             Threshold scaler
bench.sh                  Fixed replica-count benchmark
autoscale_test.sh         Fixed-versus-autoscaling experiment
demo_short.sh             Short demonstration
analyze_bench.py          Benchmark summarization
figures/                  Plotting and terminal-figure scripts
results/                  Raw and summarized experiment output
```

## Scope and limitations

- All replicas, nginx, the load generator, and the scaler share one machine.
- Scaling uses Docker Compose and an nginx reload rather than a cloud control plane.
- CPU percentage is the only scaling signal.
- There is no distributed scheduler, health-based replacement, persistent service discovery, or production failover.
- The repository has no automated test suite or CI workflow.

## License

No license file is included. Public repository visibility does not grant an open-source license by itself.
