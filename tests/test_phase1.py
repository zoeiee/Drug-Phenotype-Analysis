import numpy as np
import pandas as pd
import pytest

from src.baselines.retrieval import eligible, scores, transform
from src.data.audit import audit
from src.evaluation.benchmark import retrieval
from src.image_processing.measure import read
from src.profiling.profiles import normalize, profile


def test_coverage_and_units():
    audit()
    d = pd.read_csv("data/metadata/analysis.csv")
    assert d.field.is_unique and d.tid.nunique() == 104
    assert (d.compound.eq("DMSO") == d.dose.eq(0)).all()
    m = pd.read_csv("data/raw/BBBC021_v1_moa.csv").rename(columns={"concentration": "dose"})
    q = d.merge(m, on=["compound", "dose"], validate="m:1")
    assert len(q) == len(d) and q.moa_x.equals(q.moa_y)


def test_tiffs():
    a = pd.read_csv("data/metadata/image_manifest.csv")
    assert (a.groupby("field").channel.nunique() == 3).all()
    assert (a.low < a.high).all()
    for r in a.itertuples():
        assert (
            f"{r.well.split('_')[-1]}_s{r.site}_w"
            + dict(DNA="1", Actin="4", Tubulin="2")[r.channel]
            in r.source
        )
    row = a.iloc[0]
    x = read(f"data/images/{row.field}_{row.channel}.tif")
    assert x.dtype == np.uint16 and x.max() == row.high


def test_profiles():
    w = pd.read_parquet("data/profiles/Raw_wells.parquet")
    d = pd.read_parquet("data/features/fields.parquet")
    t, c = profile("Raw")
    assert all(k.startswith(("DNA_", "Actin_", "Tubulin_")) for k in c)
    assert w.well.is_unique and t.tid.nunique() == 103
    assert np.allclose(w.DNA_mean, d.groupby("well").DNA_mean.median().loc[w.well])
    assert np.allclose(t.DNA_mean, w.groupby("tid").DNA_mean.median().loc[t.tid])
    z = normalize(w, c)
    assert np.isfinite(z[c]).all().all()
    with pytest.raises(ValueError):
        normalize(w[w.compound != "DMSO"], c)
    assert set(z.well) == set(pd.read_csv("data/metadata/analysis.csv").well)


def test_groups():
    d, c = profile("Raw")
    child = pd.read_csv("data/metadata/analysis.csv")
    for i, q in d.iterrows():
        for strict in [True, False]:
            train = d.iloc[eligible(d, i, strict)]
            assert q.cid not in set(train.cid)
            a = child[child.tid.isin(train.tid)]
            b = child[child.cid == q.cid]
            for col in ["field", "well", "tid"]:
                assert set(a[col]).isdisjoint(b[col])
            if strict:
                assert set(a.batch).isdisjoint(set(q.batches.split("|")))
    assert not len(eligible(d.iloc[[0]].reset_index(drop=True), 0))


def test_fit_and_rank():
    d, c = profile("Vehicle")
    arr = d[c].to_numpy()
    tr = eligible(d, 0)
    for tag in ["Raw", "PCA"]:
        x = arr.copy()
        a, _ = transform([x], tr, [0], tag)
        x[0] += 999
        b, _ = transform([x], tr, [0], tag)
        assert np.allclose(a, b) and np.abs(a.mean(0)).max() < 1e-6
    assert scores(arr[:1], arr[:1], "Cosine")[0, 0] == pytest.approx(1)
    assert retrieval(np.array(["a", "b", "b"]), "b")["ap"] == pytest.approx((0.5 + 2 / 3) / 2)
    assert retrieval(np.array(["a"]), "b")["rr"] == 0
