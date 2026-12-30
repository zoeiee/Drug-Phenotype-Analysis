import re
import zipfile

import pandas as pd

from src.data.supplement import raw, target
from src.profiling.profiles import aggregate, normalize, save, wellkeys


def schema(table):
    return re.findall(r"^  `([^`]+)`", (raw / f"{table}.sql").read_text(), re.M)


def verify():
    i = pd.read_csv(raw / "Image.txt", sep="\t", names=schema("Image"))
    m = pd.read_csv(raw / "BBBC021_v1_image.csv")
    keys = [
        "TableNumber",
        "ImageNumber",
        "Image_Metadata_Plate_DAPI",
        "Image_Metadata_Well_DAPI",
        "Image_Metadata_Compound",
        "Image_Metadata_Concentration",
    ] + ["Image_FileName_" + s for s in ["DAPI", "Tubulin", "Actin"]]
    print(len(i), i.Image_Count_Cells.sum(), len(i.merge(m, on=keys, validate="1:1")))
    d = i.merge(m, on=keys, validate="1:1")
    ids = pd.read_csv("data/metadata/inventory.csv")
    d = d.merge(ids, left_on="Image_FileName_DAPI", right_on="DNA", validate="1:1")
    assert len(d) == len(i) and d.moa.notna().all() and (d.compound == "DMSO").sum() == 1320
    return d


def build_cp():
    d = verify()
    names = schema("Object")
    cols = [
        c
        for c in names
        if re.search("_(AreaShape|Intensity|Texture|Zernike|Neighbors)_", c)
        and not re.search("ObjectNumber|Location|CenterMass|MaxIntensity_[XYZ]", c)
    ]
    keys = ["TableNumber", "ImageNumber"]
    sums = []
    counts = []
    with zipfile.ZipFile(target) as z, z.open("database/supplement_Object.txt") as file:
        for chunk in pd.read_csv(
            file,
            names=names,
            sep="\t",
            chunksize=12000,
            usecols=keys + ["ObjectNumber"] + cols,
            na_values=["\\N"],
        ):
            assert not chunk.duplicated(keys + ["ObjectNumber"]).any()
            grp = chunk.groupby(keys)[cols]
            sums.append(grp.sum())
            counts.append(grp.count())

    def total(x):
        return pd.concat(x).groupby(level=[0, 1]).sum()

    n = total(counts)
    means = total(sums) / n
    f = d.merge(means.reset_index(), on=keys, validate="1:1")
    assert len(f) == (d.Image_Count_Cells > 0).sum() == len(means)
    assert (
        d.set_index(keys).Image_Count_Cells.sort_index()
        == n.Nuclei_AreaShape_Area.reindex(d.set_index(keys).sort_index().index, fill_value=0)
    ).all()
    f = f[wellkeys + ["field", "Image_Count_Cells"] + cols]
    f.to_parquet("data/features/published.parquet", index=False)
    w = aggregate(f, cols)
    save("Published", w, cols)
    save("Published DMSO", normalize(w, cols), cols)
    print("Published", len(f), len(w), len(cols), w.tid.nunique(), w.plate.nunique())


if __name__ == "__main__":
    build_cp()
