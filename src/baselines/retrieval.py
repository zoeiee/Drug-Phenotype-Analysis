import numpy as np
from sklearn.decomposition import PCA
from sklearn.impute import SimpleImputer
from sklearn.metrics.pairwise import cosine_similarity, euclidean_distances
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler, normalize

from src.profiling.profiles import config, profile


def eligible(d, i, strict=False, exclude=True):
    q = d.iloc[i]
    mask = (d.cid != q.cid) if exclude else d.index != i
    if strict:
        invalid = set(q.batches.split("|"))
        mask = mask & d.batches.map(lambda bs: invalid.isdisjoint(bs.split("|")))
    return np.flatnonzero(mask)


def inputs(tag):
    d, c = profile("Vehicle" if tag in ("PCA", "Fusion") or tag.startswith("Channels ") else tag)
    if tag.startswith("Channels "):
        c = [x for x in c if x.split("_")[0] in tag.split()[1:]]
    blocks = [d[c].to_numpy(float)]
    if tag == "Fusion":
        deep, k = profile("CNN")
        assert deep.tid.equals(d.tid)
        blocks.append(deep[k].to_numpy(float))
    return d, blocks


def transform(blocks, tr, te, tag):
    a = []
    b = []
    for x in blocks:
        steps = [SimpleImputer(strategy="median", keep_empty_features=True), StandardScaler()]
        if tag == "PCA":
            steps.append(PCA(min(len(tr), config["pca"]), svd_solver="full"))
        pipe = make_pipeline(*steps)
        train = pipe.fit_transform(x[tr])
        test = pipe.transform(x[te])
        if len(blocks) > 1:
            train, test = normalize(train), normalize(test)
        a.append(train)
        b.append(test)
    return np.hstack(a), np.hstack(b)


def scores(x, y, metric):
    if metric == "Euclidean":
        return -euclidean_distances(y, x)
    if metric == "Correlation":
        x = x - x.mean(1, keepdims=True)
        y = y - y.mean(1, keepdims=True)
    return cosine_similarity(y, x)


def rank(values):
    return np.argsort(-values, kind="stable")


def search(tag, tid, metric="Cosine", strict=False, exclude=True, k=5):
    d, blocks = inputs(tag)
    i = d.index[d.tid == tid][0]
    tr = eligible(d, i, strict, exclude)
    if not len(tr):
        return dict(status="No eligible references", matches=[], inferred=None)
    x, y = transform(blocks, tr, [i], tag)
    v = scores(x, y, metric)[0]
    order = rank(v)
    hits = d.iloc[tr[order]].copy()
    hits["score"] = v[order]
    label = hits.iloc[0].moa
    alt = hits[hits.moa != label]
    margin = float(v.max() - alt.score.max()) if len(alt) else None
    # Relative to nearest cross-compound neighbors in this eligible library
    ref = scores(x, x, metric)
    for j, t in enumerate(tr):
        mask = d.iloc[tr].cid.to_numpy() == d.iloc[t].cid
        if strict:
            mask |= ~np.isin(tr, eligible(d, t, True))
        ref[j, mask] = -np.inf
    best = ref.max(axis=1)
    cutoff = float(np.quantile(best[np.isfinite(best)], 0.1)) if np.isfinite(best).any() else None
    status = "Closest annotation"
    if cutoff is not None and v.max() < cutoff:
        status = "Weak reference match"
    elif len(alt) == 0 or (hits.head(3).moa == label).sum() < 2 or margin < 1e-6:
        status = "Ambiguous neighborhood"
    keys = ["tid", "compound", "dose", "moa", "batches", "wells", "score"]
    return dict(
        status=status,
        threshold=cutoff,
        margin=margin,
        inferred=label,
        candidates=len(tr),
        matches=hits[keys].head(k).to_dict("records"),
    )
