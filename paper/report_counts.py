"""Recompute Table 1B from archived assertion and word counts for matched ECGs."""

import csv
from statistics import mean

from study_archive import arms, audit, rows, targets

counts = {(r["model"], r["query_id"], r["arm"]): r for r in rows(audit)}
with open("report_counts.csv", "w", newline="") as stream:
    writer = csv.writer(stream)
    writer.writerow(["model", "arm", "n", "original_claims", "words"])
    for model in ["pulse", "llama_ecg", "llama_base", "qwen38"]:
        scores = rows(f"outputs/text_quality/diagnosis_recovery_v1/{model}/per_report.csv")
        eligible = {(r["query_id"], r["arm"]) for r in scores if r["recall"] != ""}
        qs = [q for q in targets if targets[q] and all((q, a) in eligible for a in arms)]
        for arm in arms:
            reports = [counts[model, q, arm] for q in qs]
            assert all(r["status"] == "ok" for r in reports)
            writer.writerow(
                [
                    model,
                    arm,
                    len(qs),
                    *(mean(float(r[k]) for r in reports) for k in ("positive_assertions", "words")),
                ]
            )
