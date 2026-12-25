"""Retrieval-only comparator. Use finding count for the third reciprocal rank."""

from collections import defaultdict
from statistics import mean


def present(candidate):
    return {f["concept"] for f in candidate["findings"] if f["polarity"] == "present"}


def choose(candidates):
    # Positive counts receive an extra rank. Preserve Pool scores for zero counts.
    counts = {c["id"]: len(present(c)) for c in candidates}
    ranked = sorted((k for k, n in counts.items() if n), key=lambda k: (-counts[k], k))
    weight = {k: 1 / (60 + r) for r, k in enumerate(ranked, start=1)}

    def order(c):
        return -(c["bidirectional_score"] + weight.get(c["id"], 0)), c["id"]

    selected = []
    patients = set()
    for c in sorted(candidates, key=order):
        if c["patient_id"] not in patients:
            selected.append(c["id"])
            patients.add(c["patient_id"])
        if len(selected) == 2:
            break
    return selected


if __name__ == "__main__":
    from study_archive import G, arms, ext, j, ns

    counts = defaultdict(list)
    matches = 0
    for name in ns:
        if not name.startswith(ext + "retrieval/"):
            continue
        record = j(name)
        pool = record["candidates"]
        findings = {c["id"]: present(c) for c in pool}
        selected = record["selected"]
        selected["count_control"] = choose(pool)
        matches += set(selected["count_control"]) == set(selected[G])
        for arm in arms[1:] + ["count_control"]:
            counts[arm].append(len(set().union(*(findings[k] for k in selected[arm]))))
    print("Same unordered pair as Graph:", matches, "of", len(counts[G]))
    for a, values in counts.items():
        print(a, mean(values))
