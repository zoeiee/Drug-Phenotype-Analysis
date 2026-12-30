import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from sklearn.metrics.pairwise import cosine_similarity

from src.profiling.profiles import profile

sns.set_theme(style="whitegrid", font_scale=0.83)


def run():
    fig, ax = plt.subplots(2, 2, figsize=(14, 10), layout="constrained")
    t, cols = profile("Vehicle")
    t = t.sort_values("moa").reset_index(drop=True)
    sim = cosine_similarity(t[cols])
    x = t.groupby("moa", sort=False).size()
    sns.heatmap(
        sim,
        ax=ax[0, 0],
        vmin=-1,
        vmax=1,
        cmap="vlag",
        center=0,
        xticklabels=False,
        yticklabels=False,
        cbar_kws={"label": "Cosine"},
    )
    ax[0, 0].set_yticks(x.cumsum() - x / 2, x.index, rotation=0)
    ax[0, 0].set(
        title="A   Vehicle-calibrated similarity · 103 treatments",
        xlabel="Treatments in matching class order",
    )
    a = pd.read_csv("outputs/metrics.csv")
    data = a[
        (a.method == "Cosine")
        & a.representation.isin(
            ["Raw", "Vehicle", "PCA", "CNN", "Fusion", "Control AE", "Published", "Published DMSO"]
        )
    ]
    sns.barplot(
        data=data,
        y="representation",
        x="accuracy",
        hue="protocol",
        palette=["#265674", "#3e9787"],
        ax=ax[0, 1],
    )
    ax[0, 1].set(
        title="B   Held-out retrieval · 103 queries, 38 compounds",
        xlim=(0, 1),
        xlabel="Top-1 agreement",
        ylabel="",
    )
    ax[0, 1].legend(title="Exclusion protocol")
    p = pd.read_csv("outputs/pairs.csv").query('method=="Vehicle"').copy()
    p["group"] += " (n=" + p.n.astype(str) + ")"
    sns.barplot(data=p, x="median", y="group", ax=ax[1, 0], color="#387f79")
    ax[1, 0].set(
        xlim=(0, 1),
        title="C   Well similarity · 128 treated wells",
        ylabel="",
        xlabel="Median cosine across dependent pairs",
    )
    w = pd.read_parquet("data/profiles/Vehicle_wells.parquet")
    sns.boxplot(
        data=w,
        x="batch",
        y="DNA_area",
        order=["Week" + str(j + 1) for j in range(10)],
        color="#91bdcb",
        ax=ax[1, 1],
    )
    ax[1, 1].set(
        title="D   Nuclear area by week · 204 wells including vehicles",
        ylabel="Deviation from plate controls (clipped)",
        xlabel="Experimental week",
    )
    ax[1, 1].tick_params(axis="x", rotation=45)
    fig.savefig("reports/analysis.png", dpi=145)


if __name__ == "__main__":
    run()
