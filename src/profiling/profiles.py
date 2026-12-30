import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity

config = json.loads(Path("configs/study.json").read_text())
base = Path("data/profiles")
ident = ["tid", "cid", "compound", "dose", "moa"]
wellkeys = ["well", "plate", "batch", "rep"] + ident


def aggregate(d, cols, level="well", pool="median"):
    if level == "well":
        assert d.groupby("well").tid.nunique().max() == 1
        return d.groupby(wellkeys, as_index=False)[cols].agg(pool)
    group = d.groupby(ident, sort=True)
    t = group[cols].agg(pool)
    t["batches"] = group.batch.apply(lambda x: "|".join(sorted(set(x))))
    t["wells"] = group.size()
    return t.reset_index()


def normalize(w, cols):
    z = w.copy()
    for plate, d in w.groupby("plate"):
        controls = d.loc[d.compound == "DMSO", cols]
        if len(controls) < 4:
            raise ValueError(f"Insufficient controls on {plate}")
        m = controls.median()
        mad = (controls - m).abs().median() * 1.4826
        scale = mad.where(mad > 1e-8, controls.std())
        z.loc[d.index, cols] = ((d[cols] - m) / scale.where(scale > 1e-8)).clip(-10, 10).fillna(0)
    return z


def save(tag, w, cols):
    base.mkdir(exist_ok=True, parents=True)
    w.to_parquet(base / f"{tag}_wells.parquet", index=False)
    t = aggregate(w, cols, "treatment")
    t.to_parquet(base / f"{tag}.parquet", index=False)
    return t


def profile(tag):
    t = pd.read_parquet(base / f"{tag}.parquet")
    return t[t.compound != "DMSO"].reset_index(drop=True), [
        c for c in t if c not in ident + ["batches", "wells"]
    ]


def pairs(w, c):
    w = w[w.compound != "DMSO"].reset_index(drop=True)
    sim = cosine_similarity(w[c].fillna(0))
    a, b = np.triu_indices(len(w), 1)

    def eq(k):
        return w[k].values[a] == w[k].values[b]

    masks = {
        "same treatment": eq("tid"),
        "cross-week repeat": eq("tid") & ~eq("batch"),
        "other dose": eq("compound") & ~eq("tid"),
        "same mechanism": ~eq("compound") & eq("moa"),
        "other mechanism": ~eq("moa"),
        "different mechanism, same plate": ~eq("moa") & eq("plate"),
        "different mechanism, same week": ~eq("moa") & eq("batch"),
        "different mechanism, other week": ~eq("moa") & ~eq("batch"),
    }
    rows = []
    for label, mask in masks.items():
        if not mask.any():
            continue
        x = sim[a[mask], b[mask]]
        g = w.iloc[np.unique(np.r_[a[mask], b[mask]])]
        rows.append(
            dict(
                group=label,
                n=len(x),
                wells=len(g),
                compounds=g.cid.nunique(),
                treatments=g.tid.nunique(),
                median=np.median(x),
                mean=x.mean(),
            )
        )
    return rows


def build():
    d = pd.read_parquet("data/features/fields.parquet")
    c = list(d.columns[d.columns.get_loc("Tubulin") + 1 :])
    assert all(x.split("_")[0] in ["DNA", "Actin", "Tubulin"] for x in c)
    all_w = aggregate(d, c)
    all_z = normalize(all_w, c)
    pd.DataFrame(pairs(all_z, c)).to_csv("outputs/repeats.csv", index=False)
    d = d[~d.well.str.endswith("_B11") | (d.compound != "taxol")]
    w = aggregate(d, c)
    z = normalize(w, c)
    for label, frame in [("Raw", w), ("Vehicle", z)]:
        save(label, frame, c)
    pd.DataFrame(
        [dict(method=k, **p) for k, v in [("Raw", w), ("Vehicle", z)] for p in pairs(v, c)]
    ).to_csv("outputs/pairs.csv", index=False)
    print(len(c), len(d), len(w), w.tid.nunique(), w.plate.nunique(), w.batch.nunique())


if __name__ == "__main__":
    build()
