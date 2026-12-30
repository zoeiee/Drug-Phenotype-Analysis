import hashlib
import json
import time
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from torch import nn
from torchvision.models import squeezenet1_1

from src.models.encoder import Reconstruction
from src.profiling.profiles import aggregate, base, config, save, wellkeys


def write(d, z, tag, pool="median"):
    cols = [f"E{i:03}" for i in range(z.shape[1])]
    f = pd.concat([d[wellkeys + ["field"]], pd.DataFrame(z, columns=cols)], axis=1)
    assert len(f) == len(d) and np.isfinite(z).all()
    f["version"] = config["version"]
    f["encoder"] = tag
    f.to_parquet(f"data/features/{tag}.parquet", index=False)
    w = aggregate(f, cols, pool=pool)
    save(tag, w, cols)
    if pool == "mean":
        aggregate(w, cols, "treatment", pool=pool).to_parquet(base / f"{tag}.parquet", index=False)


def extract():
    start = time.perf_counter()
    torch.manual_seed(21)
    torch.set_num_threads(4)
    d = pd.read_csv("data/metadata/analysis.csv")
    x = (
        torch.from_numpy(np.stack([np.load(f"outputs/cache/{k}.npy") for k in d.field])).float()
        / 255
    )
    x = nn.functional.avg_pool2d(x, 2)
    controls = x[torch.tensor((d.compound == "DMSO").values)]
    model = Reconstruction()
    opt = torch.optim.Adam(model.parameters(), lr=0.002)
    losses = []
    for _ in range(config["epochs"]):
        losses_epoch = []
        for batch in controls[torch.randperm(len(controls))].split(12):
            opt.zero_grad()
            loss = nn.functional.mse_loss(model(batch), batch)
            loss.backward()
            opt.step()
            losses_epoch.append(loss.item())
        losses.append(np.mean(losses_epoch))
    Path("checkpoints").mkdir(exist_ok=True)
    torch.save(model.state_dict(), "checkpoints/control.pt")

    def encode(net, t):
        with torch.inference_mode():
            return torch.cat([net(b).mean((2, 3)) for b in t.split(12)]).numpy()

    write(d, encode(model.eval().encoder, x), "Control AE")
    weights = Path("checkpoints/squeezenet.pth")
    if not weights.exists():
        urllib.request.urlretrieve(
            "https://download.pytorch.org/models/squeezenet1_1-b8a52dc0.pth", weights
        )
    assert (
        hashlib.sha256(weights.read_bytes()).hexdigest()
        == "b8a52dc049b60e4b6ab68ad0df457362afab8b6304b2febdc1650a5dab4d7e7b"
    )
    net = squeezenet1_1()
    net.load_state_dict(torch.load(weights, weights_only=True, map_location="cpu"))
    net.eval().requires_grad_(False)
    for mask in range(1, 8):
        names = ["DNA", "Actin", "Tubulin"]
        keep = [j for j in range(3) if mask & (1 << j)]
        t = (x - 0.5) * 2
        for j in range(3):
            if j not in keep:
                t[:, j] = 0
        z = encode(net.features, t)
        tag = "CNN" if mask == 7 else "CNN " + " ".join(names[j] for j in keep)
        write(d, z, tag)
        if mask == 7:
            write(d, z, "CNN mean", "mean")
    log = dict(
        seconds=time.perf_counter() - start,
        fields=len(x),
        device="CPU",
        threads=4,
        mps=torch.backends.mps.is_available(),
        cuda=torch.cuda.is_available(),
        control_fields=len(controls),
        losses=losses,
    )
    Path("outputs/encoder.json").write_text(json.dumps(log, indent=2))
    print(log)


if __name__ == "__main__":
    extract()
