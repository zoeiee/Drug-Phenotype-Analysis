import json
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, f1_score
from sklearn.svm import SVC

from src.baselines.retrieval import eligible, inputs, rank, scores, transform
from src.profiling.profiles import config


def retrieval(labels, truth):
    hits = labels == truth
    ranks = np.flatnonzero(hits) + 1
    return dict(
        top3=int(hits[:3].any()),
        top5=int(hits[:5].any()),
        rr=1 / ranks[0] if len(ranks) else 0,
        ap=np.mean(np.arange(1, len(ranks) + 1) / ranks) if len(ranks) else 0,
    )


def evaluate(tag, strict=False, full=False):
    d, blocks = inputs(tag)
    groups = defaultdict(list)
    for i in d.index:
        groups[tuple(eligible(d, i, strict))].append(i)
    records = []
    for refs, te in groups.items():
        tr = np.asarray(refs, dtype=int)
        if not len(tr):
            continue
        assert not set(d.iloc[te].cid) & set(d.iloc[tr].cid)
        x, y = transform(blocks, tr, te, tag)
        labels = d.iloc[tr].moa.to_numpy()
        majority = Counter(labels).most_common(1)[0][0]
        predictions = {}
        if full:
            for name, m in [
                ("Logistic", LogisticRegression(alpha=10, max_iter=2000, class_weight="balanced")),
                ("SVM", SVC(C=1, class_weight="balanced")),
                (
                    "Forest",
                    RandomForestClassifier(
                        n_estimators=80, random_state=21, class_weight="balanced"
                    ),
                ),
            ]:
                predictions[name] = (
                    m.fit(x, labels).predict(y) if len(set(labels)) > 1 else [majority] * len(te)
                )
        pred = {m: scores(x, y, m) for m in ["Cosine", "Euclidean", "Correlation"]}
        for j, i in enumerate(te):
            q = d.iloc[i]
            base = dict(
                representation=tag,
                protocol="NSCB" if strict else "NSC",
                tid=q.tid,
                compound=q.compound,
                truth=q.moa,
                candidates=len(tr),
                classes=len(set(labels)),
                positive=int(sum(labels == q.moa)),
                chance=np.mean(labels == q.moa),
            )
            records.append(dict(**base, method="Majority", prediction=majority))
            for method, v in pred.items():
                order = rank(v[j])
                hits = labels[order]
                records.append(
                    dict(
                        **base,
                        method=method,
                        prediction=hits[0],
                        reference=d.iloc[tr[order[0]]].tid,
                        score=v[j, order[0]],
                        **retrieval(hits, q.moa),
                    )
                )
                if method == "Cosine" and full:
                    records.append(
                        dict(
                            **base, method="3-NN", prediction=Counter(hits[:3]).most_common(1)[0][0]
                        )
                    )
            for method, arr in predictions.items():
                records.append(dict(**base, method=method, prediction=arr[j]))
    return records


def summarize(p, n):
    rows = []
    matrices = {}
    for (tag, prot, m), g in p.groupby(["representation", "protocol", "method"], sort=False):
        labels = sorted(p.truth.unique())
        cm = confusion_matrix(g.truth, g.prediction, labels=labels)
        recall = cm.diagonal() / np.maximum(1, cm.sum(1))
        matrices["|".join([tag, prot, m])] = dict(
            labels=labels, counts=cm.tolist(), recall=recall.tolist()
        )
        cp = g.groupby("compound").hit.mean().values
        boot = np.random.default_rng(21).choice(cp, (config["bootstrap"], len(cp))).mean(1)
        row = dict(
            representation=tag,
            protocol=prot,
            method=m,
            queries=len(g),
            total=n,
            compounds=len(cp),
            classes=g.truth.nunique(),
            supported_classes=g[g.positive > 0].truth.nunique(),
            positives=int((g.positive > 0).sum()),
            candidates=g.candidates.mean(),
            accuracy=g.hit.mean(),
            macro=f1_score(g.truth, g.prediction, average="macro", zero_division=0),
            balanced=recall[cm.sum(1) > 0].mean(),
            compound_mean=cp.mean(),
            median=np.median(cp),
            sd=cp.std(),
            low=np.quantile(boot, 0.025),
            high=np.quantile(boot, 0.975),
        )
        if g.rr.notna().any():
            row.update(
                top3=g.top3.mean(),
                top5=g.top5.mean(),
                mrr=g.rr.mean(),
                map=g.ap.mean(),
                enrichment=g.hit.mean() / g.chance.mean(),
            )
        rows.append(row)
    return pd.DataFrame(rows), matrices


def run(full):
    tags = ["Raw", "Vehicle"]
    if Path("data/profiles/Published.parquet").exists():
        tags += ["Published", "Published DMSO"]
    if full:
        tags += ["PCA", "CNN", "CNN mean", "Control AE", "Fusion"] + [
            prefix + s
            for prefix in ["Channels ", "CNN "]
            for s in ["DNA", "Actin", "Tubulin", "DNA Actin", "DNA Tubulin", "Actin Tubulin"]
        ]
    pred = []
    timing = {}
    for tag in tags:
        before = time.perf_counter()
        for strict in [False, True]:
            pred.extend(evaluate(tag, strict, full and not tag.startswith(("Channels", "CNN "))))
        timing[tag] = time.perf_counter() - before
        print(tag, round(timing[tag], 2), flush=True)
    p = pd.DataFrame(pred)
    p["hit"] = (p.truth == p.prediction).astype(int)
    d, _ = inputs("Raw")
    table, cm = summarize(p, len(d))
    prefix = "outputs/" + ("" if full else "phase1_")
    p.to_csv(prefix + "predictions.csv", index=False)
    table.to_csv(prefix + "metrics.csv", index=False)
    Path(prefix + "matrices.json").write_text(json.dumps(cm))
    Path(prefix + "times.json").write_text(json.dumps(timing))
    Path("data/splits").mkdir(exist_ok=True, parents=True)
    d[["tid", "cid", "compound", "batches"]].to_csv("data/splits/held_out.csv", index=False)
    print(
        table.query("method=='Cosine'")[
            ["representation", "protocol", "queries", "positives", "accuracy", "macro", "top3"]
        ]
        .round(3)
        .to_string(index=False)
    )


if __name__ == "__main__":
    run("--full" in sys.argv)
