import csv

from study_archive import arms, mp, rows, targets

with open("concept_recall.csv", "w", newline="") as file:
    writer = csv.writer(file)
    writer.writerow(
        [
            "model",
            "arm",
            "concept",
            "target_ecgs",
            "min_hits",
            "max_hits",
            "min_recall_pct",
            "max_recall_pct",
            "single_target_ecgs",
            "single_target_hits",
            "single_target_recall_pct",
        ]
    )
    for model in ["pulse", "llama_ecg", "llama_base", "qwen38"]:
        data = {
            (x["query_id"], x["arm"]): int(x["tp"])
            for x in rows("outputs/text_quality/diagnosis_recovery_v1/" + model + "/per_report.csv")
            if x["recall"] != ""
        }
        matched = [q for q in targets if targets[q] and all((q, k) in data for k in arms)]
        for arm in arms:
            for concept in sorted(set(mp.values())):
                relevant = [q for q in matched if concept in targets[q]]
                single = [q for q in relevant if len(targets[q]) == 1]
                certain = sum(data[q, arm] == len(targets[q]) for q in relevant)
                possible = sum(data[q, arm] > 0 for q in relevant)
                hits = sum(data[q, arm] for q in single)
                writer.writerow(
                    [
                        model,
                        arm,
                        concept,
                        len(relevant),
                        certain,
                        possible,
                        round(100 * certain / len(relevant), 2),
                        round(100 * possible / len(relevant), 2),
                        len(single),
                        hits,
                        round(100 * hits / len(single), 2) if single else "",
                    ]
                )
