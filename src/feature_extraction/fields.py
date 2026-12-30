import concurrent.futures
import hashlib
import io
import zipfile
import zlib
from datetime import datetime, timezone
from pathlib import Path

import cv2 as cv
import numpy as np
import pandas as pd

from src.data.acquire import channels, images, meta, raw, root
from src.image_processing.measure import nuclei, read, texture


def process(row):
    field = row["field"]
    summary = {}
    stack = []
    audit = []
    for ch in channels:
        file = images / f"{field}_{ch}.tif"
        x = read(file)
        data = file.read_bytes()
        assert zlib.crc32(data) == row["crc"][ch]
        y, f = texture(x)
        if ch == "DNA":
            objects = nuclei(y)
            frame = pd.DataFrame(objects)
            frame.to_csv(f"outputs/cache/{field}.csv", index=False)
            f.update(count=len(frame), area_sd=frame.area.std(ddof=0) if len(frame) else np.nan)
            for k in ["area", "perimeter", "eccentricity", "solidity", "circularity"]:
                f[k] = frame[k].median() if len(frame) else np.nan
        summary.update({ch + "_" + k: float(v) for k, v in f.items()})
        stack.append(cv.resize(y, (320, 256), interpolation=cv.INTER_AREA))
        assert cv.imwrite(f"outputs/display/{field}_{ch}.png", y)
        audit.append(
            dict(
                field=field,
                channel=ch,
                source=row[ch],
                plate=row["plate"],
                well=row["well"],
                site=row["site"],
                url=root + "BBBC021_v1_images_" + row["plate"] + ".zip",
                utc=datetime.fromtimestamp(file.stat().st_mtime, timezone.utc).isoformat(),
                width=x.shape[1],
                height=x.shape[0],
                dtype=str(x.dtype),
                low=int(x.min()),
                high=int(x.max()),
                sha256=hashlib.sha256(data).hexdigest(),
            )
        )
    np.save(f"outputs/cache/{field}", np.stack(stack))
    return summary, audit


def run():
    for d in ["data/features", "outputs/cache", "outputs/display"]:
        Path(d).mkdir(exist_ok=True, parents=True)
    plan = pd.read_csv(meta / "plan.csv")
    files = {p.name for p in images.glob("*.tif")}
    selected = plan[
        plan.field.map(lambda f: all(f + "_" + ch + ".tif" in files for ch in channels))
    ].copy()
    assert selected.field.is_unique and len(selected) * 3 == len(files)
    jobs = []
    for plate, d in selected.groupby("plate"):
        tail = (raw / (plate + ".tail")).read_bytes()
        with zipfile.ZipFile(io.BytesIO(tail)) as z:
            crc = {Path(i.filename).name: i.CRC for i in z.infolist()}
        for row in d.to_dict("records"):
            row["crc"] = {ch: crc[row[ch]] for ch in channels}
            jobs.append(row)
    results = []
    audits = []
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        for job, (f, a) in zip(jobs, pool.map(process, jobs)):
            results.append(dict(field=job["field"], **f))
            audits += a
    pd.DataFrame(audits).to_csv(meta / "image_manifest.csv", index=False)
    d = selected.merge(pd.DataFrame(results), validate="1:1", on="field")
    d.to_parquet("data/features/fields.parquet", index=False)
    print(d.shape, d.DNA_count.describe(), d.isna().sum().sum())


if __name__ == "__main__":
    run()
