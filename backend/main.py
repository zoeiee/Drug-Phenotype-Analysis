"""Local, read-only BBBC021 workbench. Run from repository root."""

import json
from pathlib import Path
from typing import Literal

import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from src.baselines.retrieval import search
from src.profiling.profiles import base, config, profile

app = FastAPI(title="PhenoAtlas · BBBC021", version=config["version"])
out = Path("outputs")


def read(name):
    return json.loads((out / f"{name}.json").read_text())


def records(d):
    return json.loads(d.to_json(orient="records", double_precision=14))


def must(ok):
    if not ok:
        raise HTTPException(404, "Observation unavailable for this panel")


def csv(d, name):
    return Response(
        d.to_csv(index=False),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{name}.csv"'},
    )


obs = pd.read_csv("data/metadata/analysis.csv")
inventory = pd.read_csv("data/metadata/inventory.csv")
metadata = obs.drop(columns=["DNA", "Actin", "Tubulin"])
fields = set(obs.field)
tids = set(obs.tid)
controls = set(obs[obs.compound == "DMSO"].tid)
raw, features = profile("Raw")
doses = pd.read_csv(out / "concentration.csv")
weights = pd.read_csv(out / "contributions.csv")
metrics = pd.read_csv(out / "metrics.csv")
coords = pd.read_csv(out / "Vehicle_map.csv")
Rep = Literal["Raw", "Vehicle", "PCA", "CNN", "Fusion", "Published", "Published DMSO", "Control AE"]
Metric = Literal["Cosine", "Correlation", "Euclidean"]


class Match(BaseModel):
    tid: str
    compound: str
    dose: float
    moa: str
    batches: str
    wells: int
    score: float


class Result(BaseModel):
    status: str
    inferred: str | None
    matches: list[Match]
    margin: float | None = None
    threshold: float | None = None
    candidates: int = 0


@app.get("/api/overview")
def overview() -> dict:
    return dict(
        quality=read("quality"),
        config=config,
        observations=records(metadata),
        features=features,
        projection=read("Vehicle_projection"),
    )


@app.get("/api/compounds/{cid}")
def compound(cid: str) -> list[dict]:
    d = inventory[inventory.cid == cid]
    must(len(d))
    return records(
        d[["cid", "compound", "dose", "tid", "moa"]]
        .drop_duplicates()
        .sort_values("dose")
        .assign(in_panel=lambda a: a.tid.isin(tids))
    )


@app.get("/api/treatments/{tid}")
def treatment(tid: str) -> dict:
    must(tid in tids)
    data = {}
    for tag in ["Vehicle", "Raw", "CNN", "Published"]:
        t = pd.read_parquet(base / f"{tag}.parquet")
        data[tag] = records(t[t.tid == tid])[0]
    wells = pd.read_parquet(base / "Raw_wells.parquet")
    return dict(
        profiles=data,
        wells=records(wells[wells.tid == tid]),
        fields=records(metadata[metadata.tid == tid]),
        contributions=records(weights[weights.tid == tid]),
    )


@app.get("/api/images/{field}/{channel}")
def channel_image(field: str, channel: Literal["DNA", "Actin", "Tubulin"]):
    must(field in fields)
    path = out / "display" / f"{field}_{channel}.png"
    must(path.is_file())
    return FileResponse(path, media_type="image/png")


@app.get("/api/embeddings")
def embeddings() -> list[dict]:
    return records(coords)


@app.get("/api/similarity/{tid}", response_model=Result)
@app.get("/api/inference/{tid}", response_model=Result)
def neighbors(
    tid: str,
    representation: Rep = "Published",
    metric: Metric = "Cosine",
    strict: bool = False,
    exclude: bool = True,
    k: int = Query(5, ge=1, le=30),
):
    must(tid in tids - controls)
    return search(representation, tid, metric, strict, exclude, k)


@app.get("/api/concentrations/{cid}")
def concentrations(cid: str) -> list[dict]:
    d = doses[doses.tid.str.startswith(cid + "_")]
    must(len(d))
    return records(d)


@app.get("/api/benchmarks")
def benchmark() -> dict:
    return dict(
        metrics=records(metrics),
        matrices=read("matrices"),
        times=read("times"),
        encoder=read("encoder"),
    )


@app.get("/api/methodology")
def methodology() -> dict:
    return dict(
        pairs=records(pd.read_csv(out / "pairs.csv")),
        repeats=records(pd.read_csv(out / "repeats.csv")),
        sources=records(pd.read_csv("data/metadata/source_manifest.csv")),
        methods=Path("docs/features.md").read_text(),
        provenance=Path("docs/data_sources.md").read_text(),
    )


@app.get("/api/export/{kind}")
def export(
    kind: Literal[
        "wells",
        "treatments",
        "metadata",
        "metrics",
        "predictions",
        "concentration",
        "config",
        "similarity",
        "coefficients",
        "manifest",
    ],
    tid: str = "",
    representation: Rep = "Published",
    metric: Metric = "Cosine",
    strict: bool = False,
    exclude: bool = True,
    k: int = Query(5, ge=1, le=30),
):
    if kind == "config":
        return FileResponse("configs/study.json", filename="study.json")
    if kind == "similarity":
        must(tid in tids - controls)
        res = search(representation, tid, metric, strict, exclude, k)
        d = pd.DataFrame(res["matches"]).assign(
            query=tid,
            metric=metric,
            representation=representation,
            exclude_compound=exclude,
            exclude_batch=strict,
            status=res["status"],
        )
        return csv(d, kind)
    if kind in ["wells", "treatments"]:
        if representation in ["PCA", "Fusion"]:
            raise HTTPException(422, "This transformation is specific to each fold")
        return csv(
            pd.read_parquet(
                base / (representation + ("_wells" if kind == "wells" else "") + ".parquet")
            ),
            kind,
        )
    file = {
        "metadata": Path("data/metadata/analysis.csv"),
        "manifest": Path("data/metadata/image_manifest.csv"),
        "coefficients": out / "contributions.csv",
    }.get(kind, out / f"{kind}.csv")
    return FileResponse(file, filename=kind + ".csv")


if Path("frontend/dist").exists():
    app.mount("/", StaticFiles(directory="frontend/dist", html=True), name="app")
