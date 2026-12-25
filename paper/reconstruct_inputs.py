"""Rebuild control prompt strings and verify paired image bytes. No inference.
Run with --private-output DIRECTORY only in a credentialed environment.
Use control_prompt() with the original tokenizer to check both caps before inference.
"""

import argparse
import hashlib
from pathlib import Path

from control_prompts import BASE_PROMPT, SUFFIX, compose

import json

from study_archive import (
    G,
    P,
    ext,
    j,
    lines,
    private_path,
    read,
    root,
    targets,
)

ap = argparse.ArgumentParser()
ap.add_argument("--private-output", type=Path)
dest = ap.parse_args().private_output
if dest:
    dest = private_path(dest)
if dest:
    dest.mkdir(exist_ok=False, mode=0o700)
protocols = {}
counts = {}
for m in ["pulse", "llama_ecg", "llama_base", "qwen38"]:
    limit = 384 if m in ["pulse", "llama_ecg"] else 1024
    prefix = f"outputs/shaoxing/generations/shaoxing/{m}/nonthinking_t{limit}/"
    cfg = j(prefix + "protocol.json")
    protocols[m] = {
        k: cfg[k]
        for k in [
            "model",
            "revision",
            "enable_thinking",
            "load_in_4bit",
            "max_new_tokens",
            "libraries",
            "decoding",
        ]
    }
    reports = {(r["query_id"], r["arm"]): r for r in lines(prefix + "reports.jsonl")}
    cases = []
    for q in sorted(q for q in targets if targets[q]):
        pool = reports[q, P]
        graph = reports[q, G]
        name = ext + "audits/query_image_archive/shaoxing_v1/images/" + q + ".png"
        assert (
            pool["sensor_sha256"]
            == graph["sensor_sha256"]
            == hashlib.sha256(read(name)).hexdigest()
        )
        for report in [pool, graph]:
            assert report["prompt"].startswith(BASE_PROMPT) and report["prompt"].endswith(SUFFIX)
        pool = pool["prompt"]
        graph = graph["prompt"]
        for arm in ("graph_selection_only", "pool_query_candidates"):
            prompt, _, _ = compose(pool, graph, arm)
            cases.append(dict(query_id=q, arm=arm, image_archive_member=root + name, prompt=prompt))
    counts[m] = len(cases)
    if dest:
        with (dest / (m + ".jsonl")).open("x") as f:
            for case in cases:
                f.write(json.dumps(case) + "\n")
print(counts)
if dest:
    (dest / "protocols.json").write_text(json.dumps(protocols, indent=2))
