import csv, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"font.family": "DejaVu Serif", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
rows = list(csv.DictReader(open("../results/bench_summary.csv")))
R = sorted({int(r["replicas"]) for r in rows}); C = sorted({int(r["conc"]) for r in rows})
get = lambda r, c, k: float(next(x[k] for x in rows if int(x["replicas"]) == r and int(x["conc"]) == c))
styles = [("o", "-", "black"), ("s", "--", "black"), ("^", "-.", "dimgray"), ("D", ":", "black")]
# Fig 2: throughput vs instances
fig, ax = plt.subplots(figsize=(5.6, 3.3))
for (m, ls, col), c in zip(styles, C):
    med = [get(r, c, "rps_med") for r in R]
    yerr = [[m_ - get(r, c, "rps_min") for m_, r in zip(med, R)], [get(r, c, "rps_max") - m_ for m_, r in zip(med, R)]]
    ax.errorbar(R, med, yerr=yerr, marker=m, ls=ls,
                color=col, mfc="white", capsize=3, label=f"{c} concurrent users")
ax.set_xlabel("Number of app instances"); ax.set_ylabel("Throughput (req/s), median"); ax.set_xticks(R)
ax.set_ylim(bottom=0); ax.legend(frameon=False, fontsize=8); ax.grid(axis="y", lw=0.4, color="0.85")
fig.tight_layout(); fig.savefig("figs/fig2_throughput.png", dpi=220)
# Fig 3: avg response time vs concurrency
fig, ax = plt.subplots(figsize=(5.6, 3.3))
for (m, ls, col), r in zip(styles, R):
    ax.plot(C, [get(r, c, "avg_ms_med") for c in C], marker=m, ls=ls, color=col, mfc="white",
            label=f"{r} instance" + ("s" if r > 1 else ""))
ax.set_xlabel("Concurrent users"); ax.set_ylabel("Average response time (ms), median"); ax.set_xticks(C)
ax.set_ylim(bottom=0); ax.legend(frameon=False, fontsize=8); ax.grid(axis="y", lw=0.4, color="0.85")
fig.tight_layout(); fig.savefig("figs/fig3_response_time.png", dpi=220)
print("ok")
