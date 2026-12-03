#!/usr/bin/env python3
"""Turn results/bench/*.txt (hey output) and *.stats (docker stats) into results/bench_summary.csv"""
import csv, glob, os, re, statistics as st
rows = {}
for f in sorted(glob.glob("results/bench/*.txt")):
    tag = os.path.basename(f)[:-4]
    r, c, rep = map(int, re.match(r"r(\d+)_c(\d+)_rep(\d+)", tag).groups())
    t = open(f).read()
    g = lambda p: float(re.search(p, t).group(1)) if re.search(p, t) else float("nan")
    ok = sum(int(n) for code, n in re.findall(r"\[(\d{3})\]\s+(\d+) responses", t) if code == "200")
    total = sum(int(n) for _, n in re.findall(r"\[(\d{3})\]\s+(\d+) responses", t))
    errs = re.search(r"Error distribution:(.*)", t, re.S)
    nerr = sum(int(n) for n in re.findall(r"\[(\d+)\]", errs.group(1))) if errs else 0
    cpu, mem, lbcpu = {}, [], []
    sf = f[:-4] + ".stats"
    for line in open(sf):
        p = line.strip().split(",")
        if len(p) < 4: continue
        _, name, c_, m_ = p[:4]
        v = float(c_.rstrip("%"))
        mm = re.match(r"([\d.]+)(\w+)", m_.split("/")[0].strip())
        mib = float(mm.group(1)) * {"KiB": 1/1024, "MiB": 1, "GiB": 1024, "B": 1/1048576}.get(mm.group(2), 1)
        if "-app-" in name:
            cpu.setdefault(name, []).append(v); mem.append(mib)
        elif "-lb-" in name: lbcpu.append(v)
    fr = [float(l.split()[1]) for l in open(f[:-4] + ".freq") if len(l.split()) > 1]
    clock = st.mean(fr) if fr else float("nan")
    per = [st.mean(v) for v in cpu.values()] if cpu else [float("nan")]
    rows[tag] = dict(replicas=r, conc=c, rep=rep, rps=g(r"Requests/sec:\s+([\d.]+)"),
        avg_ms=1000*g(r"Average:\s+([\d.]+)"), p50_ms=1000*g(r"50% in ([\d.]+)"),
        p95_ms=1000*g(r"95% in ([\d.]+)"), p99_ms=1000*g(r"99% in ([\d.]+)"),
        ok=ok, non200=total-ok, errors=nerr, app_cpu_avg=st.mean(per), app_cpu_total=sum(per),
        app_mem_mib=st.mean(mem) if mem else float("nan"), n_app_seen=len(cpu), clock_mhz=round(clock), lb_cpu=st.mean(lbcpu) if lbcpu else float("nan"))
keys = list(next(iter(rows.values())).keys())
with open("results/bench_runs.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, keys); w.writeheader(); [w.writerow(v) for v in rows.values()]
# mean over repetitions
# Runs where the CPU clock left its normal battery level (avg of the fastest core > 1200 MHz)
# are excluded from the summary; they are still listed in bench_runs.csv.
CLOCK_LIMIT = 1200
groups = {}
for v in rows.values():
    if v["clock_mhz"] > CLOCK_LIMIT: continue
    groups.setdefault((v["replicas"], v["conc"]), []).append(v)
with open("results/bench_summary.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["replicas","conc","n_reps","rps_med","rps_min","rps_max","avg_ms_med","avg_ms_min","avg_ms_max",
                "p50_ms_med","p95_ms_med","p99_ms_med","non200","errors","app_cpu_avg_med","app_cpu_total_med","app_mem_mib_med","lb_cpu_med"])
    for (r, c), vs in sorted(groups.items()):
        md = lambda k: st.median(x[k] for x in vs)
        mn = lambda k: min(x[k] for x in vs); mx = lambda k: max(x[k] for x in vs)
        w.writerow([r, c, len(vs), f"{md('rps'):.1f}", f"{mn('rps'):.1f}", f"{mx('rps'):.1f}",
                    f"{md('avg_ms'):.0f}", f"{mn('avg_ms'):.0f}", f"{mx('avg_ms'):.0f}",
                    f"{md('p50_ms'):.0f}", f"{md('p95_ms'):.0f}", f"{md('p99_ms'):.0f}", sum(x['non200'] for x in vs),
                    sum(x['errors'] for x in vs), f"{md('app_cpu_avg'):.0f}", f"{md('app_cpu_total'):.0f}",
                    f"{md('app_mem_mib'):.1f}", f"{md('lb_cpu'):.1f}"])
print(open("results/bench_summary.csv").read())
