import csv

import numpy as np
from study_archive import G, P, arms, rows, targets

rng = np.random.default_rng(43)
out = []
for model in ["pulse", "llama_ecg", "llama_base", "qwen38"]:
    data = {
        (x["query_id"], x["arm"]): float(x["recall"])
        for x in rows("outputs/text_quality/diagnosis_recovery_v1/" + model + "/per_report.csv")
        if x["recall"] != ""
    }
    matched = [q for q in targets if targets[q] and all((q, k) in data for k in arms)]
    delta = sum(data[q, G] - data[q, P] for q in matched)
    brady = sum(data[q, G] - data[q, P] for q in matched if targets[q] == {"bradycardia"})
    print(model, len(matched), delta, brady, brady / delta * 100)

    other = sorted(q for q in matched if targets[q] != {"bradycardia"})
    changes = np.array([data[q, G] - data[q, P] for q in other])
    lo, hi = np.percentile(rng.choice(changes, (10000, len(other))).mean(axis=1) * 100, [2.5, 97.5])
    scores = [np.mean([data[q, k] for q in other]) * 100 for k in arms]
    row = (
        [model, len(matched), len(other), brady / delta * 100]
        + scores
        + [100 * changes.mean(), lo, hi]
    )
    out.append(row)
    print([round(float(x), 3) for x in row[1:]])
with open("bradycardia_exclusion.csv", "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(
        [
            "model",
            "matched_n",
            "retained_n",
            "brady_only_share_net_pct",
            *arms,
            "graph_minus_pool_pp",
            "lower95",
            "upper95",
        ]
    )
    writer.writerows(out)
