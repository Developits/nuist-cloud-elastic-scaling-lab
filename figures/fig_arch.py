import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
plt.rcParams.update({"font.family": "DejaVu Serif", "font.size": 10})
fig, ax = plt.subplots(figsize=(7.2, 3.4)); ax.set_xlim(0, 100); ax.set_ylim(0, 50); ax.axis("off")
def box(x, y, w, h, text, dashed=False, fill="white"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4", fc=fill, ec="black",
                                lw=1.1, ls="--" if dashed else "-"))
    ax.text(x + w/2, y + h/2, text, ha="center", va="center", fontsize=8.3)
def arrow(x1, y1, x2, y2, style="-|>", ls="-"):
    ax.annotate("", (x2, y2), (x1, y1), arrowprops=dict(arrowstyle=style, lw=1, ls=ls, color="black"))
ax.add_patch(plt.Rectangle((1, 1), 98, 47, fill=False, ls=":", lw=0.8))
ax.text(3, 45.5, "Laptop host: Docker Engine, one bridge network", fontsize=8.5, style="italic")
box(4, 19, 15, 9, "Load generator\n(hey container)")
box(27, 19, 18, 9, "Load balancer\n(nginx,\nround-robin)")
ys = [36, 26.5, 17, 7.5]
for i, y in enumerate(ys):
    box(58, y, 17, 6, f"App instance {i+1}\n(1 vCPU, 128 MB)", dashed=(i >= 1), fill="white" if i == 0 else "#f2f2f2")
    arrow(45.6, 23.5, 57.6, y + 3)
arrow(19.6, 23.5, 26.6, 23.5)
box(81, 19, 16, 11, "Auto-scaler\n(threshold\nrules, reads\ndocker stats)")
for y in ys: arrow(80.6, 24.5, 75.6, y + 3, ls=":")
ax.text(89, 13.5, "scale out / in\n+ reload nginx", ha="center", fontsize=8)
ax.text(66.5, 2.6, "dashed = instances added only when needed", ha="center", fontsize=8)
fig.tight_layout(); fig.savefig("figs/fig1_architecture.png", dpi=220)
