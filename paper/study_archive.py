"""Read the restricted study export in place. Never unpack private files into Git."""

import csv
import io
import json
import os
import re
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def private_path(path):
    path = Path(path).expanduser().resolve()
    if path == REPO or REPO in path.parents:
        raise ValueError(
            "Choose a working directory and private output paths outside the repository."
        )
    return path


if not __debug__:
    raise RuntimeError("Do not disable the study's assertions with -O.")
os.umask(0o077)
w = private_path(".")
archive = w / "manuscript_analysis_archive_2026-11-10.zip"
if not archive.is_file():
    raise FileNotFoundError(
        "Run from the authorized archive directory. For public checks use paper/verify.py."
    )
z = zipfile.ZipFile(archive)
root = z.namelist()[0].split("/")[0] + "/experiment02/"
ns = [n[len(root) :] for n in z.namelist() if n.startswith(root)]


def read(n):
    return z.read(root + n)


def j(n):
    return json.loads(read(n))


def rows(n):
    return list(csv.DictReader(io.StringIO(read(n).decode("utf-8-sig"))))


ext = "outputs/shaoxing/"
audit = "manuscript/improve_plan/results/shaoxing/prompt_assertion_audit/per_report.csv"


def lines(n):
    with z.open(root + n) as f:
        for line in f:
            yield json.loads(line)


mp = j("outputs/text_quality/diagnosis_recovery_v1/target_audit.json")["frozen_mapping"]
dx = {
    "shaoxing_" + Path(n).stem + "_ecg": set(
        re.search("#Dx: (.*)", read(n).decode()).group(1).strip().split(",")
    )
    for n in ns
    if n.endswith(".hea")
}
rh = {
    code
    for code, term in mp.items()
    if term in {"atrial_fibrillation", "atrial_flutter", "bradycardia", "tachycardia"}
} | {"426783006", "427393009", "195101003"}
targets = {i: {mp[x] for x in a if x in mp} for i, a in dx.items()}
arms = [
    "sensor_only",
    "forward_pool",
    "bidirectional_pool",
    "bidirectional_graph",
    "bidirectional_shuffled_graph",
]
S, F, P, G, H = arms


assert mp == json.loads(Path(__file__).with_name("snomed_mapping.json").read_text())
assert len(targets) == 1000 and sum(map(bool, targets.values())) == 789
