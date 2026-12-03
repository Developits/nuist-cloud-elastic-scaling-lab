"""Extra figures (bar chart of speed-up, box plot of response times, stacked bar of cost).
All values come from experiment/results (same data as Tables 4-6). Prints the numbers it plots."""
import csv, glob, re, json, statistics as st, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"font.family": "DejaVu Serif", "font.size": 9, "axes.spines.top": False,
                     "axes.spines.right": False, "hatch.linewidth": 0.6})
R = "../results"
rows = list(csv.DictReader(open(f"{R}/bench_summary.csv")))
get = lambda r, c, k: float(next(x[k] for x in rows if int(x["replicas"]) == r and int(x["conc"]) == c))
info = {}

# ---- Fig 5: measured speed-up vs ideal (grouped bars) ----
C = [5, 20, 50, 100]; N = [2, 3, 4]
fig, ax = plt.subplots(figsize=(5.8, 3.0))
w = 0.2
shades = [dict(color="white", hatch="////"), dict(color="0.75"), dict(color="0.45"), dict(color="black")]
info["speedup"] = {}
for i, c in enumerate(C):
    sp = [get(n, c, "rps_med") / get(1, c, "rps_med") for n in N]
    info["speedup"][c] = [round(x, 2) for x in sp]
    xs = [n + (i - 1.5) * w for n in N]
    ax.bar(xs, sp, w * 0.92, edgecolor="black", lw=0.6, label=f"{c} users", **shades[i])
for n in N:
    ax.plot([n - 2.1 * w, n + 2.1 * w], [n, n], color="black", lw=1.0, ls="--")
ax.text(2 + 2.2 * w, 2, "ideal", va="center", fontsize=7.5)
ax.set_xticks(N); ax.set_xticklabels([f"{n} instances" for n in N])
ax.set_ylabel("Speed-up over 1 instance (×)"); ax.set_ylim(0, 4.4)
ax.grid(axis="y", lw=0.4, color="0.85"); ax.set_axisbelow(True)
ax.legend(frameon=False, fontsize=7.5, ncol=4, loc="upper left")
fig.tight_layout(); fig.savefig("figs/fig5_speedup_bars.png", dpi=220)

# ---- Experiment 2 data ----
D = f"{R}/autoscale"
def load(label, monfile):
    t0 = float(open(f"{D}/{label}_phases.txt").readline().split()[0])
    reqs = []
    for f in sorted(glob.glob(f"{D}/{label}_c*_*.csv")):
        start = int(re.search(r"_c\d+_(\d+)\.csv", f).group(1))
        for row in csv.DictReader(open(f)):
            reqs.append((start - t0 + float(row["offset"]), 1000 * float(row["response-time"])))
    mon = [(float(r["epoch"]) - t0, int(r["instances"]), r["action"]) for r in csv.DictReader(open(f"{D}/{monfile}"))]
    return reqs, mon
A = load("A_static", "A_static_monitor.csv"); B = load("B_auto", "B_auto_scaler.csv")
PH = [("Quiet\n0-60 s", 0, 60), ("Busy\n60-210 s", 60, 210), ("Quiet\n210-330 s", 210, 330)]

# ---- Fig 6: box plot of response times per phase ----
fig, ax = plt.subplots(figsize=(5.8, 3.0))
data, pos, info["box"] = [], [], {}
for i, (name, lo, hi) in enumerate(PH):
    for j, (lab, (reqs, _)) in enumerate([("A", A), ("B", B)]):
        v = sorted(t for (s, t) in reqs if lo <= s < hi)
        data.append(v); pos.append(i * 3 + j)
        q = lambda p: v[int(p * (len(v) - 1))]
        info["box"][f"{lab} {name.split()[0]} {lo}-{hi}"] = dict(n=len(v), p5=round(q(.05)), p25=round(q(.25)),
                                                                   median=round(q(.5)), p75=round(q(.75)), p95=round(q(.95)))
bp = ax.boxplot(data, positions=pos, widths=0.75, whis=(5, 95), showfliers=False, patch_artist=True,
                medianprops=dict(color="black", lw=1.4))
for k, b in enumerate(bp["boxes"]):
    b.set(facecolor="0.8" if k % 2 == 0 else "white", edgecolor="black", lw=0.8)
ax.set_yscale("log"); ax.set_yticks([50, 100, 200, 500, 1000, 2000, 5000])
ax.set_yticklabels(["50", "100", "200", "500", "1000", "2000", "5000"])
ax.set_xticks([0.5, 3.5, 6.5]); ax.set_xticklabels([p[0] for p in PH])
ax.set_ylabel("Response time per request (ms)")
ax.grid(axis="y", lw=0.4, color="0.85"); ax.set_axisbelow(True)
from matplotlib.patches import Patch
ax.legend(handles=[Patch(facecolor="0.8", edgecolor="black", label="A: fixed 1 instance"),
                   Patch(facecolor="white", edgecolor="black", label="B: auto-scaling")],
          frameon=False, fontsize=7.5, loc="upper right")
fig.tight_layout(); fig.savefig("figs/fig6_response_boxplot.png", dpi=220)

# ---- Fig 7: instance-seconds per phase (stacked horizontal bars) ----
def inst_sec(mon, lo, hi):
    # same method as autoscale_summary.json: the instance count seen at each 5 s sample holds until the next sample
    pts = [(t, n) for t, n, act in mon]
    tot = 0.0
    grid = [lo + 0.1 * k for k in range(int((hi - lo) * 10))]
    for g in grid:
        prev = [n for t, n in pts if t <= g]
        tot += 0.1 * (prev[-1] if prev else pts[0][1])
    return tot
fig, ax = plt.subplots(figsize=(5.8, 2.1))
fills = [dict(color="white"), dict(color="0.45"), dict(color="0.82")]
info["cost"] = {}
for y, (lab, (_, mon)) in zip([1, 0], [("A: fixed 1 instance", A), ("B: auto-scaling", B)]):
    left = 0
    for k, (name, lo, hi) in enumerate(PH):
        v = inst_sec(mon, lo, hi); info["cost"][f"{lab} {lo}-{hi}"] = round(v)
        ax.barh(y, v, left=left, height=0.55, edgecolor="black", lw=0.6,
                label=name.replace("\n", " ") if y == 1 else None, **fills[k])
        if v > 45: ax.text(left + v / 2, y, f"{v:.0f}", ha="center", va="center", fontsize=7.5,
                           color="white" if k == 1 else "black")
        left += v
    ax.text(left + 8, y, f"total {left:.0f}", va="center", fontsize=7.5)
ax.set_yticks([1, 0]); ax.set_yticklabels(["A: fixed\n1 instance", "B: auto-\nscaling"])
ax.set_xlabel("Instance-seconds (cost) in each phase"); ax.set_xlim(0, 1000)
ax.legend(frameon=False, fontsize=7.5, ncol=3, loc="lower center", bbox_to_anchor=(0.5, 1.0))
fig.tight_layout(); fig.savefig("figs/fig7_cost_stacked.png", dpi=220)
print(json.dumps(info, indent=1))
