"""Run beside the archive, using the frozen parser supplied next to this script."""

import csv
import hashlib
import os
from pathlib import Path

here = Path(__file__).resolve().parent
assert (
    hashlib.sha256((here / "parser_v1.py").read_bytes()).hexdigest()
    == (here / "parser_v1.sha256").read_text().split()[0]
)
from collections import Counter

import numpy as np
from parser_v1 import extract, rules
from study_archive import (
    arms,
    lines,
    mp,
    private_path,
    rows,
    targets,
)

assert set(mp.values()) == set(rules)
out = private_path(os.environ.get("RESULT_DIR", "."))
out.mkdir(parents=True, exist_ok=True)


def write(name, rows_):
    with (out / name).open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows_[0].keys())
        writer.writeheader()
        writer.writerows(rows_)


results = []
perconcept = []
for model in ["pulse", "llama_ecg", "llama_base", "qwen38"]:
    limit = 384 if model in ["pulse", "llama_ecg"] else 1024
    texts = {
        (row["query_id"], row["arm"]): row["text"]
        for row in lines(
            f"outputs/shaoxing/generations/shaoxing/{model}/nonthinking_t{limit}/reports.jsonl"
        )
        if row["status"] == "ok"
    }
    old = {
        (x["query_id"], x["arm"]): float(x["recall"])
        for x in rows("outputs/text_quality/diagnosis_recovery_v1/" + model + "/per_report.csv")
        if x["recall"] != ""
    }
    qs = sorted(q for q in targets if targets[q] and all((q, k) in old for k in arms))
    assert all((q, k) in texts for q in qs for k in arms)
    for arm in arms:
        pred = {q: extract(texts[q, arm]) for q in qs}
        rec = {q: len(pred[q] & targets[q]) / len(targets[q]) for q in qs}
        prevalences = Counter(t for q in qs for t in targets[q])
        hits = Counter(t for q in qs for t in (targets[q] & pred[q]))
        for t in rules:
            perconcept.append(
                dict(
                    model=model,
                    arm=arm,
                    concept=t,
                    hits=hits[t],
                    n=prevalences[t],
                    recall_pct=100 * hits[t] / prevalences[t],
                )
            )
        original = 100 * np.mean([old[q, arm] for q in qs])
        r = 100 * np.mean(list(rec.values()))
        macro = 100 * np.mean([hits[t] / prevalences[t] for t in rules])
        rest = [q for q in qs if targets[q] != {"bradycardia"}]
        results.append(
            dict(
                model=model,
                arm=arm,
                n=len(qs),
                archived_pct=original,
                rescore_pct=r,
                change_pp=r - original,
                macro_pct=macro,
                other_n=len(rest),
                other_recall_pct=100 * np.mean([rec[q] for q in rest]),
                mean_target_assertions=np.mean([len(pred[q]) for q in qs]),
                words=np.mean([len(texts[q, arm].split()) for q in qs]),
            )
        )
write("rescore_v1.csv", results)
write("concepts_v1.csv", perconcept)
for model in dict.fromkeys(r["model"] for r in results):
    subset = [x for x in results if x["model"] == model]
    print(
        model,
        [
            [
                round(x[k], 2)
                for k in ["archived_pct", "rescore_pct", "macro_pct", "other_recall_pct"]
            ]
            for x in subset
        ],
    )
    print("Graph-Pool pp", subset[3]["rescore_pct"] - subset[2]["rescore_pct"])
print("max absolute difference", max(abs(x["change_pp"]) for x in results))
