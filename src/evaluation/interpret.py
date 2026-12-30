import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics.pairwise import cosine_similarity

from src.baselines.retrieval import eligible, search, transform
from src.profiling.profiles import profile


def analyze():
    d, cols = profile("Vehicle")
    raw, _ = profile("Raw")
    deep, dc = profile("CNN")
    assert d.tid.equals(raw.tid) and d.tid.equals(deep.tid)
    rows = []
    weights = []
    for name, g in d.groupby("compound"):
        low = g.dose.idxmin()
        tr = eligible(d, low)
        x, y = transform([d[cols].values], tr, g.index, "Vehicle")
        m = LogisticRegression(alpha=10, max_iter=2000, class_weight="balanced").fit(
            x, d.iloc[tr].moa
        )
        for j, i in enumerate(g.index):
            top = m.predict(y[j : j + 1])[0]
            contrib = m.coef_[list(m.classes_).index(top)] * y[j]
            for k in np.argsort(-abs(contrib))[:6]:
                weights.append(
                    dict(tid=d.tid[i], prediction=top, feature=cols[k], contribution=contrib[k])
                )
            row = d.iloc[i]
            ref = search("Vehicle", row.tid, k=1)
            rows.append(
                dict(
                    tid=row.tid,
                    compound=name,
                    dose=row.dose,
                    wells=row.wells,
                    distance=np.linalg.norm(row[cols].to_numpy(float)),
                    similarity=cosine_similarity(d.loc[[i], cols], d.loc[[low], cols])[0, 0],
                    embedding=cosine_similarity(deep.loc[[i], dc], deep.loc[[low], dc])[0, 0],
                    nearest=ref["inferred"],
                    score=ref["matches"][0]["score"],
                    **raw.loc[i, cols].to_dict(),
                )
            )
    pd.DataFrame(rows).sort_values(["compound", "dose"]).to_csv(
        "outputs/concentration.csv", index=False
    )
    pd.DataFrame(weights).to_csv("outputs/contributions.csv", index=False)


if __name__ == "__main__":
    analyze()
