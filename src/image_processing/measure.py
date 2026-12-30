"""Independent field descriptors on original 16-bit observations."""

import cv2 as cv
import numpy as np
import tifffile
from skimage.feature import graycomatrix, graycoprops, local_binary_pattern

cv.setNumThreads(1)


def read(path):
    x = tifffile.imread(path)
    if x.shape != (1024, 1280) or x.dtype != np.uint16 or x.max() == x.min():
        raise ValueError(path)
    return x


def stretch(x):
    a, b = np.percentile(x, [1, 99.8])
    return np.clip((x.astype(np.float32) - a) * (255 / max(1, b - a)), 0, 255).astype("uint8")


def texture(x):
    q = np.percentile(x, [10, 50, 90, 99])
    y = stretch(x)
    small = cv.resize(y, (640, 512), interpolation=cv.INTER_AREA)
    a = cv.Sobel(small, cv.CV_32F, 1, 0)
    b = cv.Sobel(small, cv.CV_32F, 0, 1)
    p = a * a + b * b
    gl = graycomatrix(small // 8, [1, 5], [0, np.pi / 2], levels=32, symmetric=True, normed=True)
    hist = np.bincount((small // 8).ravel()) / small.size
    lbp = local_binary_pattern(small, 8, 1, "uniform")
    return y, dict(
        mean=x.mean(),
        sd=x.std(),
        p10=q[0],
        median=q[1],
        p90=q[2],
        p99=q[3],
        entropy=-(hist * np.log2(hist + 1e-12)).sum(),
        edge=np.sqrt(p).mean(),
        coherence=np.hypot((a * a - b * b).sum(), 2 * (a * b).sum()) / (p.sum() + 1e-8),
        focus=cv.Laplacian(small, cv.CV_32F).var(),
        uniform=(lbp <= 8).mean(),
        **{
            f"{k}_{d}": v
            for k in ["contrast", "homogeneity", "correlation"]
            for d, v in zip([1, 5], graycoprops(gl, k).mean(axis=1))
        },
    )


def nuclei(y):
    blur = cv.GaussianBlur(y, (9, 9), 2)
    _, mask = cv.threshold(blur, 0, 255, cv.THRESH_OTSU)
    cells = []
    for c in cv.findContours(mask, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)[0]:
        a = cv.contourArea(c)
        if not 177 <= a <= 10387 or len(c) < 5:
            continue
        x, j, w, h = cv.boundingRect(c)
        if min(x, j) == 0 or x + w >= 1280 or j + h >= 1024:
            continue
        p = cv.arcLength(c, True)
        u, v = sorted(cv.fitEllipse(c)[1])
        if not v:
            continue
        cells.append(
            dict(
                area=a,
                perimeter=p,
                circularity=4 * np.pi * a / p**2,
                solidity=a / cv.contourArea(cv.convexHull(c)),
                eccentricity=np.sqrt(1 - (u / v) ** 2),
            )
        )
    return cells
