#!/usr/bin/env bash
# Fixed-size test: N app instances behind nginx, 4 concurrency levels, 5 repetitions.
# Order of instance counts is shuffled in every repetition so slow drifts of the laptop
# (CPU frequency, background tasks) spread over all configurations.
# Usage: sudo ./bench.sh   (writes into results/bench/)
set -u
cd "$(dirname "$0")"
OUT=results/bench; mkdir -p "$OUT"
NET=scaling-lab_default
DUR=${DUR:-15s}
CONC="5 20 50 100"
for rep in 1 2 3 4 5; do
  for r in $(shuf -e 1 2 3 4); do
    docker compose up -d --scale app=$r >/dev/null 2>&1
    sleep 2
    n=$(docker ps --filter name=scaling-lab-app- --format '{{.Names}}' | wc -l)
    if [ "$n" != "$r" ]; then echo "WARNING wanted $r instances, found $n; fixing"; \
      docker compose up -d --scale app=$r --remove-orphans >/dev/null 2>&1; sleep 3; fi
    docker compose restart lb >/dev/null 2>&1   # nginx re-reads the instance list
    sleep 4
    docker run --rm --network $NET williamyeh/hey -z 5s -c 10 http://lb/work >/dev/null  # warm-up
    for c in $CONC; do
      tag="r${r}_c${c}_rep${rep}"
      n=$(docker ps --filter name=scaling-lab-app- --format '{{.Names}}' | wc -l)
      echo "$(date +%T) running $tag (instances running: $n)"
      ( while true; do
          docker stats --no-stream --format '{{.Name}},{{.CPUPerc}},{{.MemUsage}}' \
            | grep scaling-lab | sed "s/^/$(date +%s),/"
        done ) > "$OUT/$tag.stats" &
      SP=$!
      ( while true; do
          echo "$(date +%s) $(awk '/cpu MHz/{if($4>m)m=$4} END{printf "%.0f", m}' /proc/cpuinfo)"
          sleep 2
        done ) > "$OUT/$tag.freq" &
      FP=$!
      docker run --rm --network $NET williamyeh/hey -z $DUR -c $c -t 20 http://lb/work > "$OUT/$tag.txt"
      kill $FP; pkill -P $SP; kill $SP; wait $SP 2>/dev/null
      sleep 2
    done
  done
done
echo done
