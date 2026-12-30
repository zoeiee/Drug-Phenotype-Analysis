import concurrent.futures
import hashlib
import shutil
import zipfile

from src.data.acquire import chunk, raw

url = "https://pubs.broadinstitute.org/ljosa_jbiomolscreen_2013/Data_S2_database.zip"
size = 790103738
target = raw / "Data_S2_database.zip"


def get(i):
    part = raw / f"s2-{i:03}.part"
    start = i * 5000000
    end = min(size, start + 5000000)
    if not part.exists() or part.stat().st_size != end - start:
        part.write_bytes(chunk(url, start, end))
    return part


if __name__ == "__main__":
    if not target.exists():
        assert shutil.disk_usage(".").free > 5e9
        with (
            concurrent.futures.ThreadPoolExecutor(5) as pool,
            target.with_suffix(".partial").open("wb") as f,
        ):
            for part in pool.map(get, range((size + 4999999) // 5000000)):
                f.write(part.read_bytes())
                print(part, flush=True)
        target.with_suffix(".partial").replace(target)
    assert hashlib.md5(target.read_bytes()).hexdigest() == "a0a8b18b9c21213abdd96d8b79d789e2"
    for i in range((size + 4999999) // 5000000):
        (raw / f"s2-{i:03}.part").unlink(missing_ok=True)
    with zipfile.ZipFile(target) as z:
        for name in ["Object.sql", "Image.sql", "Image.txt", "GroundTruth.txt"]:
            (raw / name).write_bytes(z.read("database/supplement_" + name))
