"""Generate the comparison figure from the retained numeric results."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

DIR = Path(__file__).resolve().parent
r = json.loads((DIR/"results.json").read_text())
fig, axes = plt.subplots(1, 2, figsize=(10.8, 4.6), layout="constrained")
styles = [("poly","Polynomial envelope","#146675","o"), ("plugin","Empirical positive part","#9f4c14","s"),
          ("flip","Raw negative flips","#535478","^")]
for method, label, color, marker in styles:
    rows = [x for x in r["simulation"] if x["method"]==method and x["scenario"]=="balanced"]
    axes[0].plot([x["k"] for x in rows],[100*x["mean_upper"] for x in rows],
                 label=label,color=color,marker=marker,linewidth=2)
axes[0].set(title="Controlled update with 5 points of hidden loss",
            xlabel="Repeats per version per task",xticks=[2,4,8],ylabel="Mean 95% upper limit (percentage points)")
axes[0].axhline(5, color="#333333", linestyle=":", label="Known loss")
axes[0].legend(frameon=True, facecolor="white", framealpha=1, fontsize=8, loc="center left", bbox_to_anchor=(0.01, .29))
labels = ["SWE primary","SWE reserved","SWE unchanged","Retail primary","Retail reserved","Retail unchanged"]
for j,(method,label,color,marker) in enumerate(styles):
    for i,row in enumerate(r["field"]):
        lo,hi=row["bounds"][method]
        y=i+(j-1)*.18
        axes[1].hlines(y,100*lo,100*hi,color=color,linewidth=1.5)
        axes[1].plot(hi*100,y,color=color,marker=marker,markersize=5)
axes[1].axvline(2,ls=":",color="#333333")
axes[1].text(2.3, -.33, "2-point margin", fontsize=8, color="#333333")
axes[1].set(title="Intervals on released agent outcomes",xlabel="Hidden loss (percentage points)",
            yticks=range(6),yticklabels=labels)
axes[1].invert_yaxis()
for ax in axes:
    ax.spines[["right","top"]].set_visible(False)
fig.savefig(DIR/"hidden-loss.png",dpi=165)
