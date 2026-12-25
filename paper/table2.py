"""Format archived paired summary estimates and check contrast identities."""

import csv
import json
from pathlib import Path

here = Path(__file__).resolve().parent
data = json.loads((here / "matched_controls.json").read_text())
entries = {(r["model"], r["contrast"]): r for r in data}
p, g, s, q = (
    "bidirectional_pool",
    "bidirectional_graph",
    "graph_selection_only",
    "pool_query_candidates",
)
# The export also contains two exploratory contrasts per model.
assert len(data) == len(entries)
assert len(entries) == 24
assert all(r["metric"] == "recall" and r["subset"] == "matched_complete" for r in data)
for arm_a, arm_b in [(s, p), (g, s), (q, p), (g, q)]:
    contrast = arm_a + "_minus_" + arm_b
    group = sorted((r for r in data if r["contrast"] == contrast), key=lambda r: r["p_value"])
    assert len(group) == 4
    adjusted = 0.0
    for i, row in enumerate(group):
        adjusted = max(adjusted, min(1.0, (4 - i) * row["p_value"]))
        assert abs(adjusted - row["p_holm_four_models"]) < 1e-10

with open("table2_from_summaries.csv", "w", newline="") as f:
    out = csv.writer(f)
    out.writerow(
        [
            "model",
            "n",
            "Sel minus Pool",
            "Graph minus Sel",
            "Pool + Q minus Pool",
            "Graph minus (Pool + Q)",
        ]
    )
    for m in ["pulse", "llama_ecg", "llama_base", "qwen38"]:
        records = [entries[m, a + "_minus_" + b] for a, b in [(s, p), (g, s), (q, p), (g, q)]]
        assert len({r["paired_queries"] for r in records}) == 1
        assert (
            abs(sum(r["mean"] for r in records[:2]) - sum(r["mean"] for r in records[2:])) < 1e-10
        )
        out.writerow(
            [m, records[0]["paired_queries"]]
            + [
                f"{r['mean'] * 100:.2f} [{r['ci95'][0] * 100:.1f}, {r['ci95'][1] * 100:.1f}]"
                for r in records
            ]
        )
