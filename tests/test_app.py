import numpy as np
import pandas as pd
from fastapi.testclient import TestClient

from backend.main import app, metrics, obs
from src.baselines.retrieval import eligible, inputs
from src.profiling.profiles import profile

api = TestClient(app)


def test_api():
    q = obs[obs.moa != "DMSO"].iloc[0]
    for endpoint in [
        "overview",
        "methodology",
        "benchmarks",
        "embeddings",
        "compounds/" + q.cid,
        "concentrations/" + q.cid,
        "treatments/" + q.tid,
        "inference/" + q.tid,
    ]:
        assert api.get("/api/" + endpoint).status_code == 200
    assert api.get("/api/images/" + q.field + "/DNA").content.startswith(b"\x89PNG")
    for url in [
        "images/bad/DNA",
        "images/" + q.field + "/unknown",
        "compounds/bad",
        "similarity/" + q.tid + "?k=0",
        "similarity/" + q.tid + "?representation=bad",
        "export/unknown",
        "treatments/unknown",
        "similarity/" + obs[obs.moa == "DMSO"].tid.iloc[0],
    ]:
        assert api.get("/api/" + url).status_code in (404, 422)


def test_exports():
    import io

    for kind in [
        "wells",
        "treatments",
        "metadata",
        "metrics",
        "predictions",
        "config",
        "concentration",
        "coefficients",
        "manifest",
    ]:
        assert api.get("/api/export/" + kind).status_code == 200
    assert len(pd.read_csv(io.BytesIO(api.get("/api/export/metrics").content))) == len(metrics)


def test_embeddings():
    d = pd.read_parquet("data/features/CNN.parquet")
    assert d.field.is_unique and set(d.field) == set(obs.field)
    z = d.filter(regex="^E[0-9]+$")
    assert z.shape == (228, 512) and np.isfinite(z.values).all()
    for tag in metrics.representation.unique():
        meta, x = inputs(tag)
        assert meta.tid.equals(profile("Raw")[0].tid)
        assert len(meta) == 103
        for i in meta.index:
            refs = meta.iloc[eligible(meta, i, True)]
            assert meta.cid[i] not in set(refs.cid)
            assert set(meta.batches[i].split("|")).isdisjoint("|".join(refs.batches).split("|"))


def test_references_and_results():
    import io

    pred = pd.read_csv("outputs/predictions.csv")
    for tag in [
        "Published",
        "Vehicle",
        "Fusion",
        "PCA",
        "CNN",
        "Raw",
        "Published DMSO",
        "Control AE",
    ]:
        for mode in ["NSC", "NSCB"]:
            rows = pred[
                (pred.representation == tag) & (pred.protocol == mode) & (pred.method == "Cosine")
            ]
            row = rows.iloc[3]
            params = {"representation": tag, "strict": mode == "NSCB"}
            ans = api.get("/api/similarity/" + row.tid, params=params).json()
            assert ans["matches"][0]["tid"] == row.reference
            assert all(h["compound"] != row.compound for h in ans["matches"])
            assert np.isclose(ans["matches"][0]["score"], row.score)
            result = api.get("/api/export/similarity", params=dict(params, tid=row.tid))
            assert pd.read_csv(io.BytesIO(result.content)).tid.tolist() == [
                h["tid"] for h in ans["matches"]
            ]
    for r in api.get("/api/benchmarks").json()["metrics"]:
        g = pred[
            (pred.representation == r["representation"])
            & (pred.protocol == r["protocol"])
            & (pred.method == r["method"])
        ]
        assert len(g) == r["queries"] and np.isclose(
            (g.prediction == g.truth).mean(), r["accuracy"]
        )
        if r["top3"] is not None:
            assert np.isclose(g.top3.mean(), r["top3"])
