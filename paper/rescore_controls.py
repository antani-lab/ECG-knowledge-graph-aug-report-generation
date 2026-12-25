"""Recompute the four controlled contrasts after recovery of the original control journals.
No missing reports are imputed. Run from the study archive directory:
python3 rescore_controls.py /path/to/journals /path/to/reconstructed_inputs /new/private/results
"""

import csv
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from parser_v1 import extract, rules

here = Path(__file__).resolve().parent
assert (
    hashlib.sha256((here / "parser_v1.py").read_bytes()).hexdigest()
    == (here / "parser_v1.sha256").read_text().split()[0]
)

from study_archive import (
    G,
    P,
    lines,
    private_path,
    targets,
)

SEL = "graph_selection_only"
Q = "pool_query_candidates"
four = [P, G, SEL, Q]
contrasts = [(SEL, P), (G, SEL), (Q, P), (G, Q)]
journals, inputs, dest = map(private_path, sys.argv[1:])
dest.mkdir(mode=0o700, exist_ok=False)


def csvout(name, data):
    with (dest / name).open("x", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=data[0].keys())
        writer.writeheader()
        writer.writerows(data)


def load(path):
    with path.open() as f:
        for line in f:
            if line.strip():
                yield json.loads(line)


stored = {
    (r["model"], r["contrast"]): r for r in json.loads((here / "matched_controls.json").read_text())
}
summary = []
comparisons = []
review = []
evidence = []
for model in ["pulse", "llama_ecg", "llama_base", "qwen38"]:
    limit = 384 if model in ["pulse", "llama_ecg"] else 1024
    prefix = f"outputs/shaoxing/generations/shaoxing/{model}/nonthinking_t{limit}/"
    reports = {
        (r["query_id"], r["arm"]): r for r in lines(prefix + "reports.jsonl") if r["arm"] in [P, G]
    }
    prompts = {(r["query_id"], r["arm"]): r["prompt"] for r in load(inputs / (model + ".jsonl"))}
    expected = {(q, k) for q in targets if targets[q] for k in [SEL, Q]}
    if set(prompts) != expected:
        raise ValueError("Incomplete reconstructed inputs")
    observed = set()
    for r in load(journals / (model + ".jsonl")):
        key = r["query_id"], r["arm"]
        if key not in prompts or key in observed:
            raise ValueError("Unexpected or duplicate control record")
        observed.add(key)
        if r.get("prompt") != prompts[key]:
            raise ValueError("Control prompt mismatch")
        if r.get("model_key", model) != model:
            raise ValueError("Wrong model")
        if (
            r.get("sensor_sha256", reports[key[0], P]["sensor_sha256"])
            != reports[key[0], P]["sensor_sha256"]
        ):
            raise ValueError("Wrong image")
        reports[key] = r
    if observed != expected:
        raise ValueError("Incomplete replay. Do not score a pilot as the full cohort.")
    qs = sorted(
        q
        for q in targets
        if targets[q] and all(reports.get((q, k), {}).get("status") == "ok" for k in four)
    )
    if not qs:
        raise ValueError("No four-way matches")
    scores = {}
    for a in four:
        pred = {q: extract(reports[q, a]["text"]) for q in qs}
        for q in qs:
            scores[q, a] = len(pred[q] & targets[q]) / len(targets[q])
            evidence.append(
                dict(
                    model=model,
                    query_id=q,
                    arm=a,
                    parsed=sorted(pred[q]),
                    targets=sorted(targets[q]),
                    recall=scores[q, a],
                )
            )
        per = [np.mean([t in pred[q] for q in qs if t in targets[q]]) for t in rules]
        if not np.isfinite(per).all():
            raise ValueError("Missing concept in matched cases")
        summary.append(
            dict(
                model=model,
                arm=a,
                n=len(qs),
                recall_pct=100 * np.mean([scores[q, a] for q in qs]),
                macro_pct=100 * np.mean(per),
                mean_target_assertions=np.mean([len(pred[q]) for q in qs]),
                mean_words=np.mean([len(reports[q, a]["text"].split()) for q in qs]),
            )
        )
    if model == "pulse":
        for q in np.random.default_rng(43).choice(qs, 20, replace=False):
            review.append(
                dict(
                    id=len(review) + 1,
                    pool=reports[q, P]["text"],
                    pool_q=reports[q, Q]["text"],
                    output_tokens=reports[q, Q].get("output_tokens"),
                    wording="",
                    hedging="",
                    refusal="",
                    truncation="",
                    other_omission="",
                )
            )
    for a, b in contrasts:
        delta = np.array([scores[q, a] - scores[q, b] for q in qs])
        only = np.array([targets[q] == {"bradycardia"} for q in qs])
        r = stored[model, a + "_minus_" + b]
        result = dict(
            model=model,
            contrast=r["contrast"],
            n=len(qs),
            archived_n=r["paired_queries"],
            archived_pp=r["mean"] * 100,
            recomputed_pp=delta.mean() * 100,
            change_pp=(delta.mean() - r["mean"]) * 100,
            brady_only_net_share_pct=100 * delta[only].sum() / delta.sum()
            if delta.sum() != 0
            else "",
        )
        for name, mask in [("all", np.ones(len(qs), bool)), ("excluding_brady_only", ~only)]:
            sub = delta[mask]
            draws = np.random.default_rng(43).choice(sub, (2000, len(sub))).mean(axis=1) * 100
            result[name + "_n"] = len(sub)
            for side, k in [("left", a), ("right", b)]:
                result[name + "_" + side + "_recall_pct"] = 100 * np.mean(
                    [scores[q, k] for q, use in zip(qs, mask) if use]
                )
            result[name + "_pp"] = sub.mean() * 100
            result[name + "_low"], result[name + "_high"] = np.percentile(draws, [2.5, 97.5])
        comparisons.append(result)
csvout("four_arm_scores.csv", summary)
csvout("paired_results.csv", comparisons)
(dest / "private_per_report.json").write_text(json.dumps(evidence))
(dest / "private_pulse_review.json").write_text(json.dumps(review, indent=2))
