#!/usr/bin/env bash
# Short demo run (about 7 minutes) used for the terminal screenshots in the report.
# It repeats small pieces of Experiments 1 and 2; the full results come from bench.sh
# and autoscale_test.sh. Every command is printed with a "$" before it, and all output
# is saved in results/demo/ exactly as it appeared.
# Usage: sudo ./demo_short.sh
set -u
cd "$(dirname "$0")"
OUT=results/demo; mkdir -p "$OUT"; rm -f "$OUT"/*
NET=scaling-lab_default
HEY="docker run --rm --network $NET williamyeh/hey"
show () { echo "\$ $*"; eval "$@"; echo; }
# log the highest CPU clock and AC power state every 2 s (the laptop changes its clock by itself)
( while true; do echo "$(date +%s) $(awk '/cpu MHz/{if($4>m)m=$4} END{printf "%.0f", m}' /proc/cpuinfo) AC=$(cat /sys/class/power_supply/AC*/online 2>/dev/null)"; sleep 2; done ) > "$OUT/cpu_clock.log" &
CLK=$!

# 1) start 4 instances behind nginx and check round-robin
{
  show "docker compose up -d --scale app=4 2>&1 | tail -n 6"
  show "docker compose restart lb >/dev/null 2>&1; sleep 4"
  show "docker compose ps --format 'table {{.Name}}\t{{.Image}}\t{{.Status}}'"
  show "for i in \$(seq 8); do curl -s http://127.0.0.1:8080/work; done"
} 2>&1 | tee "$OUT/1_start_and_round_robin.txt"

# 2) the same 20-user load test with 4 and with 1 instance
{
  show "$HEY -z 5s -c 10 http://lb/work >/dev/null"
  show "$HEY -z 15s -c 20 -t 20 http://lb/work | head -n 22"
} 2>&1 | tee "$OUT/2_hey_4_instances.txt"
{
  show "docker compose up -d --scale app=1 >/dev/null 2>&1; docker compose restart lb >/dev/null 2>&1; sleep 4"
  show "$HEY -z 5s -c 10 http://lb/work >/dev/null"
  show "$HEY -z 15s -c 20 -t 20 http://lb/work | head -n 22"
} 2>&1 | tee "$OUT/3_hey_1_instance.txt"

# 3) short auto-scaling run: 4 users 30 s -> 40 users 100 s -> 4 users 150 s
{
  echo "\$ python3 autoscaler.py $OUT/demo_scaler.csv 285 &   # load: 4 users 30 s, 40 users 100 s, 4 users 150 s"
  python3 autoscaler.py "$OUT/demo_scaler.csv" 285 &
  AS=$!
  for p in 4:30 40:100 4:150; do
    c=${p%%:*}; s=${p##*:}
    $HEY -z ${s}s -c $c -q 2 -t 20 http://lb/work > "$OUT/demo_hey_c${c}_${s}s.txt" &
    HP=$!
    if [ "$c" = 40 ]; then
      sleep 80
      { echo "\$ docker stats --no-stream --format 'table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}'"
        docker stats --no-stream --format 'table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}' | grep -E 'NAME|scaling-lab'
      } > "$OUT/5_docker_stats_busy.txt" 2>&1
    fi
    wait $HP
  done
  wait $AS
} 2>&1 | tee "$OUT/4_autoscaler.txt"
docker compose up -d --scale app=1 >/dev/null 2>&1
kill $CLK
echo "AC power during demo: $(cat /sys/class/power_supply/AC*/online 2>/dev/null) (0 = battery)" | tee "$OUT/power.txt"
echo done
