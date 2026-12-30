"""Fetch official metadata and selected ZIP members without unpacking entire plates."""

import argparse
import collections
import concurrent.futures
import csv
import hashlib
import io
import re
import shutil
import subprocess
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path

raw = Path("data/raw")
meta = Path("data/metadata")
images = Path("data/images")
root = "https://data.broadinstitute.org/bbbc/BBBC021/"
catalog = "https://bbbc.broadinstitute.org/BBBC021"
channels = {"DNA": ("DAPI", 1), "Actin": ("Actin", 4), "Tubulin": ("Tubulin", 2)}


def write(path, rows):
    with open(path, "w") as f:
        w = csv.DictWriter(f, fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)


def fetch(url, *args):
    return subprocess.check_output(
        ["curl", "-fsSL", "--retry", "0", "--max-time", "120", *args, url]
    )


def load():
    raw.mkdir(exist_ok=True, parents=True)
    meta.mkdir(exist_ok=True, parents=True)
    images.mkdir(exist_ok=True, parents=True)
    sources = []
    for file in [
        "source.html",
        "BBBC021_v1_image.csv",
        "BBBC021_v1_compound.csv",
        "BBBC021_v1_moa.csv",
        "analysis.cppipe",
        "illum.cppipe",
    ]:
        url = catalog if file == "source.html" else root + file
        path = raw / file
        if not path.exists():
            path.write_bytes(fetch(url))
        sources.append(
            dict(
                file=file,
                url=url,
                utc=datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat(),
                bytes=path.stat().st_size,
                sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            )
        )
    write(meta / "source_manifest.csv", sources)
    if not (raw / "idr.csv").exists():
        (raw / "idr.csv").write_bytes(
            fetch(
                "https://raw.githubusercontent.com/IDR/idr-metadata/HEAD/idr0035-caie-drugresponse/screenA/idr0035-screenA-annotation.csv"
            )
        )
    sizes = {
        p: int(n)
        for p, n in re.findall(
            r"images_(Week\d+_\d+).zip \((\d+) bytes", (raw / "source.html").read_text()
        )
    }

    def rows(key):
        with open(raw / f"BBBC021_v1_{key}.csv") as f:
            return list(csv.DictReader(f))

    labels = {(r["compound"], r["concentration"]): r["moa"] for r in rows("moa")}
    assert len(labels) == len(rows("moa")) == 104
    compounds = sorted(r["compound"] for r in rows("compound"))
    assert len(set(compounds)) == len(compounds)
    inventory = []
    for row in rows("image"):
        p = row["Image_Metadata_Plate_DAPI"]
        w = row["Image_Metadata_Well_DAPI"]
        batch = p.split("_")[0]
        name = row["Image_Metadata_Compound"]
        dose = row["Image_Metadata_Concentration"]
        site = re.search("_s(\\d+)_", row["Image_FileName_DAPI"])[1]
        assert batch[-1] == row["TableNumber"] and p in sizes
        files = {}
        for ch, (col, n) in channels.items():
            file = row["Image_FileName_" + col]
            assert (
                f"{w}_s{site}_w{n}" in file and row["Image_PathName_" + col] == batch + "/" + p
            ), (file, w, p)
            files[ch] = file
        cid = f"C{compounds.index(name):03}"
        inventory.append(
            dict(
                field=f"{p}_{w}_{site}",
                batch=batch,
                plate=p,
                well=p + "_" + w,
                site=site,
                rep=row["Replicate"],
                cid=cid,
                compound=name,
                dose=dose,
                tid=cid + "_" + dose,
                moa=labels.get((name, dose), ""),
                **files,
            )
        )
    assert len(set(r["field"] for r in inventory)) == len(inventory) == 13200
    assert set(labels) <= {(r["compound"], r["dose"]) for r in inventory}
    write(meta / "inventory.csv", inventory)
    return inventory, sizes


def select(rows):
    plates = collections.defaultdict(list)
    for r in rows:
        if r["site"] == "1" and r["moa"]:
            plates[r["plate"]].append(r)
    selected = []
    for p, group in sorted(plates.items(), key=lambda x: (x[1][0]["rep"], -len(x[1]))):
        main = [
            r
            for r in group
            if r["compound"] != "DMSO"
            and not (r["compound"] == "taxol" and float(r["dose"]) == 0.3)
        ]
        if not main:
            continue
        ctrl = sorted([r for r in group if r["compound"] == "DMSO"], key=lambda x: x["well"])
        tax = [r for r in group if r["compound"] == "taxol" and float(r["dose"]) == 0.3]
        selected.extend(main + ctrl[:4] + tax[:1])
    return selected


def chunk(url, start, end):
    for attempt in range(5):
        try:
            return read_range(url, start, end)
        except OSError, subprocess.CalledProcessError:
            if attempt == 4:
                raise
            time.sleep(2**attempt)


def read_range(url, start, end):
    data = fetch(url, "--max-filesize", str(end - start), "-r", f"{start}-{end - 1}")
    if len(data) != end - start:
        raise IOError(f"Bad range {url} {len(data)} {end - start}")
    return data


class Slice(io.BytesIO):
    def __init__(self, body, offset):
        super().__init__(body)
        self.offset = offset

    def tell(self):
        return super().tell() + self.offset

    def seek(self, pos, whence=0):
        return super().seek(pos if whence else pos - self.offset, whence) + self.offset


def get_plate(item):
    p, size, group = item
    url = root + "BBBC021_v1_images_" + p + ".zip"
    todo = [
        r
        for r in group
        if not all((images / (r["field"] + "_" + ch + ".tif")).exists() for ch in channels)
    ]
    if not todo:
        return
    tail = raw / (p + ".tail")
    if not tail.exists():
        tail.write_bytes(chunk(url, size - 262144, size))
    z = zipfile.ZipFile(Slice(tail.read_bytes(), size - 262144))
    members = {Path(i.filename).name: i for i in z.infolist() if i.filename.endswith(".tif")}
    offsets = sorted([i.header_offset for i in z.infolist()] + [z.start_dir])
    for r in todo:
        files = {ch: members[r[ch]] for ch in channels}
        start = min(i.header_offset for i in files.values())
        end = offsets[offsets.index(max(i.header_offset for i in files.values())) + 1]
        if end - start < 6000000:
            z.fp = Slice(chunk(url, start, end), start)
        for ch, i in files.items():
            if end - start >= 6000000:
                z.fp = Slice(
                    chunk(url, i.header_offset, offsets[offsets.index(i.header_offset) + 1]),
                    i.header_offset,
                )
            data = z.read(i)
            path = images / (r["field"] + "_" + ch + ".tif")
            path.with_suffix(".part").write_bytes(data)
            path.with_suffix(".part").replace(path)
        print("OK", r["field"], r["compound"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--replicates", type=int, choices=range(4), default=0)
    args = parser.parse_args()
    rows, sizes = load()
    plan = select(rows)
    write(meta / "plan.csv", plan)
    print(
        collections.Counter(r["rep"] for r in plan),
        len({r["tid"] for r in plan if r["rep"] == "1"}),
        flush=True,
    )
    jobs = [
        (p, sizes[p], [r for r in plan if r["plate"] == p])
        for p in dict.fromkeys(
            r["plate"]
            for r in plan
            if args.replicates and (int(r["rep"]) <= args.replicates or r["plate"] == "Week7_34661")
        )
    ]
    if jobs:
        assert shutil.disk_usage(".").free > 6e9
        with concurrent.futures.ThreadPoolExecutor(5) as pool:
            for result in pool.map(get_plate, jobs):
                pass
