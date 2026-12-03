#!/usr/bin/env bash
# Step workload (low -> high -> low), run twice:
#   A) fixed 1 instance, no auto-scaler     B) auto-scaler on (1..4 instances)
# Usage: sudo ./autoscale_test.sh
set -u
cd "$(dirname "$0")"
OUT=results/autoscale; mkdir -p "$OUT"
NET=scaling-lab_default
PHASES="4:60 40:150 4:120"     # users:seconds, each user sends at most 2 req/s
run_profile () {  # $1 = label
  for p in $PHASES; do
    c=${p%%:*}; s=${p##*:}
    echo "$(date +%s) phase c=$c ${s}s" >> "$OUT/$1_phases.txt"
    docker run --rm --network $NET williamyeh/hey -z ${s}s -c $c -q 2 -t 20 -o csv http://lb/work \
      > "$OUT/$1_c${c}_$(date +%s).csv"
  done
}
reset_one () {
  docker compose up -d --scale app=1 >/dev/null 2>&1
  docker compose restart lb >/dev/null 2>&1; sleep 5
}
rm -f "$OUT"/*
# log the highest CPU clock and AC power state every 2 s during the whole test
( while true; do echo "$(date +%s) $(awk '/cpu MHz/{if($4>m)m=$4} END{printf "%.0f", m}' /proc/cpuinfo) AC=$(cat /sys/class/power_supply/AC*/online 2>/dev/null)"; sleep 2; done ) > "$OUT/cpu_clock.log" &
CLK=$!
# A) no auto-scaling, but still log instance count and CPU (monitor only)
reset_one
python3 - "$OUT/A_static_monitor.csv" 345 <<'PY' &
import sys, autoscaler
autoscaler.COOLDOWN = 1e12          # monitor only: never act
autoscaler.main(sys.argv[1], float(sys.argv[2]))
PY
MON=$!
run_profile A_static; wait $MON
sleep 10
# B) auto-scaling on
reset_one
python3 autoscaler.py "$OUT/B_auto_scaler.csv" 345 > "$OUT/B_auto_scaler.log" &
AS=$!
run_profile B_auto; wait $AS
kill $CLK
echo done
