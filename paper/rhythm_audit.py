import re

import numpy as np
from study_archive import arms, dx, ext, lines, ns, rh, targets

cohort = sorted(q for q in dx if len(dx[q] & rh) == 1)
assert len(cohort) == 960
matrix = np.zeros((len(cohort), 5, 2), dtype=int)
for m in ["pulse", "llama_ecg", "llama_base", "qwen38"]:
    reports = {
        (x["query_id"], x["arm"]): x
        for x in lines(
            next(
                (
                    n
                    for n in ns
                    if n.startswith(ext + "generations/shaoxing/" + m + "/")
                    and n.endswith("reports.jsonl")
                    and (not (m == "llama_base" and "t384" in n))
                )
            )
        )
    }
    rg = re.compile(
        "^(?:(?:the )?(?:electrocardiogram(?: \\(ecg\\))?|ecg) (?:reveals|shows|demonstrates) |rhythm: *)?(?:an? )?(?:sinus )?(atrial fibrillation|atrial flutter|bradycardia|tachycardia)\\b",
        re.I,
    )
    for i, q in enumerate(cohort):
        if not all(reports.get((q, a), {}).get("status") == "ok" for a in arms):
            continue
        for k, arm in enumerate(arms):
            for line in reports[q, arm]["text"].splitlines():
                match = rg.match(line.strip(" -*#\t").replace("*", ""))
                if match:
                    matrix[i, k] += [match[1].lower().replace(" ", "_") not in targets[q], 1]
                    break
rng = np.random.default_rng(43)
boot = np.stack([matrix[rng.integers(0, len(cohort), len(cohort))].sum(0) for _ in range(10000)])
rate = boot[:, :, 0] / boot[:, :, 1] * 100
counts = matrix.sum(0)
rates = counts[:, 0] / counts[:, 1] * 100
for a, c, r, b in zip(arms, counts, rates, rate.T):
    print(a, c, r, np.percentile(b, [2.5, 97.5]))
print(
    "Graph minus Pool (pp)",
    rates[3] - rates[2],
    np.percentile(rate[:, 3] - rate[:, 2], [2.5, 97.5]),
)
