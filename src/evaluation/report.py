"""Render aggregate results without publishing source images or ground truth."""

from pathlib import Path

import numpy as np
import pandas as pd


def render():
    t = pd.read_csv("outputs/metrics.csv")
    p = pd.read_csv("outputs/predictions.csv")
    lines = [
        "# Experimental tables",
        "",
        "Treatment metrics across 103 queries from 38 compounds. Counts include queries without positives. NSC holds out the query compound. NSCB also excludes shared weeks. Published rows use S2. Channel rows use DMSO-normalized handcrafted features. CNN channel rows mask the remaining inputs.",
        "",
    ]
    for mode in ["NSC", "NSCB"]:
        d = t[t.protocol == mode]
        lines += [
            "## " + mode,
            "",
            f"{d.positives.iloc[0]} queries have positive references across {d.supported_classes.iloc[0]} supported classes.",
            "",
            "|Cosine representation|Accuracy|Macro F1|Balanced|Hit@3|Hit@5|MRR|mAP|Enrichment|Compound accuracy [95% CI]|",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
        for r in d[d.method == "Cosine"].itertuples():
            lines.append(
                f"|{r.representation}|{r.accuracy:.1%}|{r.macro:.3f}|{r.balanced:.1%}|{r.top3:.1%}|{r.top5:.1%}|{r.mrr:.3f}|{r.map:.3f}|{r.enrichment:.2f}×|{r.compound_mean:.1%} [{r.low:.1%}, {r.high:.1%}]|"
            )
        lines += ["", "### Classification accuracy by method", ""]
        grid = d.pivot(index="representation", columns="method", values="accuracy").dropna()
        lines += ["|Profile|" + "|".join(grid.columns) + "|", "|---|" + "---:|" * len(grid.columns)]
        for label, row in grid.iterrows():
            lines.append("|" + label + "|" + "|".join(f"{v:.1%}" for v in row) + "|")
        lines += [
            "",
            "### Paired cosine changes",
            "",
            "Each entry is the first representation minus the second on matching queries. Intervals resample the 38 within-compound differences 2,000 times.",
            "",
            "|Comparison|Treatment Δ|Compound Δ [95% CI]|",
            "|---|---:|---:|",
        ]
        a = p[(p.protocol == mode) & (p.method == "Cosine")].pivot(
            index=["compound", "tid"], columns="representation", values="hit"
        )
        for left, right in [
            ("Vehicle", "Raw"),
            ("Published DMSO", "Published"),
            ("CNN", "Raw"),
            ("Fusion", "Vehicle"),
            ("Fusion", "CNN"),
            ("Fusion", "Raw"),
            ("CNN DNA Tubulin", "CNN"),
        ]:
            x = a[left] - a[right]
            q = x.groupby(level=0).mean()
            boot = np.random.default_rng(21).choice(q.values, (2000, len(q))).mean(1)
            lo, hi = np.quantile(boot, [0.025, 0.975])
            lines.append(
                f"|{left} − {right}|{x.mean():+.1%}|{q.mean():+.1%} [{lo:+.1%}, {hi:+.1%}]|"
            )
        lines += [""]
    Path("reports/tables.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    render()
