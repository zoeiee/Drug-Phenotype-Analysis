import json
from pathlib import Path

import pandas as pd
from sklearn.decomposition import PCA
from sklearn.manifold import trustworthiness
from sklearn.preprocessing import StandardScaler
from umap import UMAP

from src.profiling.profiles import base, profile, wellkeys


def project(tag):
    d, cols = profile(tag)
    w = pd.read_parquet(base / f"{tag}_wells.parquet")
    x = StandardScaler().fit_transform(w[cols].fillna(0))
    model = PCA(2)
    xy = model.fit_transform(x)
    uv = UMAP(n_neighbors=12, min_dist=0.25, random_state=21, n_jobs=1).fit_transform(x)
    for k, v in zip(["x", "y", "u", "v"], [*xy.T, *uv.T]):
        w[k] = v
    w[wellkeys + ["x", "y", "u", "v"]].to_csv(f"outputs/{tag}_map.csv", index=False)
    paths = dict(
        variance=model.explained_variance_ratio_.tolist(),
        pca_trust=trustworthiness(x, xy),
        umap_trust=trustworthiness(x, uv),
    )
    Path(f"outputs/{tag}_projection.json").write_text(json.dumps(paths))
    print(tag, paths)


if __name__ == "__main__":
    import sys

    project(sys.argv[1] if len(sys.argv) > 1 else "Vehicle")
