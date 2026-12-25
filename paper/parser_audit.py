import ast
import random
from collections import defaultdict

import numpy as np
from study_archive import arms, audit, j, lines, rows, z

rng = random.Random(43)
selected = {}

for cohort in ["internal_val", "shaoxing"]:
    totals = {
        (r["model"], r["query_id"], r["arm"]): r["positive_assertions"]
        for r in rows(audit.replace("shaoxing", cohort))
    }
    for model, limit in [
        ("pulse", 384),
        ("llama_ecg", 384),
        ("llama_base", 1024 if cohort == "shaoxing" else 384),
        ("qwen38", 1024),
    ]:
        path = f"outputs/{cohort}/generations/{cohort}/{model}/nonthinking_t{limit}/reports.jsonl"
        reports = {(r["query_id"], r["arm"]): r for r in lines(path)}
        for arm in arms:
            eligible = sorted(
                q for (q, a), r in reports.items() if a == arm and r["status"] == "ok"
            )
            samples = rng.sample(eligible, 5)
            if cohort == "shaoxing" and model == "llama_base" and arm == "sensor_only":
                samples += rng.sample([q for q in eligible if q not in samples], 70)
            for idx, q in enumerate(samples):
                selected[cohort, model, q, arm] = (
                    reports[q, arm]["text"],
                    idx < 5,
                    int(float(totals[model, q, arm])),
                )
keys = sorted(selected)
rng.shuffle(keys)
ratings = j("manuscript/stratified_analysis/PUBLIC/parser_ratings_completed.json")
by_id = {r["review_id"]: r for r in ratings}
assert len(keys) == len(by_id) == 270
stats = defaultdict(list)
for i, key in enumerate(keys):
    r = by_id[f"parser_{i + 1:05d}"]
    text, balanced, pred = selected[key]
    assert text == r["report"], i
    if balanced:
        stats[key[-1]].append((pred, len(set(r["positive_concepts"]))))
for arm in arms:
    a = np.array(stats[arm])
    print(
        arm,
        len(a),
        a.sum(0),
        sum(a[:, 0] == a[:, 1]),
        sum(a[:, 0] > a[:, 1]),
        sum(a[:, 0] < a[:, 1]),
    )
assert np.array_equal(np.array(sum(stats.values(), [])).sum(0), [258, 254])
mapped = set(
    j("outputs/text_quality/diagnosis_recovery_v1/target_audit.json")["frozen_mapping"].values()
)
out = [
    ast.literal_eval(l)
    for l in z.read(next(n for n in z.namelist() if n.endswith("IP03_parser.txt")))
    .decode()
    .splitlines()
    if l.startswith("{'sample': 'stratified_200'")
]
tp, fp, fn = np.sum([[r["tp"], r["fp"], r["fn"]] for r in out if r["concept"] in mapped], axis=0)
print(mapped, tp, fp, fn, tp / (tp + fp), tp / (tp + fn))
