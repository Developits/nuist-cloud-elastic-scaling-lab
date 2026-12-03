#!/usr/bin/env python3
"""A very small threshold-based auto-scaler (an "automated scaling listener").

Every INTERVAL seconds it reads the CPU use of every app container with
`docker stats`, averages it, and applies this policy:
  * scale OUT by 1 if average CPU > HIGH % for UP_SAMPLES samples in a row
  * scale IN  by 1 if average CPU < LOW  % for DOWN_SAMPLES samples in a row
  * between MIN and MAX instances, and wait COOLDOWN s after any action
After a change it reloads nginx so the load balancer sees the new instance list.
Each sample is written as one CSV line to the log file given as argument 1.
"""
import csv, subprocess, sys, time

INTERVAL, HIGH, LOW = 5, 70.0, 25.0
UP_SAMPLES, DOWN_SAMPLES = 2, 4
MIN_N, MAX_N, COOLDOWN = 1, 4, 20
COMPOSE = ["docker", "compose", "-f", "docker-compose.yml"]

def app_cpu():
    out = subprocess.run(["docker", "stats", "--no-stream", "--format",
                          "{{.Name}} {{.CPUPerc}}"], capture_output=True, text=True).stdout
    vals = [float(l.split()[1].rstrip("%")) for l in out.splitlines()
            if l.startswith("scaling-lab-app-")]
    return vals

def scale_to(n):
    subprocess.run(COMPOSE + ["up", "-d", "--no-recreate", "--scale", f"app={n}"],
                   capture_output=True)
    time.sleep(1)
    subprocess.run(COMPOSE + ["exec", "-T", "lb", "nginx", "-s", "reload"], capture_output=True)

def main(logfile, duration):
    start = time.time(); hi = lo = 0; last_action = -1e9
    with open(logfile, "w", newline="") as f:
        w = csv.writer(f); w.writerow(["epoch", "t", "instances", "avg_cpu", "action"])
        while time.time() - start < duration:
            vals = app_cpu(); n = len(vals); avg = sum(vals) / n if n else 0.0
            hi = hi + 1 if avg > HIGH else 0
            lo = lo + 1 if avg < LOW else 0
            action = ""
            if time.time() - last_action >= COOLDOWN:
                if hi >= UP_SAMPLES and n < MAX_N:
                    action = f"scale-out {n}->{n+1}"; scale_to(n + 1)
                elif lo >= DOWN_SAMPLES and n > MIN_N:
                    action = f"scale-in {n}->{n-1}"; scale_to(n - 1)
                if action:
                    last_action = time.time(); hi = lo = 0
            now = time.time()
            w.writerow([f"{now:.1f}", f"{now-start:.1f}", n, f"{avg:.1f}", action]); f.flush()
            print(f"{now-start:6.1f}s  n={n}  cpu={avg:5.1f}%  {action}", flush=True)
            time.sleep(max(0, INTERVAL - (time.time() - now)))

if __name__ == "__main__":
    main(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 400)
