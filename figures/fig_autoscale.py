import csv, glob, os, re, statistics as st, json, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"font.family": "DejaVu Serif", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
D = "../results/autoscale"
def load(label, monfile):
    t0 = float(open(f"{D}/{label}_phases.txt").readline().split()[0])
    reqs = []  # (abs time since t0, rt_s, status, phase_conc)
    for f in sorted(glob.glob(f"{D}/{label}_c*_*.csv")):
        c, start = map(int, re.search(r"_c(\d+)_(\d+)\.csv", f).groups())
        for row in csv.DictReader(open(f)):
            reqs.append((start - t0 + float(row["offset"]), float(row["response-time"]), int(row["status-code"]), c))
    mon = [dict(t=float(r["epoch"]) - t0, n=int(r["instances"]), cpu=float(r["avg_cpu"]), action=r["action"])
           for r in csv.DictReader(open(f"{D}/{monfile}"))]
    return t0, reqs, mon
out = {}
data = {}
for label, mon in [("A_static", "A_static_monitor.csv"), ("B_auto", "B_auto_scaler.csv")]:
    t0, reqs, m = load(label, mon); data[label] = (reqs, m)
    end = max(r[0] for r in reqs)
    s = {}
    for name, lo, hi in [("low1", 0, 60), ("high", 60, 210), ("low2", 210, 330), ("all", 0, 330)]:
        rr = [r for r in reqs if lo <= r[0] < hi]
        rts = sorted(r[1] for r in rr)
        s[name] = dict(n=len(rr), rps=len(rr) / (hi - lo), avg_ms=1000 * st.mean(rts),
                       p95_ms=1000 * rts[int(0.95 * len(rts)) - 1], non200=sum(1 for r in rr if r[2] != 200))
    ms = [x for x in m if x["t"] <= 330]
    inst_sec = sum(ms[i]["n"] * (ms[i + 1]["t"] - ms[i]["t"]) for i in range(len(ms) - 1))
    inst_sec += ms[-1]["n"] * max(0, 330 - ms[-1]["t"])
    inst_sec += ms[0]["n"] * max(0, ms[0]["t"])
    s["instance_seconds"] = inst_sec; s["max_instances"] = max(x["n"] for x in ms)
    s["actions"] = [(round(x["t"], 1), x["action"], x["cpu"]) for x in m if x["action"]]
    out[label] = s
json.dump(out, open("../results/autoscale_summary.json", "w"), indent=1)
print(json.dumps(out, indent=1))
# timeline figure
fig, axs = plt.subplots(3, 1, figsize=(6.0, 5.6), sharex=True)
sty = {"A_static": dict(color="0.55", ls="--", label="A: fixed 1 instance"), "B_auto": dict(color="black", ls="-", label="B: auto-scaling on")}
for label, (reqs, m) in data.items():
    ts, ns = [], []
    for x in m:
        ts.append(x["t"]); ns.append(x["n"])
        if x["action"]:  # the new instance count is in place right after the action
            ts.append(x["t"] + 1); ns.append(int(x["action"].split("->")[1]))
    axs[0].step(ts, ns, where="post", **sty[label])
    axs[1].plot([x["t"] for x in m], [x["cpu"] for x in m], **sty[label])
    bins = {}
    for r in reqs: bins.setdefault(int(r[0] // 10), []).append(r[1])
    ks = sorted(k for k in bins if k * 10 < 330)
    axs[2].plot([k * 10 + 5 for k in ks], [1000 * st.mean(bins[k]) for k in ks], **sty[label])
for x in [(label, a) for label in data for a in out[label]["actions"]]:
    pass
for a in out["B_auto"]["actions"]:
    for ax in axs: ax.axvline(a[0], color="black", lw=0.5, ls=":")
for ax in axs:
    ax.axvspan(60, 210, color="0.93", zorder=0)
axs[0].set_ylabel("Instances"); axs[0].set_yticks([1, 2, 3, 4]); axs[0].set_ylim(0.5, 4.5)
axs[1].set_ylabel("Avg CPU per\ninstance (%)"); axs[1].axhline(70, color="black", lw=0.6, ls="-."); axs[1].axhline(25, color="black", lw=0.6, ls="-.")
axs[1].text(3, 73, "scale-out threshold 70%", fontsize=7); axs[1].text(3, 28, "scale-in threshold 25%", fontsize=7)
axs[2].set_ylabel("Avg response\ntime (ms)"); axs[2].set_xlabel("Time since start of test (s)")
axs[0].legend(frameon=False, fontsize=8, loc="upper right")
axs[0].text(135, 4.25, "high load phase (40 users)", ha="center", fontsize=7.5)
axs[2].set_xlim(0, 345)
fig.tight_layout(); fig.savefig("figs/fig4_autoscale_timeline.png", dpi=220)
