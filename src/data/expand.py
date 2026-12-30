import concurrent.futures

from src.data.acquire import get_plate, load, meta, select, write

if __name__ == "__main__":
    rows, sizes = load()
    # Repeat the most label-rich plate design and sample a second field on its original plate.
    plan = select(rows)
    wells = {r["well"] for r in plan if r["plate"] == "Week3_25421"}
    extra = [r for r in rows if r["well"] in wells and r["site"] == "2"]
    tax = [r for r in rows if r["field"] == "Week1_22123_D05_1"]
    write(meta / "plan.csv", plan + extra + tax)
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        list(
            pool.map(
                get_plate,
                [
                    (p, sizes[p], [r for r in group if r["plate"] == p])
                    for p, group in [
                        ("Week3_25441", plan),
                        ("Week3_25421", extra),
                        ("Week1_22123", tax),
                    ]
                ],
            )
        )
