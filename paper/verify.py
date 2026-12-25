"""Verify public aggregates and render paper tables without patient data."""

import argparse
import csv
import hashlib
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path
from statistics import mean

import numpy as np

HERE = Path(__file__).resolve().parent
MODELS = dict(pulse="PULSE", llama_ecg="ECG-Instruct", llama_base="Llama", qwen38="Qwen")
ARMS = [
    "sensor_only",
    "forward_pool",
    "bidirectional_pool",
    "bidirectional_graph",
    "bidirectional_shuffled_graph",
]
POOL, GRAPH = ARMS[2:4]


def rows(name):
    with (HERE / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def check_graph():
    nodes = rows("s3_graph_nodes_2026-11-04.csv")
    edges = rows("s3_graph_edges_2026-11-04.csv")
    groups = defaultdict(list)
    for i, node in enumerate(nodes):
        assert int(node["node_id"]) == i
        groups[node["modality"], node["polarity"]].append(i)
    assert (len(nodes), len(edges)) == (56, 836)
    assert [len(groups[m, "present"]) for m in ("ecg", "cxr")] == [12, 13]
    eligible = set()
    for row in edges:
        i, j = int(row["source"]), int(row["target"])
        a, b = nodes[i], nodes[j]
        keep = (
            a["modality"] != b["modality"]
            and a["polarity"] == b["polarity"] == "present"
            and int(row["patient_count"]) >= 2
        )
        assert keep == (row["retrieval_eligible"] == "True")
        if keep:
            eligible.add((i, j))
    assert len(eligible) == 101
    permutations = rows("permutations.csv")
    assert [int(r["seed"]) for r in permutations] == list(range(43, 63))
    for row in permutations:
        rng = np.random.default_rng(int(row["seed"]))
        perm = {i: j for group in groups.values() for i, j in zip(group, rng.permutation(group))}
        kept = eligible & {(perm[i], perm[j]) for i, j in eligible}
        assert len(kept) == int(row["eligible_links_retained"])
    print("Graph verified for seeds 43–62. Seed 43 retains 67 of 101 eligible links.")


def table(headers, body):
    lines = [headers, ["---"] + ["---:"] * (len(headers) - 1), *body]
    return "\n".join("| " + " | ".join(line) + " |" for line in lines)


def build_results():
    scores = {(x["model"], x["arm"]): x for x in rows("rescore_v1.csv")}
    counts = {(x["model"], x["arm"]): x for x in rows("report_counts.csv")}
    keys = {(m, a) for m in MODELS for a in ARMS}
    assert set(scores) == set(counts) == keys
    assert sum(int(x["n"]) for x in scores.values()) == 15610
    concepts = defaultdict(dict)
    for x in rows("concepts_v1.csv"):
        concepts[x["model"], x["arm"]][x["concept"]] = 100 * int(x["hits"]) / int(x["n"])
    for key in keys:
        assert len(concepts[key]) == 7
        assert abs(mean(concepts[key].values()) - float(scores[key]["macro_pct"])) < 1e-9
        assert scores[key]["n"] == counts[key]["n"]
    parts = [
        "# External ECG reporting results",
        "These tables use only the [public aggregates](README.md). Each generator has its own matched sample. "
        "Panel A1 averages over ECGs using the original scores. Panel A2 averages over seven diagnoses after "
        "rescoring the same reports with a replacement parser. Both the metric and the parser differ.",
    ]
    for heading, source, key, digits in [
        ("1A1. Mean per-tracing recall (%)", scores, "archived_pct", 2),
        ("1A2. Seven-concept macro recall (%)", scores, "macro_pct", 2),
        ("1B. Mean positive assertions per report", counts, "original_claims", 2),
        ("1B. Mean words per report", counts, "words", 1),
    ]:
        parts.append("## " + heading)
        parts.append(
            table(
                ["Generator", "n", "Sensor only", "Fwd.", "Pool", "Graph", "Shuf."],
                [
                    [label, source[m, POOL]["n"]]
                    + [f"{float(source[m, a][key]):.{digits}f}" for a in ARMS]
                    for m, label in MODELS.items()
                ],
            )
        )
    parts += [
        "## 2. Paired recall differences in percentage points",
        "Each cell gives the estimate and its unadjusted 95% interval. These four-arm estimates come from "
        "[archived summaries](matched_controls.json). The two control journals are missing, so the intervals "
        "cannot be independently re-estimated. The Graph − Sel. contrast adds the entire association line, "
        "including the query reading. It does not isolate the links.",
    ]
    with tempfile.TemporaryDirectory() as out:
        subprocess.run([sys.executable, str(HERE / "table2.py")], cwd=out, check=True)
        result = Path(out, "table2_from_summaries.csv")
        assert result.read_text() == (HERE / result.name).read_text()
    paired = rows("table2_from_summaries.csv")
    parts.append(
        table(
            [
                "Generator",
                "n",
                "Sel. − Pool",
                "Graph − Sel.",
                "Pool + Q − Pool",
                "Graph − (Pool + Q)",
            ],
            [[MODELS[r["model"]], *list(r.values())[1:]] for r in paired],
        )
    )
    parts += [
        "## Graph minus Pool after removing bradycardia-only ECGs",
        "The share is the fraction of the full net gain attributable to ECGs with bradycardia as the only "
        "mapped target. The remaining sample includes ECGs with bradycardia and another target. "
        "These unadjusted intervals use 10,000 paired ECG bootstrap draws. Both selection and prompt "
        "content change in this comparison.",
    ]
    other = []
    for x in rows("bradycardia_exclusion.csv"):
        m = x["model"]
        assert x["matched_n"] == scores[m, POOL]["n"]
        delta = float(x[GRAPH]) - float(x[POOL])
        full = float(scores[m, GRAPH]["archived_pct"]) - float(scores[m, POOL]["archived_pct"])
        share = 100 * (1 - delta * int(x["retained_n"]) / (full * int(x["matched_n"])))
        assert abs(share - float(x["brady_only_share_net_pct"])) < 1e-8
        other.append(
            [
                MODELS[m],
                f"{share:.1f}%",
                x["retained_n"],
                f"{delta:+.2f}",
                f"[{float(x['lower95']):.2f}, {float(x['upper95']):.2f}]",
            ]
        )
    parts += [
        table(
            ["Generator", "Share of net gain", "Remaining n", "Difference (pp)", "95% interval"],
            other,
        ),
        "See the [rhythm and parser audits](audit_results.md) and [arm definitions](../README.md#experimental-arms).",
    ]
    return "\n\n".join(parts) + "\n"


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to enable all verification checks.")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "--write", action="store_true", help="Update RESULTS.md after checking inputs."
    )
    args = cli.parse_args()
    assert (
        hashlib.sha256((HERE / "parser_v1.py").read_bytes()).hexdigest()
        == (HERE / "parser_v1.sha256").read_text().split()[0]
    )
    subprocess.run([sys.executable, str(HERE / "parser_v1.py")], check=True)
    check_graph()
    rendered = build_results()
    if args.write:
        (HERE / "RESULTS.md").write_text(rendered, encoding="utf-8")
    assert (HERE / "RESULTS.md").read_text(encoding="utf-8") == rendered, (
        "Check inputs and rebuild RESULTS.md"
    )
    print(
        "Verified parser digest, 20 matched cells, 16 archived contrasts and four bradycardia decompositions."
    )
