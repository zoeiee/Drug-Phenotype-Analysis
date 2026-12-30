import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from src.data.acquire import images, meta, raw


def audit():
    a = pd.read_csv(meta / "inventory.csv")
    labels = pd.read_csv(raw / "BBBC021_v1_moa.csv")
    truth = pd.read_csv(raw / "GroundTruth.txt", sep="\t", names=labels.columns)
    assert len(labels.merge(truth, validate="1:1")) == len(truth) == 104
    i = pd.read_csv(raw / "idr.csv")
    d = a.drop_duplicates("well").copy()
    d["Well"] = d.well.str.split("_").str[-1].str.replace("^([A-Z])0", r"\1", regex=True)
    m = d.merge(i, left_on=["plate", "Well"], right_on=["Plate", "Well"], validate="1:1")
    assert len(m) == len(d) == 3300 and (m.batch == m.Batch).all()
    assert (m.Dose.dropna().str.split().str[-1] == "micromolar").all()
    assert (m.dose == m.Dose.str.split().str[0].fillna(0).astype(float)).all()
    assert (a.groupby("well").field.nunique() == 4).all()
    bench = a[a.moa.notna() & (a.compound != "DMSO")]
    assert (bench.tid.nunique(), bench.compound.nunique(), bench.moa.nunique()) == (103, 38, 12)
    img = pd.read_csv(meta / "image_manifest.csv")
    assert len(img) == len(list(images.glob("*.tif"))) and img.sha256.is_unique
    s = a[a.field.isin(img.field)]
    assert s.moa.notna().all()
    cp = pd.read_csv(raw / "Image.txt", sep="\t", header=None, usecols=[2])[2]
    b = s[s.DNA.isin(cp)]
    assert set(b.tid) == set(bench.tid) | set(a[a.compound == "DMSO"].tid)
    assert set(s[~s.DNA.isin(cp)].compound) == {"taxol"}
    assert set(s[~s.DNA.isin(cp)].well.str.split("_").str[-1]) == {"B11"}
    b.to_csv(meta / "analysis.csv", index=False)
    src = pd.read_csv(meta / "source_manifest.csv")
    extra = []
    for name, url in [
        (
            "idr.csv",
            "https://raw.githubusercontent.com/IDR/idr-metadata/HEAD/idr0035-caie-drugresponse/screenA/idr0035-screenA-annotation.csv",
        ),
        (
            "Data_S2_database.zip",
            "https://pubs.broadinstitute.org/ljosa_jbiomolscreen_2013/Data_S2_database.zip",
        ),
    ]:
        path = raw / name
        if path.exists():
            with path.open("rb") as f:
                sha = hashlib.file_digest(f, "sha256").hexdigest()
            extra.append(
                dict(
                    file=name,
                    url=url,
                    utc=datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat(),
                    bytes=path.stat().st_size,
                    sha256=sha,
                )
            )
    pd.concat([src, pd.DataFrame(extra)]).drop_duplicates("file", keep="last").to_csv(
        meta / "source_manifest.csv", index=False
    )
    stats = dict(
        fields=len(a),
        annotated_fields=len(bench),
        unlabelled=int(a[a.moa.isna()].tid.nunique()),
        compounds=int(a.compound.nunique() - 1),
        controls=int((d.compound == "DMSO").sum()),
        acquired=len(img),
        all_fields=len(s),
        analysis_fields=len(b),
        plates=b.plate.nunique(),
        weeks=b.batch.nunique(),
        wells=b.well.nunique(),
        vehicle=b[b.compound == "DMSO"].well.nunique(),
        treatments=b[b.compound != "DMSO"].tid.nunique(),
        labelled=bench.cid.nunique(),
        classes=bench.moa.nunique(),
    )
    print(stats)
    Path("outputs/quality.json").write_text(json.dumps(stats, indent=2))


if __name__ == "__main__":
    audit()
