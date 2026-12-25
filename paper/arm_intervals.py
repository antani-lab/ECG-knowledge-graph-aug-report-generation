import csv
import math
from pathlib import Path
from statistics import NormalDist


def score(x, n):
    z = NormalDist().inv_cdf(0.975)
    p = x / n
    mid = (p + z * z / (2 * n)) / (1 + z * z / n)
    rad = z * math.sqrt((p * (1 - p) + z * z / (4 * n)) / n) / (1 + z * z / n)
    return [round(100 * k, 1) for k in (p, max(0, mid - rad), min(1, mid + rad))]


with (Path(__file__).parent / "parser_v1_vs_ai.csv").open() as f:
    for row in csv.DictReader(f):
        tp, fp, fn = [int(row[k]) for k in ("tp", "fp", "fn")]
        print(row["arm"], score(tp, tp + fp), score(tp, tp + fn))
